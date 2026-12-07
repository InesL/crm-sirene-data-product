# Étape 7 — Power BI : modèle, mesures DAX, tableau de bord

**Compétence** : S2 — Power BI (modélisation, DAX, tableaux de bord), la compétence la plus
rentable de ton plan (7 offres).
**Pré-requis** : Power BI Desktop (gratuit, Windows).
**Commande** : `make exporter VERS=/mnt/c/Users/<toi>/Documents/powerbi_crm`

## 7.1 Pourquoi copier les fichiers côté Windows ?

Power BI Desktop est une application Windows. Elle peut parfois lire un chemin
`\\wsl.localhost\Ubuntu\...`, mais un dossier Windows classique est plus fiable
(actualisation, droits). `make exporter VERS=…` écrit les exports dans `exports/` **et**
copie les Parquet dans le dossier Windows indiqué.

**Pourquoi Parquet plutôt que CSV ?** Les types (dates, booléens, nombres) sont conservés :
pas de virgule décimale mal interprétée, pas de code postal `01000` transformé en `1000`.
Le connecteur Parquet de Power BI Desktop lit les fichiers locaux.

## 7.2 Charger les données

1. *Accueil → Obtenir les données → Plus… → Parquet*.
2. Saisis le chemin, ex. `C:\Users\<toi>\Documents\powerbi_crm\mart_crm_enrichi.parquet`.
3. Répète pour `mart_marche_sections`, `mart_marche_communes`, `mart_qualite_crm`.
4. Dans Power Query, vérifie les types (`date_traitement` en Date, `est_ferme` en Vrai/Faux).

Astuce : crée un **paramètre** Power Query `DossierDonnees` contenant le chemin, et
utilise-le dans les quatre sources. Changer de dossier se fera en un seul endroit.

## 7.3 Modéliser : un schéma en étoile

Les tables de faits (`mart_crm_enrichi`, `mart_marche_sections`, `mart_marche_communes`)
partagent la section NAF. Crée une **dimension** commune (*Modélisation → Nouvelle table*) :

```DAX
Dim_Section =
DISTINCT (
    SELECTCOLUMNS (
        mart_marche_sections,
        "section_naf", mart_marche_sections[section_naf],
        "libelle_section", mart_marche_sections[libelle_section]
    )
)
```

Puis, dans la vue *Modèle*, relie `Dim_Section[section_naf]` (côté 1) aux trois colonnes
`section_naf` (côté plusieurs), filtrage dans un seul sens. Fais de même avec une
`Dim_Taille` sur `classe_taille`.

Pourquoi ? Un segment « Section » posé sur la page filtre **à la fois** les comptes CRM et
le marché. Sans dimension partagée, il faudrait relier deux tables de faits entre elles
(relation plusieurs-à-plusieurs), source classique de chiffres faux.

## 7.4 Mesures DAX

Crée une table vide `_Mesures` pour les ranger, puis :

```DAX
Comptes = COUNTROWS ( mart_crm_enrichi )

Comptes rapprochés =
CALCULATE ( [Comptes], NOT ISBLANK ( mart_crm_enrichi[siret_retenu] ) )

Taux de rapprochement = DIVIDE ( [Comptes rapprochés], [Comptes] )

Comptes sur établissement fermé =
CALCULATE ( [Comptes], mart_crm_enrichi[est_ferme] = TRUE () )

Segments à corriger =
CALCULATE (
    [Comptes],
    NOT ISBLANK ( mart_crm_enrichi[segment_recommande] ),
    mart_crm_enrichi[segment_crm] <> mart_crm_enrichi[segment_recommande]
)

Établissements actifs = SUM ( mart_marche_sections[nb_etablissements_actifs] )

Clients = SUM ( mart_marche_sections[nb_clients] )

Taux de pénétration = DIVIDE ( [Clients], [Établissements actifs] )

Potentiel = [Établissements actifs] - [Clients]
```

Deux réflexes DAX à retenir :
- `DIVIDE` plutôt que `/` : pas d'erreur si le dénominateur vaut 0 ;
- recalculer un taux par une **mesure** (rapport de sommes) au lieu de faire la somme ou la
  moyenne de la colonne `taux_penetration` : la moyenne de taux n'est pas le taux global.

## 7.5 Le rapport (3 pages)

1. **Qualité du CRM** (pour le data steward) : cartes `Comptes`, `Taux de rapprochement`,
   `Comptes sur établissement fermé`, `Segments à corriger` ; tableau `mart_qualite_crm`
   avec mise en forme conditionnelle sur `conforme` ; histogramme des comptes par
   `methode_rapprochement`.
2. **Marché et pénétration** (pour le marketing) : barres `Potentiel` par libellé de section ;
   matrice section × classe de taille avec `Taux de pénétration` ; segments `Dim_Section`,
   `Dim_Taille`.
3. **Liste d'actions** : table des comptes à corriger (filtre visuel :
   `methode_rapprochement` = ambigu ou aucun, ou `est_ferme` = Vrai, ou `est_doublon` = Vrai).

## 7.6 Versionner un rapport Power BI ?

Le `.pbix` est un fichier binaire : Git ne sait pas montrer ce qui a changé (il est dans
`.gitignore`). Power BI Desktop propose aussi un **format projet (`.pbip`)**, qui enregistre le
rapport et le modèle sous forme de fichiers texte, versionnables. Vérifie sa disponibilité
dans ta version (*Fichier → Enregistrer sous*) avant de l'adopter.

Pour ton portfolio : exporte le rapport en PDF ou fais des captures, et ajoute-les dans
`docs/img/` avec un lien dans le README.

## 7.7 Exercices

1. Ajoute une mesure `Part du marché couverte` = clients de la section / clients totaux,
   avec `ALL ( Dim_Section )`.
2. Crée un visuel « Pareto » : barres `Établissements actifs` par section, triées en ordre
   décroissant, et ligne `part_cumulee_marche`.
3. Ajoute une infobulle qui affiche la dénomination officielle et le score sur la liste d'actions.

✅ **Fin d'étape** : un rapport de 3 pages, des captures dans le dépôt.
