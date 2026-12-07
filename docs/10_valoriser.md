# Valoriser le projet (CV, entretien, plan de compétences)

## Sur le CV

Une ligne « Projet » factuelle, avec le lien GitHub :

> **Data product CRM × SIRENE** (projet personnel, 2026) — enrichissement d'un CRM B2B par
> rapprochement avec le répertoire SIRENE (DuckDB/SQL : fenêtres, CTE, similarité de noms) ;
> contrat de données ODCS v3 bloquant ; tests pytest et CI GitHub Actions ; tableau de bord
> Power BI de la qualité et de la pénétration du marché.

N'ajoute « BigQuery » que si tu as fait l'étape 8.

## En entretien : le récit en 2 minutes

1. **Le problème** : un CRM B2B où les SIRET sont absents, mal saisis ou périmés ; des
   segments incohérents ; on ne sait pas quelle part du marché on couvre.
2. **La démarche** : architecture en couches ; rapprochement déterministe puis par le nom ;
   mesure de la qualité par une vérité terrain ; contrat de données qui bloque la publication.
3. **Les arbitrages** : seuil de similarité (précision contre rappel) ; exclusion des
   entrepreneurs individuels (RGPD) ; DuckDB plutôt qu'un entrepôt cloud pour ce volume.
4. **Le risque anticipé** : la bascule NAF 2025 de janvier 2027, détectée par le contrat.
5. **La suite** : passage à dbt, orchestration, catalogue (Zeenea/Collibra) alimenté par le contrat.

## Questions probables, et où trouver la réponse

| Question | Réponse dans |
|---|---|
| « Différence entre `ROW_NUMBER`, `RANK` et `DENSE_RANK` ? » | `sql/03_rapprochement.sql`, `sql/04_marts.sql` |
| « Comment dédoublonner sans perdre l'historique ? » | compte maître, `first_value` : étape 3 |
| « Qu'est-ce qu'un data contract ? Qui le signe ? » | étape 5 |
| « Comment mesurez-vous la qualité d'un référentiel ? » | `mart_qualite_crm`, 6 dimensions : étape 4 |
| « Pourquoi une table de dimension dans Power BI ? » | étape 7.3 |
| « Que fait votre CI ? » | étape 6 |

## Mettre à jour ton plan de compétences

Ce projet produit des **preuves** pour S1, S4, S13, S32 et S2 (et S12 avec l'étape 8). Quand
une étape est terminée, coche la compétence dans ta page « Plan de compétences » et ajoute
le lien du dépôt GitHub comme preuve.
