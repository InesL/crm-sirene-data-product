# Sources et vérifications

Toutes les sources ci-dessous ont été consultées le **7 décembre 2026**. Les informations
datées (versions, calendrier NAF 2025, identifiants de fichiers) sont à revérifier avant
de les citer plus tard.

## Données

| Sujet | Source | Ce qui en est tiré |
|---|---|---|
| Stock SIRENE (Parquet), licence, fréquence, URL stables, NAF 2025, abandon du CSV au 1er janv. 2027 | data.gouv.fr — *Base Sirene des entreprises et de leurs établissements (SIREN, SIRET)* : https://www.data.gouv.fr/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret | ressources, tailles, identifiants de secours, règles de mise à jour |
| Décommissionnement du SIRENE géolocalisé d'Etalab (avril 2026) | https://www.data.gouv.fr/datasets/base-sirene-des-etablissements-siret-geolocalisee-avec-la-base-dadresse-nationale-ban | justification de l'ADR-1 |
| Diffusion partielle, interdiction de rediffusion et de prospection | data.gouv.fr — *API Sirene open data* : https://www.data.gouv.fr/dataservices/api-sirene-open-data/ ; INSEE — *Demander la modification de son statut de diffusion* : https://www.insee.fr/fr/information/7456564 | règle d'exclusion RGPD du staging |
| NAF rév. 2 (sections et divisions) | INSEE — https://insee.fr/fr/information/2120875 et https://insee.fr/fr/information/2406147 | `seeds/naf_rev2_sections.csv` (88 divisions, 21 sections) |
| NAF 2025 (structure, table de correspondance) | INSEE — https://www.insee.fr/fr/information/8617910 | exercice bonus de l'étape 2 |
| Catégories juridiques (1000 = entrepreneur individuel) | INSEE — https://www.insee.fr/fr/information/2028129 | filtre du staging |
| SIRET réel utilisé dans un test (STOCKS DIFFUSION, siège) | avis de situation INSEE : https://api-avis-situation-sirene.insee.fr/identification/pdf/33011969400033 | `test_luhn_siret_reel` |

Les codes de tranches d'effectifs (`seeds/tranches_effectifs.csv`) et la règle de Luhn
(dont l'exception La Poste) sont repris de la documentation SIRENE de l'INSEE mais n'ont
**pas été revérifiés en ligne le 7 déc. 2026** : compare-les à la documentation des
variables de l'API Sirene avant de les citer. La règle de Luhn est en revanche confirmée
par le test sur un SIRET réel. Les classes de taille (0, 1-9, 10-49, 50-249, 250+) sont un
**regroupement propre au projet**.

## Outils

| Outil | Source | Ce qui en est tiré |
|---|---|---|
| DuckDB 2.0.1 LTS (20 nov. 2026) | https://duckdb.org/2026/11/20/announcing-duckdb-201 | version épinglée ; fonctions testées dans ce dépôt |
| uv (installation, `uv sync`, `uv.lock`) | https://docs.astral.sh/uv/getting-started/installation/ | étape 0 |
| Open Data Contract Standard v3 | https://bitol-io.github.io/open-data-contract-standard/ ; Data Contract CLI : https://cli.datacontract.com/open-data-contract-standard et https://cli.datacontract.com/quality-rules | structure du contrat, règles `library`/`sql`, `mustBe`, `mustBeGreaterThan`, `mustBeBetween` |
| Connecteur Parquet de Power Query / Power BI | https://learn.microsoft.com/power-query/connectors/parquet | étape 7 |
| Bac à sable BigQuery (10 Go, 1 To/mois, expiration 60 jours, pas de DML) | https://cloud.google.com/bigquery/docs/sandbox | étape 8 |
| GitHub Actions `astral-sh/setup-uv` | https://github.com/astral-sh/setup-uv | `.github/workflows/ci.yml` |

## Lectures recommandées (déjà vérifiées dans ton plan de compétences)

- Martin Fowler — *Data Mesh Principles* : https://martinfowler.com/articles/data-mesh-principles.html
- Mode — *Advanced SQL Tutorial* : https://mode.com/sql-tutorial/intro-to-advanced-sql
- Microsoft Learn — parcours Power BI : https://learn.microsoft.com/fr-fr/training/powerplatform/power-bi
- Google Cloud Skills Boost — *BigQuery for Data Analysts* : https://cloudskillsboost.google/course_templates/865

## Ce qui n'a pas pu être vérifié depuis l'environnement de construction

- Le téléchargement réel des 2,8 Go et le **schéma exact** des fichiers Parquet de décembre
  2026 : l'environnement de construction n'avait pas accès à data.gouv.fr. Le code a été
  testé sur des fichiers factices aux mêmes noms de colonnes. Lance la commande `DESCRIBE`
  de l'étape 1 et signale toute colonne absente.
- Le comportement de Power BI Desktop et de la console BigQuery (interfaces graphiques).
