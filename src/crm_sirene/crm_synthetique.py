"""Étape 3 — Génère un export CRM SYNTHÉTIQUE, avec des défauts réalistes.

Pourquoi synthétique ? On n'a pas (et on ne doit pas utiliser) de vrai fichier client.
On part de vrais établissements SIRENE (des sociétés, pas des personnes physiques) et
on y injecte des erreurs typiques d'un CRM B2B, en gardant la « vérité terrain » à part
pour mesurer ensuite la qualité du rapprochement.

Répartition des cas (part du nombre de comptes demandé) :
    siret_exact          55 %  SIRET correct
    siret_formate        10 %  SIRET avec espaces/points (« 552 100 554 00019 »)
    siret_absent         13 %  SIRET vide : il faudra rapprocher par le nom
    siret_errone          7 %  un chiffre faux (clé de Luhn invalide)
    etab_ferme            5 %  SIRET d'un établissement fermé depuis
    entreprise_inconnue   5 %  société inventée, absente de SIRENE
    doublon               5 %  copie d'un compte existant, saisie plus tard
"""

from __future__ import annotations

import csv
import random
import unicodedata
from datetime import date, timedelta
from pathlib import Path

from crm_sirene.config import Config
from crm_sirene.db import connecter

REPARTITION = {
    "siret_exact": 0.55,
    "siret_formate": 0.10,
    "siret_absent": 0.13,
    "siret_errone": 0.07,
    "etab_ferme": 0.05,
    "entreprise_inconnue": 0.05,
    "doublon": 0.05,
}
SEGMENTS = ["Grands comptes", "PME", "TPE"]
FORMES = ["SAS", "SARL", "SA"]
MOTS_FICTIFS = [
    "Zorvane",
    "Quelmora",
    "Brivantis",
    "Tessilor",
    "Ondravex",
    "Pluvenia",
    "Kartalis",
    "Velmonde",
    "Sorbitane",
    "Fenovia",
    "Glauris",
    "Monterra",
]
ACTIVITES = ["Conseil", "Logistique", "Services", "Industries", "Digital", "Distribution"]


def segment_recommande(categorie: str | None, classe: str | None) -> str:
    """Même règle que dans sql/04_marts.sql (la dupliquer est volontaire : on vérifie
    dans les tests que Python et SQL restent d'accord)."""
    if categorie in ("GE", "ETI"):
        return "Grands comptes"
    if classe in ("10-49", "50-249", "250+"):
        return "PME"
    return "TPE"


def sans_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def bruiter_nom(nom: str, rng: random.Random, faute: bool) -> str:
    """Variantes de saisie : casse, accents, forme juridique, petite faute de frappe."""
    variante = rng.choice([str.upper, str.title, lambda x: x, sans_accents])(nom)
    if rng.random() < 0.3:
        variante = f"{variante} {rng.choice(FORMES)}"
    if faute and len(variante) > 6:
        i = rng.randrange(1, len(variante) - 1)
        variante = variante[:i] + variante[i + 1 :]  # une lettre oubliée
    return variante


def formater_siret(siret: str, rng: random.Random) -> str:
    if rng.random() < 0.5:
        return f"{siret[:3]} {siret[3:6]} {siret[6:9]} {siret[9:]}"
    return f"{siret[:9]}.{siret[9:]}"


def luhn_valide(s: str) -> bool:
    total = 0
    for i, ch in enumerate(s, start=1):
        d = int(ch)
        if i % 2 == 1:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def corrompre_siret(siret: str, rng: random.Random) -> str:
    """Change un chiffre jusqu'à obtenir une clé de Luhn invalide."""
    while True:
        i = rng.randrange(len(siret))
        nouveau = siret[:i] + str((int(siret[i]) + rng.randint(1, 9)) % 10) + siret[i + 1 :]
        if not luhn_valide(nouveau):
            return nouveau


def date_aleatoire(rng: random.Random, debut: date = date(2015, 1, 1), fin: date = date(2026, 11, 30)) -> date:
    return debut + timedelta(days=rng.randrange((fin - debut).days))


def _echantillon(con, condition: str, n: int, graine: int) -> list[dict]:
    """Échantillon déterministe : tri sur un hachage du SIRET et de la graine."""
    res = con.execute(f"""
        SELECT siret, denomination, code_postal, libelle_commune, categorie_entreprise, classe_taille
        FROM stg_etablissements
        WHERE denomination IS NOT NULL AND {condition}
        ORDER BY hash(siret || '{graine}')
        LIMIT {int(n)}
    """)
    colonnes = [d[0] for d in res.description]
    return [dict(zip(colonnes, ligne, strict=True)) for ligne in res.fetchall()]


