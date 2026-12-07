-- =====================================================================
-- Évaluation du rapprochement contre la « vérité terrain » du CRM synthétique.
-- Variable attendue : verite_csv
-- Précision = parmi les SIRET proposés, part de justes.
-- Rappel    = parmi les comptes qui avaient un SIRET à trouver, part trouvée juste.
-- =====================================================================
WITH verite AS (
    SELECT * FROM read_csv(getvariable('verite_csv'), delim = ';', header = true, all_varchar = true)
),
j AS (
    SELECT v.cas, v.siret_attendu, m.siret_retenu, m.methode_rapprochement
    FROM verite v
    JOIN mart_crm_enrichi m USING (id_compte)
)
SELECT
    cas,
    count(*)                                                                    AS nb_comptes,
    count(*) FILTER (WHERE siret_retenu IS NOT DISTINCT FROM siret_attendu)     AS nb_corrects,
    count(*) FILTER (WHERE siret_retenu IS NOT NULL
                       AND siret_retenu IS DISTINCT FROM siret_attendu)         AS nb_faux_positifs,
    count(*) FILTER (WHERE siret_retenu IS NULL AND siret_attendu IS NOT NULL)  AS nb_non_trouves,
    round(count(*) FILTER (WHERE siret_retenu IS NOT DISTINCT FROM siret_attendu) / count(*), 3) AS taux_correct
FROM j
GROUP BY ROLLUP (cas)
ORDER BY cas NULLS LAST;
