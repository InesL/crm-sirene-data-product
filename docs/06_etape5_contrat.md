# Étape 5 — Le contrat de données (ODCS v3)

**Compétence** : S4 — data products et data contracts (la marche apprenable de l'offre
Data Catalog PO, la plus proche de ton POC Zeenea).
**Fichiers** : `contracts/mart_crm_enrichi.odcs.yaml`, `src/crm_sirene/contract.py`.
**Commande** : `make contrat`.

## 5.1 Data product et data contract en une phrase chacun

- Un **data product** est un jeu de données publié comme un produit : un propriétaire,
  des utilisateurs identifiés, une documentation, une qualité garantie, un cycle de vie.
- Un **data contract** est l'accord écrit, et **vérifiable par une machine**, entre le
  producteur et les consommateurs : schéma, sémantique, règles de qualité, engagement de
  service.

À lire : *Data Mesh Principles* (Martin Fowler) et la spécification ODCS (liens dans
`docs/SOURCES.md`).

## 5.2 Anatomie du contrat

| Bloc | Clés utilisées | Rôle |
|---|---|---|
| Fondamentaux | `apiVersion: v3.2.0`, `kind: DataContract`, `id`, `name`, `version`, `status`, `domain`, `dataProduct` | identité et version du contrat |
| Description | `purpose`, `usage`, `limitations` | à quoi sert le produit, et ce qu'il ne garantit pas |
| Équipe | `team.name`, `team.members[].username/role` | qui en répond |
| Schéma | `schema[].properties[]` : `logicalType`, `required`, `unique`, `primaryKey`, `logicalTypeOptions.pattern/minimum/maximum` | structure attendue |
| Qualité | `quality[]` de type `library` (`rowCount`…) ou `sql` (`query` + `mustBe`, `mustBeGreaterThan`, `mustBeBetween`) | règles mesurables |
| Service | `slaProperties` | fréquence de rafraîchissement |

Exemple de règle SQL au niveau de la table :

```yaml
- type: sql
  name: taux_rapprochement
  dimension: accuracy
  query: SELECT avg(CASE WHEN siret_retenu IS NOT NULL THEN 1 ELSE 0 END) FROM mart_crm_enrichi
  mustBeBetween: [0.85, 1]
```

La règle `siret_partage_hors_doublons` porte `severity: warning` : elle signale un problème
probable (doublon non détecté ou faux positif) **sans bloquer** la publication. Le
validateur maison traite `warning` ainsi ; un autre outil pourrait l'interpréter
différemment.

## 5.3 Pourquoi un validateur « maison » ?

Des outils existent (par exemple Data Contract CLI, qui lit les contrats ODCS v3). Écrire un
validateur de 150 lignes te fait comprendre **ce qu'ils font réellement** : chaque clé du
YAML devient une requête SQL de contrôle. En entretien, tu pourras l'expliquer simplement.

Le contrat est branché dans le pipeline : `make tout` **refuse d'exporter** si une règle
est en échec. C'est le principe *shift-left* : on arrête le défaut avant qu'il atteigne
Power BI.

## 5.4 À faire

```bash
make contrat
cat exports/rapport_contrat.json | head -30
```

Puis casse volontairement le contrat pour le voir réagir :
1. dans `sql/04_marts.sql`, section 4.1, remplace `e.libelle_commune,` par `e.libelle_commune AS commune,` ;
2. `make transformer contrat` → deux échecs : colonne absente **et** colonne non documentée ;
3. annule ta modification (`git restore sql/04_marts.sql`).

## 5.5 Exercices

1. Ajoute une règle : « moins de 3 % des comptes rapprochés pointent vers un établissement
   fermé ». Doit-elle être bloquante ou `warning` ? Justifie.
2. Passe la `version` du contrat à `1.1.0` en ajoutant une colonne. Pourquoi est-ce une
   version *mineure* ? Qu'est-ce qui imposerait une version `2.0.0` ?
3. Comment ce contrat apparaîtrait-il dans un catalogue (Zeenea, Collibra, DataHub) ?

✅ **Fin d'étape** : `make contrat` affiche 0 échec ; `tests/test_contrat.py` passe.