def generer(cfg: Config) -> tuple[Path, Path]:
    n = int(cfg.crm["nb_comptes"])
    graine = int(cfg.crm["graine_aleatoire"])
    rng = random.Random(graine)
    nb = {cas: int(n * part) for cas, part in REPARTITION.items()}
    nb["siret_exact"] += n - sum(nb.values())  # le reste des arrondis

    with connecter(cfg) as con:
        n_actifs = nb["siret_exact"] + nb["siret_formate"] + nb["siret_absent"] + nb["siret_errone"]
        actifs = _echantillon(con, "est_actif", n_actifs, graine)
        fermes = _echantillon(con, "NOT est_actif", nb["etab_ferme"], graine)
        codes_postaux = [
            r[0]
            for r in con.execute(
                "SELECT DISTINCT code_postal FROM stg_etablissements WHERE code_postal IS NOT NULL ORDER BY 1"
            ).fetchall()
        ]
    if not actifs:
        raise RuntimeError("stg_etablissements est vide : lance d'abord `make staging`.")

    comptes: list[dict] = []
    verite: list[dict] = []

    def ajouter(cas: str, etab: dict | None, nom: str, siret_saisi: str, cp: str, ville: str) -> None:
        id_compte = f"CPT-{len(comptes) + 1:05d}"
        seg = segment_recommande(etab["categorie_entreprise"], etab["classe_taille"]) if etab else rng.choice(SEGMENTS)
        if rng.random() > 0.85:  # 15 % de segments mal saisis
            seg = rng.choice([s for s in SEGMENTS if s != seg])
        comptes.append(
            {
                "id_compte": id_compte,
                "raison_sociale": nom,
                "siret_saisi": siret_saisi,
                "code_postal": cp,
                "ville": ville,
                "segment_commercial": seg,
                "date_creation_compte": date_aleatoire(rng).isoformat(),
            }
        )
        verite.append({"id_compte": id_compte, "cas": cas, "siret_attendu": etab["siret"] if etab else ""})

    # Les comptes « actifs » sont répartis entre les cas qui portent sur un vrai établissement.
    cas_actifs = (
        ["siret_exact"] * nb["siret_exact"]
        + ["siret_formate"] * nb["siret_formate"]
        + ["siret_absent"] * nb["siret_absent"]
        + ["siret_errone"] * nb["siret_errone"]
    )
    for cas, e in zip(cas_actifs, actifs, strict=False):
        faute = cas in ("siret_absent", "siret_errone") and rng.random() < 0.3
        nom = bruiter_nom(e["denomination"], rng, faute)
        siret = {
            "siret_exact": e["siret"],
            "siret_formate": formater_siret(e["siret"], rng),
            "siret_absent": "",
            "siret_errone": corrompre_siret(e["siret"], rng),
        }[cas]
        ajouter(cas, e, nom, siret, e["code_postal"], e["libelle_commune"] or "")

    for e in fermes:
        ajouter(
            "etab_ferme",
            e,
            bruiter_nom(e["denomination"], rng, False),
            e["siret"],
            e["code_postal"],
            e["libelle_commune"] or "",
        )

    for _ in range(nb["entreprise_inconnue"]):
        nom = f"{rng.choice(MOTS_FICTIFS)} {rng.choice(ACTIVITES)} {rng.choice(MOTS_FICTIFS)}"
        ajouter("entreprise_inconnue", None, nom, "", rng.choice(codes_postaux), "")

    originaux = list(zip(comptes, verite, strict=True))
    for _ in range(nb["doublon"]):
        compte, v = rng.choice(originaux)
        copie = {
            **compte,
            "id_compte": f"CPT-{len(comptes) + 1:05d}",
            "date_creation_compte": date_aleatoire(
                rng, date.fromisoformat(compte["date_creation_compte"]) + timedelta(days=1), date(2026, 12, 1)
            ).isoformat(),
        }
        comptes.append(copie)
        verite.append({"id_compte": copie["id_compte"], "cas": "doublon", "siret_attendu": v["siret_attendu"]})

    # Mélange pour que l'ordre du fichier ne trahisse pas les cas.
    ordre = list(range(len(comptes)))
    rng.shuffle(ordre)
    sortie = cfg.chemin("crm")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    fichier_verite = sortie.with_name("crm_verite_terrain.csv")
    for chemin, lignes in ((sortie, comptes), (fichier_verite, verite)):
        with open(chemin, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=";")
            w.writeheader()
            w.writerows(lignes[i] for i in ordre)
    print(f"✓ {len(comptes)} comptes CRM synthétiques → {sortie}")
    print(f"✓ vérité terrain (à ne pas utiliser dans le pipeline !) → {fichier_verite}")
    return sortie, fichier_verite
