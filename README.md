# CRM × SIRENE — un data product B2B de bout en bout

Mini-projet de formation guidé pas à pas. Tu pars d'un export CRM B2B « sale » (synthétique)
et tu l'enrichis avec la **base SIRENE de l'INSEE** (open data) pour produire un
**data product** documenté par un **contrat de données**, contrôlé par des **tests**, et
restitué dans **Power BI**.

Le projet cible les lacunes du parcours express de ton plan de compétences
(Plan de compétences, 7 déc. 2026) :

| Id plan | Compétence | Où elle est travaillée |
|---|---|---|
| S1 | SQL avancé (fenêtres, CTE, contrôles qualité) | étapes 2 à 4 : `sql/*.sql` |
| S4 | Data products et data contracts | étape 5 : `contracts/*.odcs.yaml` |
| S13 | CRM : modèle de données et intégration | étapes 3 et 4 : nettoyage, dédoublonnage, rapprochement |
| S32 | Données marketing : segmentation, enrichissement | étape 4 : `mart_crm_enrichi`, `mart_marche_sections` |
| S2 | Power BI (modélisation, DAX, tableaux de bord) | étape 7 : `docs/08_etape7_power_bi.md` |
| S12 | GCP / BigQuery (optionnel) | étape 8 : `docs/09_etape8_bigquery.md` |
| S24 (en partie) | Tests automatisés | étape 6 : `tests/`, GitHub Actions |

## Le parcours

Chaque étape correspond à **un commit et un tag Git** (`etape-00` … `etape-08`).
Lis le document de l'étape, puis regarde ce que le commit a changé : `git show etape-03 --stat`.

| Étape | Tag | Document | Ce que tu produis |
|---|---|---|---|
| 0 | `etape-00` | [Installation WSL + VS Code](docs/00_installation_wsl_vscode.md) · [Architecture et choix](docs/01_architecture_et_choix.md) | environnement reproductible |
| 1 | `etape-01` | [Ingestion](docs/02_etape1_ingestion.md) | `data/raw/*.parquet` + manifeste de lignage |
| 2 | `etape-02` | [Staging](docs/03_etape2_staging.md) | `stg_etablissements` (un département, sans personnes physiques) |
| 3 | `etape-03` | [CRM et nettoyage](docs/04_etape3_crm_nettoyage.md) | CRM synthétique, clé de Luhn, doublons |
| 4 | `etape-04` | [SQL avancé : rapprochement et marts](docs/05_etape4_rapprochement_marts.md) | 4 tables « marts » |
| 5 | `etape-05` | [Contrat de données ODCS](docs/06_etape5_contrat.md) | contrat YAML + validateur |
| 6 | `etape-06` | [Tests et intégration continue](docs/07_etape6_tests_ci.md) | CI GitHub Actions |
| 7 | `etape-07` | [Power BI](docs/08_etape7_power_bi.md) | rapport `.pbix` (hors Git) |
| 8 | `etape-08` | [BigQuery (option)](docs/09_etape8_bigquery.md) · [Valoriser le projet](docs/10_valoriser.md) | requêtes BigQuery, pitch d'entretien |

Les sources et leur date de vérification sont dans [docs/SOURCES.md](docs/SOURCES.md).

## Démarrage rapide (dans un terminal WSL)

```bash
make installer          # crée .venv à partir de uv.lock
make tests              # 36 tests sur données factices, sans réseau
make telecharger        # ~2,8 Go depuis data.gouv.fr (une seule fois)
make tout               # staging → CRM → transformations → contrat → export
make evaluer            # précision du rapprochement contre la vérité terrain
make exporter VERS=/mnt/c/Users/<toi>/Documents/powerbi_crm   # pour Power BI
```

Changer de département : `make tout DEP=69` (ou modifier `config/projet.yaml`).

## Architecture en une image

```mermaid
flowchart LR
    A[data.gouv.fr<br/>Stock SIRENE Parquet] -->|ingest.py| B[(data/raw)]
    B -->|01_staging.sql| C[stg_etablissements]
    C -->|crm_synthetique.py| D[CRM synthétique CSV]
    D -->|02_crm_nettoyage.sql| E[stg_crm]
    C --> F[int_rapprochement]
    E -->|03_rapprochement.sql| F
    F -->|04_marts.sql| G[mart_crm_enrichi<br/>mart_marche_*<br/>mart_qualite_crm]
    G -->|contract.py + ODCS| H{Contrat OK ?}
    H -->|oui| I[exports/*.parquet] --> J[Power BI]
    H -->|non| K[export bloqué]
```

## Structure du dépôt

```
config/projet.yaml        paramètres (département, seuils, sources)
src/crm_sirene/           code Python (une étape = un module)
sql/                      transformations SQL, exécutées dans l'ordre 00 → 04
seeds/                    petits référentiels versionnés (sections NAF, tranches d'effectifs)
contracts/                contrat de données ODCS du data product
tests/                    tests pytest sur données factices au format SIRENE
docs/                     le guide pas à pas
data/, exports/           générés, ignorés par Git
```

## Avertissements

- Le CRM est **synthétique** : il est fabriqué à partir de sociétés réelles de SIRENE,
  mais aucun compte n'existe dans un vrai CRM.
- SIRENE contient des données personnelles. Le projet exclut les entrepreneurs individuels
  et les unités en diffusion partielle, et n'utilise pas les données pour de la prospection.
- Les codes d'activité basculent en **NAF 2025 début janvier 2027** : voir l'étape 2.

Licence des données SIRENE : Licence Ouverte / Open Licence 2.0 (INSEE, via data.gouv.fr).
