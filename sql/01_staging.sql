-- =====================================================================
-- 01_staging.sql — couche « staging » : SIRENE filtré, typé, renommé
-- Variables attendues : raw_etab, raw_ul, departement, seeds_dir
-- =====================================================================

-- Référentiels (« seeds ») versionnés dans Git
CREATE OR REPLACE TABLE ref_naf_sections AS
SELECT * FROM read_csv(getvariable('seeds_dir') || '/naf_rev2_sections.csv', all_varchar = true);

CREATE OR REPLACE TABLE ref_tranches_effectifs AS
SELECT * FROM read_csv(getvariable('seeds_dir') || '/tranches_effectifs.csv', all_varchar = true);

-- Établissements du département (actifs ET fermés : les fermés servent au contrôle du CRM).
-- Tout est relu en VARCHAR : on ne dépend pas des types choisis par le producteur.
CREATE OR REPLACE TABLE stg_etablissements AS
WITH etab AS (
    SELECT
        CAST(siret AS VARCHAR)                                        AS siret,
        CAST(siren AS VARCHAR)                                        AS siren,
        lower(CAST(etablissementSiege AS VARCHAR)) IN ('true', 't', '1', 'o', 'oui') AS est_siege,
        CAST(etatAdministratifEtablissement AS VARCHAR)               AS etat_administratif,
        CAST(statutDiffusionEtablissement AS VARCHAR)                 AS statut_diffusion_etab,
        TRY_CAST(CAST(dateCreationEtablissement AS VARCHAR) AS DATE)  AS date_creation,
        CAST(trancheEffectifsEtablissement AS VARCHAR)                AS code_tranche_effectifs,
        CAST(activitePrincipaleEtablissement AS VARCHAR)              AS code_naf,
        CAST(nomenclatureActivitePrincipaleEtablissement AS VARCHAR)  AS nomenclature_naf,
        CAST(codePostalEtablissement AS VARCHAR)                      AS code_postal,
        CAST(codeCommuneEtablissement AS VARCHAR)                     AS code_commune,
        CAST(libelleCommuneEtablissement AS VARCHAR)                  AS libelle_commune,
        CAST(enseigne1Etablissement AS VARCHAR)                       AS enseigne,
        CAST(denominationUsuelleEtablissement AS VARCHAR)             AS denomination_usuelle
    FROM read_parquet(getvariable('raw_etab'))
    WHERE CAST(codeCommuneEtablissement AS VARCHAR) LIKE getvariable('departement') || '%'
),
ul AS (
    SELECT
        CAST(siren AS VARCHAR)                         AS siren,
        CAST(denominationUniteLegale AS VARCHAR)       AS denomination,
        CAST(categorieJuridiqueUniteLegale AS VARCHAR) AS categorie_juridique,
        CAST(categorieEntreprise AS VARCHAR)           AS categorie_entreprise,
        CAST(statutDiffusionUniteLegale AS VARCHAR)    AS statut_diffusion_ul
    FROM read_parquet(getvariable('raw_ul'))
    WHERE CAST(siren AS VARCHAR) IN (SELECT siren FROM etab)
)
SELECT
    e.siret,
    e.siren,
    e.est_siege,
    e.etat_administratif,
    e.etat_administratif = 'A'                         AS est_actif,
    e.date_creation,
    coalesce(u.denomination, e.denomination_usuelle)   AS denomination,
    normaliser_nom(coalesce(u.denomination, e.denomination_usuelle)) AS nom_normalise,
    e.enseigne,
    e.code_naf,
    e.nomenclature_naf,
    n.section                                          AS section_naf,
    n.libelle_section,
    e.code_tranche_effectifs,
    t.classe_taille,
    u.categorie_juridique,
    u.categorie_entreprise,
    e.code_postal,
    e.code_commune,
    e.libelle_commune
FROM etab e
JOIN ul u USING (siren)
LEFT JOIN ref_naf_sections n
       ON n.nomenclature = e.nomenclature_naf
      AND n.division = left(e.code_naf, 2)
LEFT JOIN ref_tranches_effectifs t
       ON t.code_tranche = e.code_tranche_effectifs
-- Protection des personnes physiques (RGPD) : on exclut
--   * les entrepreneurs individuels (catégorie juridique 1000) ;
--   * toute unité dont le statut de diffusion n'est pas « O » (diffusion partielle « P »).
WHERE coalesce(u.categorie_juridique, '') <> '1000'
  AND e.statut_diffusion_etab = 'O'
  AND u.statut_diffusion_ul = 'O';
