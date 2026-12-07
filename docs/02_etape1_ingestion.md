# Étape 1 — Ingestion des stocks SIRENE

**Compétences** : ingestion fiable, lignage (*lineage*) — socle de la gouvernance.
**Fichiers** : `src/crm_sirene/ingest.py`, `config/projet.yaml`.
**Commande** : `make telecharger` (≈ 2,8 Go, une seule fois).

## 1.1 Ce qu'on télécharge

Jeu de données INSEE *Base Sirene des entreprises et de leurs établissements (SIREN, SIRET)*
sur data.gouv.fr. Au 7 déc. 2026, on y trouve notamment :

| Ressource | Taille | Contenu |
|---|---|---|
| StockEtablissement (format parquet) | 2,1 Go | tous les établissements, actifs et fermés, dans leur état courant |
| StockUniteLegale (format parquet) | 688 Mo | les entreprises (unités légales) : dénomination, catégorie juridique, catégorie d'entreprise |

Points de vigilance relevés sur la page du producteur :
- les fichiers mis en ligne le 1er du mois décrivent le répertoire au **dernier jour du mois
  précédent** ; chaque mois remplace le précédent ;
- l'INSEE demande d'automatiser avec les **URL stables** ; c'est ce que fait le code
  (`https://www.data.gouv.fr/api/1/datasets/r/<identifiant>`).

## 1.2 Choix de conception

1. **Retrouver la ressource par son titre**, via l'API de data.gouv.fr, et non par un
   identifiant écrit en dur. Le titre change chaque mois (« 01 décembre 2026 ») : on utilise
   donc une expression régulière (`titre_regex` dans le YAML). Les identifiants relevés le
   7 déc. 2026 servent de **secours** si l'API ne répond pas.
2. **Téléchargement atomique** : écriture dans `xxx.parquet.part`, renommage à la fin. Un
   fichier `.parquet` présent est donc toujours complet. Si la connexion coupe, une nouvelle
   exécution **reprend** là où elle s'était arrêtée (en-tête HTTP `Range`).
3. **Manifeste** `data/raw/_manifest.json` : titre, identifiant, URL, taille, date de
   téléchargement. C'est le premier maillon du **lignage** : dans six mois, tu sauras
   exactement de quelle version de SIRENE vient ton tableau de bord.
4. **Bibliothèque standard** (`urllib`) plutôt que `requests` : une dépendance de moins.

## 1.3 À faire

```bash
make telecharger
cat data/raw/_manifest.json
uv run python -c "import duckdb; duckdb.sql(\"DESCRIBE SELECT * FROM 'data/raw/StockEtablissement.parquet'\").show(max_rows=100)"
```

La dernière commande affiche le **schéma réel** du fichier. Vérifie que les colonnes
utilisées à l'étape 2 existent bien (ex. `codeCommuneEtablissement`,
`activitePrincipaleEtablissement`, `nomenclatureActivitePrincipaleEtablissement`). C'est
ton premier réflexe de data steward : **ne jamais supposer le schéma d'une source**.

## 1.4 Questions pour vérifier ta compréhension

1. Pourquoi ne pas mettre `data/raw` dans Git ? (taille, données personnelles, régénérable)
2. Que se passe-t-il le 1er janvier si l'INSEE renomme le titre en « (Parquet) » ?
   → l'API ne trouve plus rien, le secours prend le relais **et affiche un avertissement** ;
   il faudra corriger `titre_regex`. Un test (`tests/test_ingest.py`) fige le comportement.
3. Quelle information du manifeste citerais-tu dans un *data catalog* (Zeenea, Collibra) ?

✅ **Fin d'étape** : deux fichiers Parquet et un manifeste dans `data/raw/`.
