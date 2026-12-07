# Architecture et choix d'outils

Chaque choix est écrit comme un mini **ADR** (*Architecture Decision Record*) :
contexte → options → décision → conséquences. C'est une pratique attendue d'un
Product Owner data : savoir justifier un choix, pas seulement le faire.

## Vue d'ensemble : une architecture en couches (« médaillon »)

| Couche | Ici | Rôle | Règle |
|---|---|---|---|
| **raw** (bronze) | `data/raw/*.parquet` + `_manifest.json` | copie fidèle de la source | on n'y touche jamais |
| **staging** (silver) | `stg_etablissements`, `stg_crm` | filtrer, typer, renommer, nettoyer | 1 table source → 1 table staging |
| **intermediate** | `int_rapprochement` | logique métier réutilisable | invisible pour les utilisateurs |
| **marts** (gold) | `mart_*` | tables publiées, documentées, sous contrat | c'est le **data product** |

Les préfixes `stg_`, `int_`, `mart_` reprennent les conventions répandues de dbt : si tu
passes à dbt plus tard (lacune S11 de ton plan), la structure sera déjà la bonne.

## ADR-1 — Source : stock SIRENE Parquet de l'INSEE sur data.gouv.fr

- **Contexte** : il faut une source open data, officielle, utile à un CRM B2B, et
  proche des offres visées (Data Steward CRM, AMOA, Data PO).
- **Options** : API Sirene (compte INSEE, quotas), fichiers CSV zippés, **fichiers Parquet**,
  jeux dérivés (ex. SIRENE géolocalisé d'Etalab).
- **Décision** : fichiers stock **Parquet** `StockEtablissement` et `StockUniteLegale`.
- **Pourquoi** :
  - publiés directement par l'INSEE, sous Licence Ouverte 2.0, mis à jour chaque mois ;
  - le format Parquet est proposé depuis juin 2025 et l'INSEE a annoncé l'abandon du
    CSV zippé au 1er janvier 2027 ;
  - le jeu SIRENE géolocalisé d'Etalab a été décommissionné en avril 2026 : on évite
    de bâtir sur une source arrêtée.
- **Conséquences** : 2,8 Go à télécharger une fois ; DuckDB lit le Parquet sans
  le charger entièrement en mémoire.

## ADR-2 — Moteur : DuckDB plutôt que PostgreSQL, pandas ou Spark

| Option | Pour | Contre |
|---|---|---|
| pandas | connu | lit tout en mémoire ; 2 Go de Parquet = lent et gourmand ; peu de SQL |
| PostgreSQL | standard d'entreprise | un serveur à installer et à charger ; inutile pour de l'analytique locale |
| Spark / Databricks | grandes volumétries | surdimensionné pour 3 Go, coûteux à mettre en place |
| **DuckDB** | base analytique *embarquée* (un fichier), lit Parquet/CSV directement, SQL très riche (`QUALIFY`, `GROUP BY ALL`, macros, `jaro_winkler_similarity`) | moins connu en entreprise |

- **Décision** : DuckDB 2.0.1 (version LTS sortie le 20 nov. 2026).
- **Conséquence** : tout le métier est en **SQL**, la compétence que tu dois prouver.
  Le SQL reste proche du standard : l'étape 8 le transpose sur BigQuery.

## ADR-3 — Orchestration : une petite CLI Python + Makefile, pas d'Airflow

- **Contexte** : 5 traitements qui s'enchaînent, lancés à la main une fois par mois.
- **Options** : scripts isolés, **CLI + Makefile**, Airflow / Dagster / dbt.
- **Décision** : `uv run crm-sirene <commande>` et des raccourcis `make`.
- **Pourquoi** : un orchestrateur apporte planification, reprise et supervision, dont on
  n'a pas besoin ici ; il ajouterait une infrastructure à maintenir. La CLI garde des
  étapes nettes et testables.
- **Conséquence** : si le projet grandit, chaque commande devient une tâche d'un DAG.

## ADR-4 — SQL dans des fichiers `.sql`, paramètres par `SET VARIABLE`

- Le SQL n'est pas noyé dans des chaînes Python : il se lit, se relit en revue de code
  et se teste à part.
- Les paramètres (département, seuils, chemins) passent par
  `SET VARIABLE nom = valeur` puis `getvariable('nom')` dans le SQL. On évite ainsi de
  construire du SQL par concaténation (source classique d'erreurs et d'injections).

## ADR-5 — Données de test : un CRM synthétique avec vérité terrain

- **Contexte** : aucun vrai fichier client ne peut être utilisé (confidentialité, RGPD).
- **Décision** : générer un CRM à partir de **sociétés** réelles de SIRENE, y injecter
  des défauts typiques (SIRET mal formaté, absent, erroné, établissement fermé, doublon,
  société inconnue) et garder à part la **vérité terrain**.
- **Bénéfice** : on peut **mesurer** la qualité du rapprochement (précision par cas),
  ce qui est impossible sur un vrai CRM sans contrôle manuel.

## ADR-6 — Contrat de données au format ODCS v3

- **Options** : documentation libre (wiki), schéma dbt, **Open Data Contract Standard**.
- **Décision** : ODCS v3 (Linux Foundation / Bitol), en YAML, versionné avec le code.
- **Pourquoi** : standard ouvert, lisible par des outils (Data Contract CLI, DataHub,
  OpenMetadata…), et qui couvre à la fois le schéma, la qualité et l'engagement de service.
- **Conséquence** : un validateur maison (`contract.py`) bloque l'export si le contrat
  n'est pas respecté. On ne publie pas un data product cassé.

## ADR-7 — Restitution : Power BI Desktop, alimenté en Parquet

- Power BI est l'exigence la plus fréquente de tes 27 offres (7 offres).
- Power BI Desktop est une application Windows : on lui donne des fichiers Parquet
  (connecteur natif) copiés sur le disque Windows. Le CSV est aussi exporté pour Excel.

## ADR-8 — Qualité logicielle : pytest, Ruff, GitHub Actions

- Tests sur **données factices au format SIRENE** fabriquées à la volée : rapides,
  sans réseau, rejouables par la CI.
- Ruff (lint + formatage) : un seul outil, rapide.
- GitHub Actions : la CI prouve à un recruteur que le projet s'installe et passe ses
  tests sur une machine neuve.

## Protection des données personnelles (RGPD)

SIRENE contient des données à caractère personnel (entrepreneurs individuels). L'INSEE
rappelle que les personnes en **diffusion partielle** ne doivent voir leurs informations ni
rediffusées, ni utilisées à des fins de prospection. Le staging exclut donc :
- les unités de catégorie juridique **1000** (entrepreneur individuel) ;
- les unités et établissements dont le statut de diffusion n'est pas `O`.

Les fichiers de données (`data/`, `exports/`) sont exclus de Git (`.gitignore`).
