# Étape 4 — SQL avancé : rapprocher le CRM de SIRENE et publier les marts

**Compétences** : S1 (fenêtres, CTE, `QUALIFY`, similarité), S32 (enrichissement,
segmentation), S4 (data product).
**Fichiers** : `sql/03_rapprochement.sql`, `sql/04_marts.sql`, `sql/analyses/evaluation_rapprochement.sql`.
**Commandes** : `make transformer` puis `make evaluer`.

## 4.1 Le rapprochement en deux temps

**1. Déterministe** : le SIRET nettoyé existe dans `stg_etablissements` → rapproché
(`siret_exact` ou `siret_nettoye`), score 1.

**2. Probabiliste** pour les autres : même code postal, puis similarité des noms normalisés
avec `jaro_winkler_similarity` (entre 0 et 1 ; 1 = identiques).

Le piège : une même entreprise a souvent **plusieurs établissements** dans un code postal.
Sans précaution, deux candidats ont le même score et le compte devient « ambigu » à tort.
D'où deux fenêtres successives :

```sql
-- a) garder le meilleur établissement PAR ENTREPRISE (actif, puis siège)
QUALIFY row_number() OVER (PARTITION BY id_compte, siren
                           ORDER BY score DESC, est_actif DESC, est_siege DESC, siret) = 1
-- b) classer les ENTREPRISES et mesurer l'écart avec la suivante
row_number() OVER w AS rang, score - lead(score) OVER w AS ecart_suivant
```

Règles (paramètres dans `config/projet.yaml`) :
- score du 1er candidat ≥ **0,92** sinon `aucun` ;
- écart avec le 2e < **0,02** → `ambigu` (le SIRET candidat est conservé à part,
  pour une revue humaine, mais n'est pas retenu).

`QUALIFY` filtre sur le résultat d'une fonction de fenêtrage, comme `HAVING` filtre sur
un agrégat. DuckDB, Snowflake et BigQuery le proposent ; PostgreSQL non (il faut une
sous-requête).

## 4.2 Les 4 marts

| Table | Grain | Usage |
|---|---|---|
| `mart_crm_enrichi` | 1 ligne par compte CRM | **le data product** : SIRET retenu, méthode, score, secteur, taille, établissement fermé, doublon, segment recommandé |
| `mart_marche_sections` | section NAF × classe de taille | taille du marché, clients, **taux de pénétration**, potentiel, rang, part cumulée (Pareto) |
| `mart_marche_communes` | commune × section | répartition géographique du marché |
| `mart_qualite_crm` | 1 ligne par indicateur | tableau de bord du data steward (complétude, validité, exactitude, fraîcheur, unicité, cohérence) |

Fonctions de fenêtrage à lire attentivement dans `mart_marche_sections` :

```sql
rank() OVER (ORDER BY potentiel DESC)                                  -- classement
sum(n) OVER (ORDER BY n DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
  / sum(n) OVER ()                                                     -- part cumulée
```

**Segmentation** (règle à valider avec le métier) : catégorie INSEE GE ou ETI →
« Grands comptes » ; sinon établissement de 10 salariés et plus → « PME » ; sinon « TPE ».
La même règle existe en Python (générateur) : un test vérifie que les deux restent d'accord.

Les **seuils** de `mart_qualite_crm` (90 %, 95 %…) sont des hypothèses de travail.
En entreprise, ils se négocient avec les propriétaires métier des données.

## 4.3 À faire

```bash
make transformer
make evaluer
```

`make evaluer` compare le résultat à la vérité terrain, cas par cas
(`nb_corrects`, `nb_faux_positifs`, `nb_non_trouves`). Sur les données factices des tests,
le taux global est d'environ 97 % ; les erreurs viennent du rapprochement par le nom.

## 4.4 Ce que l'évaluation t'apprend (à dire en entretien)

- Les cas **déterministes** (SIRET présent, même mal formaté, même fermé) sont fiables à 100 %.
- Le rapprochement **par le nom** retrouve l'**entreprise**, pas toujours le bon
  **établissement** : si la société a deux sites dans le même code postal, on choisit le
  siège ou l'actif. C'est une limite à documenter dans le contrat.
- Monter le seuil réduit les faux positifs mais augmente les non trouvés :
  c'est un arbitrage **précision / rappel**, à décider avec le métier.

## 4.5 Exercices

1. Passe `seuil_similarite_nom` à 0,85 puis 0,97 ; relance `make transformer evaluer`
   et note l'effet sur les faux positifs et les non trouvés.
2. Ajoute à `mart_marche_sections` la colonne `taux_penetration_moyen_section` avec
   `avg(taux_penetration) OVER (PARTITION BY section_naf)`.
3. Écris la requête « top 3 des classes de taille par section selon le potentiel »
   (indice : `QUALIFY rank() OVER (PARTITION BY section_naf ORDER BY …) <= 3`).

✅ **Fin d'étape** : 4 marts ; `tests/test_rapprochement.py` passe.
