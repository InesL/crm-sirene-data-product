# Étape 8 (optionnelle) — Rejouer l'analyse sur BigQuery

**Compétence** : S12 — GCP / BigQuery (exigé par l'offre L'Oréal).
**Fichier** : `sql/bigquery/marche_sections.sql`.
**Coût** : 0 € avec le *bac à sable* BigQuery.

## 8.1 Le bac à sable BigQuery (*sandbox*)

D'après la documentation Google Cloud :
- pas de carte bancaire ni de compte de facturation ;
- mêmes limites gratuites que l'offre gratuite : **10 Go** de stockage actif et
  **1 To** de données traitées par les requêtes chaque mois ;
- toutes les tables, vues et partitions **expirent après 60 jours** ;
- certaines fonctions ne sont pas disponibles, dont les instructions DML
  (`INSERT`, `UPDATE`, `DELETE`) et le *streaming*.

Nos marts font quelques Mo : on est très loin des limites. On charge des fichiers (ce n'est
pas du DML) puis on lance des `SELECT`.

## 8.2 Mise en place

1. Ouvre la console BigQuery (`console.cloud.google.com/bigquery`) avec un compte Google
   et crée un projet.
2. Crée un **jeu de données** `crm_sirene` (région : `EU`).
3. Pour chaque fichier de `exports/` : *Créer une table → Source : Importer → format
   Parquet*, nom de table identique au fichier (ex. `mart_marche_sections`).
4. Ouvre `sql/bigquery/marche_sections.sql`, remplace `MON_PROJET` par l'identifiant de
   ton projet, exécute.

Avant d'exécuter, regarde en haut à droite de l'éditeur le **volume de données que la
requête va traiter** : c'est ce qui est facturé hors bac à sable. Réflexe FinOps à
citer en entretien.

## 8.3 Ce que tu compares

| Sujet | DuckDB | BigQuery |
|---|---|---|
| Exécution | embarqué, sur ton PC | service géré, sans serveur à administrer |
| Nom de table | `mart_marche_sections` | `` `projet.jeu.table` `` |
| Division par zéro | `1/0` renvoie `inf` (testé sur DuckDB 2.0.1) ; `TRY(...)` renvoie NULL | `/` lève une erreur ; `SAFE_DIVIDE` renvoie NULL |
| `QUALIFY`, fenêtres | oui | oui |
| Coût | ta machine | au volume lu (hors offre gratuite) |

## 8.4 Exercices

1. Transpose la requête de l'exercice 4.5-3 (« top 3 par section ») en BigQuery.
2. Crée une vue `v_potentiel` ; branche Power BI dessus avec le connecteur Google BigQuery.
3. Note dans ce document les différences de syntaxe rencontrées : c'est une très bonne
   matière pour un entretien technique.

✅ **Fin d'étape** : la même analyse tourne sur deux moteurs.
