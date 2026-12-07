-- =====================================================================
-- 02_crm_nettoyage.sql — chargement et nettoyage de l'export CRM
-- Variable attendue : crm_csv
-- Compétences : modèle de données CRM (S13), contrôle qualité en SQL (S1)
-- =====================================================================

CREATE OR REPLACE TABLE raw_crm AS
SELECT * FROM read_csv(getvariable('crm_csv'), delim = ';', header = true, all_varchar = true);

CREATE OR REPLACE TABLE stg_crm AS
WITH nettoye AS (
    SELECT
        id_compte,
        trim(raison_sociale)                                         AS raison_sociale,
        siret_saisi,
        -- on ne garde que les chiffres : « 552 100 554 00019 » -> « 55210055400019 »
        nullif(regexp_replace(coalesce(siret_saisi, ''), '[^0-9]', '', 'g'), '') AS siret_nettoye,
        lpad(trim(code_postal), 5, '0')                              AS code_postal,
        upper(trim(ville))                                           AS ville,
        segment_commercial,
        TRY_CAST(date_creation_compte AS DATE)                       AS date_creation_compte,
        normaliser_nom(raison_sociale)                               AS nom_normalise
    FROM raw_crm
),
controle AS (
    SELECT
        *,
        siret_nettoye IS NOT NULL                     AS siret_renseigne,
        coalesce(length(siret_nettoye) = 14, false)  AS siret_format_valide,
        siret_luhn_valide(siret_nettoye)              AS siret_luhn_valide
    FROM nettoye
)
SELECT
    *,
    -- Clé de dédoublonnage : le SIRET s'il est fiable, sinon nom normalisé + code postal.
    CASE WHEN siret_luhn_valide THEN 'S:' || siret_nettoye
         ELSE 'N:' || nom_normalise || '|' || code_postal END              AS cle_doublon,
    -- Le compte « maître » est le plus ancien du groupe ; les autres sont des doublons.
    first_value(id_compte) OVER groupe                                     AS id_compte_maitre,
    row_number() OVER groupe > 1                                           AS est_doublon
FROM controle
WINDOW groupe AS (
    PARTITION BY CASE WHEN siret_luhn_valide THEN 'S:' || siret_nettoye
                      ELSE 'N:' || nom_normalise || '|' || code_postal END
    ORDER BY date_creation_compte NULLS LAST, id_compte
);
