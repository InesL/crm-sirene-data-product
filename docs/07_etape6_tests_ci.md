# Étape 6 — Tests automatisés et intégration continue

**Compétences** : tests automatisés (partie de S24), industrialisation.
**Fichiers** : `tests/`, `.github/workflows/ci.yml`, `pyproject.toml` (sections `tool.*`).
**Commandes** : `make tests`, `make lint`.

## 6.1 Stratégie de test

| Niveau | Fichier | Ce qui est vérifié |
|---|---|---|
| Unitaire (SQL) | `test_regles_sql.py` | clé de Luhn (dont un SIRET réel et l'exception La Poste), normalisation des noms, validation du département |
| Unitaire (Python) | `test_ingest.py` | choix de la bonne ressource data.gouv.fr par son titre |
| Intégration | `test_staging.py` | filtre du département, exclusion des entrepreneurs individuels et de la diffusion partielle |
| Intégration | `test_crm.py` | nettoyage des SIRET, détection Luhn, doublons |
| Bout en bout | `test_rapprochement.py` | qualité du rapprochement **par cas**, cohérence Python/SQL de la segmentation |
| Contrat | `test_contrat.py` | le contrat passe sur des données saines **et** échoue sur des données cassées |
| Export | `test_export.py` | les fichiers pour Power BI sont produits |

L'astuce : `tests/conftest.py` **fabrique des fichiers Parquet factices avec les mêmes noms
de colonnes que SIRENE** (260 entreprises, 3 codes postaux, des cas pièges). Les tests
tournent en quelques secondes, sans réseau, et rejouent tout le pipeline.

Les *fixtures* pytest sont chaînées (`apres_staging` → `apres_crm`) et ont une portée
`session` : le pipeline n'est exécuté qu'une fois pour tous les tests.

Un test qui vérifie qu'une **violation est détectée** (`test_contrat_detecte_une_violation`)
vaut autant qu'un test qui vérifie que tout va bien : un contrôle qui ne sonne jamais est
peut-être débranché.

## 6.2 Intégration continue (GitHub Actions)

`.github/workflows/ci.yml`, à chaque `push` :
1. récupère le code (`actions/checkout`) ;
2. installe uv (`astral-sh/setup-uv`) ;
3. recrée l'environnement **exactement** à partir de `uv.lock` (`uv sync --locked`) ;
4. lance Ruff puis pytest.

Une fois le dépôt poussé sur GitHub, l'onglet *Actions* affiche le résultat. Tu peux
ajouter le badge de statut au README (menu « … » du workflow → *Create status badge*).

## 6.3 À faire

```bash
make lint
make tests
uv run pytest -k luhn -v        # ne lancer que les tests dont le nom contient « luhn »
```

Dans VS Code : onglet *Testing* (fiole), chaque test se lance et se débogue d'un clic.

## 6.4 Exercices

1. Écris un test qui vérifie que `mart_qualite_crm` contient bien 7 indicateurs.
2. Introduis un bug (ex. `i % 2 = 0` au lieu de `1` dans la macro de Luhn) et regarde
   quels tests échouent. Annule avec `git restore`.
3. Pousse une branche sur GitHub et ouvre une *pull request* : la CI tourne sur la PR.

✅ **Fin d'étape** : CI verte sur GitHub.
