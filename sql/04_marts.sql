-- =====================================================================
-- 04_marts.sql — couche « marts » : les tables publiées (le data product)
-- Compétences : data product (S4), segmentation marketing (S32), SQL avancé (S1)
-- =====================================================================

-- ---------------------------------------------------------------------
-- 4.1 mart_crm_enrichi — 1 ligne par compte CRM : LE data product,
--     décrit par le contrat contracts/mart_crm_enrichi.odcs.yaml
-- ---------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_crm_enrichi AS
SELECT
    c.id_compte,
    c.raison_sociale                         AS raison_sociale_crm,
    c.siret_saisi,
    c.siret_luhn_valide,
    r.siret_retenu,
    r.methode_rapprochement,
    round(r.score_rapprochement, 4)          AS score_rapprochement,
    e.denomination                           AS denomination_officielle,
    e.code_naf,
    e.section_naf,
    e.libelle_section,
    e.code_tranche_effectifs,
    e.classe_taille,
    e.categorie_entreprise,
    e.etat_administratif,
    CASE WHEN e.siret IS NOT NULL THEN NOT e.est_actif END AS est_ferme,
    e.code_commune,
    e.libelle_commune,
    c.est_doublon,
    c.id_compte_maitre,
    c.segment_commercial                     AS segment_crm,
    -- Règle de segmentation (à valider avec le métier) :
    -- la catégorie d'entreprise INSEE prime ; à défaut, l'effectif de l'établissement.
    CASE
        WHEN e.siret IS NULL                                   THEN NULL
        WHEN e.categorie_entreprise IN ('GE', 'ETI')           THEN 'Grands comptes'
        WHEN e.classe_taille IN ('10-49', '50-249', '250+')    THEN 'PME'
        ELSE 'TPE'
    END                                      AS segment_recommande,
    current_date                             AS date_traitement
FROM stg_crm c
JOIN int_rapprochement r USING (id_compte)
LEFT JOIN stg_etablissements e ON e.siret = r.siret_retenu;

-- ---------------------------------------------------------------------
-- 4.2 mart_marche_sections — taille du marché et pénétration par secteur × taille
-- ---------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_marche_sections AS
WITH marche AS (
    SELECT section_naf, libelle_section, classe_taille, count(*) AS nb_etablissements_actifs
    FROM stg_etablissements
    WHERE est_actif AND section_naf IS NOT NULL
    GROUP BY ALL
),
clients AS (
    SELECT section_naf, classe_taille, count(DISTINCT siret_retenu) AS nb_clients
    FROM mart_crm_enrichi
    WHERE siret_retenu IS NOT NULL AND NOT est_doublon AND NOT est_ferme
    GROUP BY ALL
)
SELECT
    m.section_naf,
    m.libelle_section,
    m.classe_taille,
    m.nb_etablissements_actifs,
    coalesce(c.nb_clients, 0)                                         AS nb_clients,
    round(coalesce(c.nb_clients, 0) / m.nb_etablissements_actifs, 4)  AS taux_penetration,
    m.nb_etablissements_actifs - coalesce(c.nb_clients, 0)            AS potentiel_prospects,
    rank() OVER (ORDER BY m.nb_etablissements_actifs - coalesce(c.nb_clients, 0) DESC) AS rang_potentiel,
    -- Part cumulée du marché (courbe de Pareto : quels segments font 80 % du marché ?)
    round(sum(m.nb_etablissements_actifs) OVER (
              ORDER BY m.nb_etablissements_actifs DESC, m.section_naf, m.classe_taille
              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
          / sum(m.nb_etablissements_actifs) OVER (), 4)              AS part_cumulee_marche
FROM marche m
LEFT JOIN clients c USING (section_naf, classe_taille);

-- ---------------------------------------------------------------------
-- 4.3 mart_marche_communes — pour une carte Power BI
-- ---------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_marche_communes AS
SELECT
    code_commune,
    any_value(libelle_commune) AS libelle_commune,
    section_naf,
    any_value(libelle_section) AS libelle_section,
    count(*)                   AS nb_etablissements_actifs
FROM stg_etablissements
WHERE est_actif AND section_naf IS NOT NULL
GROUP BY code_commune, section_naf;

-- ---------------------------------------------------------------------
-- 4.4 mart_qualite_crm — indicateurs de qualité (tableau de bord du data steward)
--     Les seuils sont des HYPOTHÈSES de travail, à fixer avec le métier.
-- ---------------------------------------------------------------------
CREATE OR REPLACE TABLE mart_qualite_crm AS
WITH base AS (SELECT * FROM mart_crm_enrichi),
mesures AS (
    SELECT 'Complétude'  AS dimension, 'Taux de SIRET renseigné'           AS indicateur,
           avg(CASE WHEN siret_saisi IS NOT NULL AND trim(siret_saisi) <> '' THEN 1 ELSE 0 END) AS valeur,
           0.90 AS seuil, 'min' AS sens FROM base
    UNION ALL
    SELECT 'Validité', 'Taux de SIRET à clé de Luhn valide (parmi les renseignés)',
           avg(CASE WHEN siret_luhn_valide THEN 1 ELSE 0 END), 0.95, 'min'
    FROM base WHERE siret_saisi IS NOT NULL AND trim(siret_saisi) <> ''
    UNION ALL
    SELECT 'Exactitude', 'Taux de comptes rapprochés de SIRENE',
           avg(CASE WHEN siret_retenu IS NOT NULL THEN 1 ELSE 0 END), 0.85, 'min' FROM base
    UNION ALL
    SELECT 'Exactitude', 'Taux de rapprochements ambigus',
           avg(CASE WHEN methode_rapprochement = 'ambigu' THEN 1 ELSE 0 END), 0.02, 'max' FROM base
    UNION ALL
    SELECT 'Fraîcheur', 'Taux de comptes sur un établissement fermé',
           avg(CASE WHEN est_ferme THEN 1 ELSE 0 END), 0.03, 'max'
    FROM base WHERE siret_retenu IS NOT NULL
    UNION ALL
    SELECT 'Unicité', 'Taux de doublons',
           avg(CASE WHEN est_doublon THEN 1 ELSE 0 END), 0.02, 'max' FROM base
    UNION ALL
    SELECT 'Cohérence', 'Segment CRM conforme au segment recommandé',
           avg(CASE WHEN segment_crm = segment_recommande THEN 1 ELSE 0 END), 0.90, 'min'
    FROM base WHERE segment_recommande IS NOT NULL
)
SELECT
    dimension,
    indicateur,
    round(valeur, 4) AS valeur,
    seuil,
    sens,
    CASE WHEN sens = 'min' THEN valeur >= seuil ELSE valeur <= seuil END AS conforme
FROM mesures;
