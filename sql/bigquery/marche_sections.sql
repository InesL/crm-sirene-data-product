-- =====================================================================
-- Étape 8 (optionnelle) — la requête de pénétration du marché, version BigQuery.
-- Pré-requis : tables chargées depuis exports/*.parquet dans un jeu de données
-- `crm_sirene` de ton projet (remplace MON_PROJET).
-- Différences de dialecte DuckDB → BigQuery à observer :
--   * division : SAFE_DIVIDE (renvoie NULL au lieu d'une erreur si diviseur = 0) ;
--   * noms de tables qualifiés `projet.jeu_de_donnees.table`.
-- =====================================================================
WITH marche AS (
  SELECT section_naf, libelle_section, classe_taille,
         SUM(nb_etablissements_actifs) AS nb_etablissements_actifs,
         SUM(nb_clients) AS nb_clients
  FROM `MON_PROJET.crm_sirene.mart_marche_sections`
  GROUP BY section_naf, libelle_section, classe_taille
)
SELECT
  *,
  ROUND(SAFE_DIVIDE(nb_clients, nb_etablissements_actifs), 4) AS taux_penetration,
  RANK() OVER (ORDER BY nb_etablissements_actifs - nb_clients DESC) AS rang_potentiel,
  ROUND(SUM(nb_etablissements_actifs) OVER (
          ORDER BY nb_etablissements_actifs DESC, section_naf, classe_taille
          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        / SUM(nb_etablissements_actifs) OVER (), 4) AS part_cumulee_marche
FROM marche
ORDER BY rang_potentiel;
