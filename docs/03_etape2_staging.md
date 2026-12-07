# Étape 2 — Staging : un département, typé, sans personnes physiques

**Compétences** : S1 (SQL), gouvernance (RGPD, référentiels).
**Fichiers** : `sql/00_macros.sql`, `sql/01_staging.sql`, `seeds/*.csv`, `src/crm_sirene/staging.py`.
**Commande** : `make staging` (ou `make staging DEP=69`).

## 2.1 Ce que fait `01_staging.sql`

1. Charge deux **référentiels versionnés** (*seeds*) :
   - `seeds/naf_rev2_sections.csv` : les 88 divisions de la NAF rév. 2 et leur section (A à U) ;
   - `seeds/tranches_effectifs.csv` : les codes de tranche d'effectifs SIRENE et un
     regroupement en classes de taille **propre au projet** (0, 1-9, 10-49, 50-249, 250+).
2. Lit les établissements du département (`codeCommuneEtablissement LIKE '92%'`).
3. Joint les unités légales pour récupérer la dénomination et la catégorie d'entreprise.
4. **Exclut** les entrepreneurs individuels (catégorie juridique `1000`) et toute unité
   dont le statut de diffusion n'est pas `O`.
5. Convertit tout en `VARCHAR` avant usage : on ne dépend pas des types choisis par le
   producteur, et un changement de type en amont ne casse pas le pipeline.

## 2.2 Notions SQL à maîtriser ici

| Notion | Où | À retenir |
|---|---|---|
| CTE (`WITH etab AS (...)`) | début du fichier | découper une requête en étapes nommées et lisibles |
| Filtre sur sous-requête (`IN (SELECT …)`) | CTE `ul` | ne lire que les entreprises utiles |
| `LEFT JOIN` vers un référentiel | sections, tranches | ne pas perdre un établissement dont le code est inconnu |
| Macro (`CREATE MACRO`) | `00_macros.sql` | une règle métier écrite **une seule fois** |

La macro `normaliser_nom` prépare l'étape 4 : minuscules, sans accents, sans points
(`S.A.S.` → `sas`), sans ponctuation, sans forme juridique.

## 2.3 ⚠ Bascule NAF 2025 (janvier 2027)

D'après la page du producteur, les codes APE passent en **NAF 2025** au 1er janvier 2027,
avec une bascule des fichiers stock et de l'API prévue le **5 janvier 2027**. Depuis
décembre 2025, le code NAF 2025 est déjà diffusé à titre informatif dans des colonnes
supplémentaires (`activitePrincipaleNAF25Etablissement`).

Conséquence pour toi : avec un stock téléchargé après la bascule, la jointure sur
`ref_naf_sections` (nomenclature `NAFRev2`) ne trouvera plus de section. `make staging`
affiche un tableau **« Nomenclatures d'activité rencontrées »** avec la colonne
`sans_section`, et le contrat de l'étape 5 échouera sur la règle « Tout compte rapproché
doit avoir une section ». C'est voulu : **le contrat détecte la rupture amont**.

👉 **Exercice bonus** : ajoute à `seeds/` le référentiel NAF 2025 (structure téléchargeable
sur insee.fr, page « NAF 2025 – Téléchargement des fichiers ») avec la clé
`nomenclature = <valeur réelle observée>` et fais repasser le contrat au vert.

## 2.4 À faire

```bash
make staging
```

Lis les deux tableaux affichés, puis explore la base :

```bash
uv run python -c "import duckdb; c=duckdb.connect('data/crm_sirene.duckdb'); c.sql('''
  SELECT section_naf, libelle_section, count(*) AS nb
  FROM stg_etablissements WHERE est_actif GROUP BY ALL ORDER BY nb DESC''').show()"
```

## 2.5 Questions

1. Pourquoi garder les établissements **fermés** en staging alors que le marché ne compte
   que les actifs ? (→ pour détecter les comptes CRM qui pointent vers un établissement fermé)
2. Qu'apporte un *seed* versionné par rapport à une table recopiée à la main dans la base ?
3. Où documenterais-tu la règle d'exclusion RGPD pour qu'un auditeur la trouve ?

✅ **Fin d'étape** : `stg_etablissements` existe ; `make tests` passe (`test_staging.py`, `test_regles_sql.py`).
