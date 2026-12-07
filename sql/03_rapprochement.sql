-- =====================================================================
-- 03_rapprochement.sql — rapprocher chaque compte CRM d'un établissement SIRENE
-- Variables attendues : seuil_nom, ecart_min
-- Compétences : SQL avancé (S1) — CTE, fonctions de fenêtrage, QUALIFY,
--               similarité de chaînes ; enrichissement de données (S32)
-- =====================================================================

CREATE OR REPLACE TABLE int_rapprochement AS
WITH
-- 1) Rapprochement déterministe : le SIRET existe dans le référentiel.
par_siret AS (
    SELECT
        c.id_compte,
        e.siret,
        CASE WHEN c.siret_saisi = c.siret_nettoye THEN 'siret_exact'
             ELSE 'siret_nettoye' END AS methode,
        1.0::DOUBLE                   AS score
    FROM stg_crm c
    JOIN stg_etablissements e ON e.siret = c.siret_nettoye
),

-- 2) Rapprochement probabiliste pour les autres : même code postal, nom proche.
candidats AS (
    SELECT
        c.id_compte,
        e.siren,
        e.siret,
        e.est_actif,
        e.est_siege,
        jaro_winkler_similarity(c.nom_normalise, e.nom_normalise) AS score
    FROM stg_crm c
    JOIN stg_etablissements e ON e.code_postal = c.code_postal
    WHERE c.nom_normalise <> ''
      AND NOT EXISTS (SELECT 1 FROM par_siret p WHERE p.id_compte = c.id_compte)
),

-- 2a) Une entreprise peut avoir plusieurs établissements dans le même code postal :
--     on garde le meilleur par (compte, SIREN) — actif, puis siège, puis SIRET.
meilleur_par_entreprise AS (
    SELECT *
    FROM candidats
    QUALIFY row_number() OVER (
        PARTITION BY id_compte, siren
        ORDER BY score DESC, est_actif DESC, est_siege DESC, siret
    ) = 1
),

-- 2b) On classe les ENTREPRISES candidates et on mesure l'écart avec la suivante.
classement AS (
    SELECT
        *,
        row_number() OVER w          AS rang,
        score - lead(score) OVER w   AS ecart_suivant
    FROM meilleur_par_entreprise
    WINDOW w AS (PARTITION BY id_compte ORDER BY score DESC, est_actif DESC, siret)
),

par_nom AS (
    SELECT
        id_compte,
        siret,
        CASE WHEN coalesce(ecart_suivant, 1) < getvariable('ecart_min') THEN 'ambigu'
             ELSE 'nom_code_postal' END AS methode,
        score
    FROM classement
    WHERE rang = 1
      AND score >= getvariable('seuil_nom')
),

tous AS (
    SELECT * FROM par_siret
    UNION ALL BY NAME
    SELECT * FROM par_nom
)

SELECT
    c.id_compte,
    CASE WHEN t.methode = 'ambigu' THEN NULL ELSE t.siret END AS siret_retenu,
    CASE WHEN t.methode = 'ambigu' THEN t.siret END           AS siret_candidat_ambigu,
    coalesce(t.methode, 'aucun')                               AS methode_rapprochement,
    t.score                                                    AS score_rapprochement
FROM stg_crm c
LEFT JOIN tous t USING (id_compte);
