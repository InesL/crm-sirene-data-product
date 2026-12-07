# Étape 3 — Le CRM : générer, charger, nettoyer, dédoublonner

**Compétences** : S13 (modèle de données CRM), S1 (contrôles qualité en SQL), data stewardship.
**Fichiers** : `src/crm_sirene/crm_synthetique.py`, `sql/02_crm_nettoyage.sql`, `src/crm_sirene/transform.py`.
**Commandes** : `make crm` puis `make transformer`.

## 3.1 Le modèle de données d'un compte CRM B2B (simplifié)

| Champ | Rôle | Défauts fréquents |
|---|---|---|
| `id_compte` | clé technique du CRM | — |
| `raison_sociale` | saisie libre | casse, accents, forme juridique, fautes |
| `siret_saisi` | identifiant légal de l'**établissement** | vide, espaces, chiffre faux, établissement fermé |
| `code_postal`, `ville` | adresse | — |
| `segment_commercial` | saisi par le commercial | incohérent avec la taille réelle |
| `date_creation_compte` | historique | — |

Rappel : le **SIREN** (9 chiffres) identifie l'entreprise ; le **SIRET** (14 chiffres =
SIREN + NIC) identifie un établissement. Un CRM B2B qui rattache ses comptes au bon SIRET
peut ensuite profiter de toutes les données publiques indexées par SIRET.

## 3.2 Le générateur (`make crm`)

Il fabrique `data/crm/crm_comptes.csv` (séparateur `;`) à partir de sociétés de SIRENE,
avec 7 cas : `siret_exact` 55 %, `siret_formate` 10 %, `siret_absent` 13 %,
`siret_errone` 7 %, `etab_ferme` 5 %, `entreprise_inconnue` 5 %, `doublon` 5 %.

La **vérité terrain** (`crm_verite_terrain.csv`) n'est **jamais** lue par le pipeline,
seulement par l'évaluation (`make evaluer`) et les tests. Le tirage est **déterministe**
(graine dans `config/projet.yaml`) : deux exécutions donnent le même fichier.

Ouvre le CSV dans VS Code (extension Rainbow CSV) et repère toi-même quelques défauts.

## 3.3 Le nettoyage (`02_crm_nettoyage.sql`)

1. **Nettoyer le SIRET** : ne garder que les chiffres (`regexp_replace(…, '[^0-9]', '', 'g')`).
2. **Contrôler le SIRET** avec la **clé de Luhn** (macro `siret_luhn_valide`) :
   en partant de la droite, on double un chiffre sur deux (moins 9 si le double dépasse 9) ;
   la somme doit être un multiple de 10. Un chiffre faux est presque toujours détecté.
   Exception : La Poste (SIREN 356000000), dont les SIRET vérifient « somme des chiffres
   multiple de 5 ».
3. **Dédoublonner** avec des fonctions de fenêtrage :

```sql
first_value(id_compte) OVER groupe   AS id_compte_maitre,
row_number()           OVER groupe > 1 AS est_doublon
...
WINDOW groupe AS (PARTITION BY <clé> ORDER BY date_creation_compte, id_compte)
```

La clé de doublon est le SIRET s'il est fiable, sinon « nom normalisé + code postal ».
Le compte le plus ancien devient le **maître** : on ne supprime rien, on marque.
C'est la logique d'un outil de MDM (*Master Data Management*).

## 3.4 À faire

```bash
make crm
make transformer        # à ce stade : macros + nettoyage du CRM
uv run python -c "import duckdb; c=duckdb.connect('data/crm_sirene.duckdb'); c.sql('''
  SELECT siret_renseigne, siret_format_valide, siret_luhn_valide, est_doublon, count(*) nb
  FROM stg_crm GROUP BY ALL ORDER BY nb DESC''').show()"
```

## 3.5 Exercices

1. Écris une requête qui liste les groupes de doublons (clé, nombre de comptes, liste des
   `id_compte` avec `string_agg`).
2. Pourquoi la clé de Luhn ne suffit-elle pas à prouver qu'un SIRET existe ?
   (→ un SIRET peut être bien formé mais inconnu ; seul le rapprochement avec SIRENE le prouve)
3. Ajoute un contrôle : un code postal doit faire 5 chiffres. Où le mettre ?

✅ **Fin d'étape** : `stg_crm` existe ; `tests/test_crm.py` passe.
