"""Données factices au FORMAT SIRENE (mêmes noms de colonnes) pour tester sans réseau.

Les fichiers Parquet sont fabriqués à la volée dans un dossier temporaire :
le pipeline complet tourne en quelques secondes, en local comme sur GitHub Actions.
"""

from __future__ import annotations

import random
from pathlib import Path

import duckdb
import pytest
import yaml

from crm_sirene.config import FICHIER_CONFIG, charger_config

MOTS_A = [
    "Atlas",
    "Boreal",
    "Cobalt",
    "Delta",
    "Equinoxe",
    "Fjord",
    "Granit",
    "Helios",
    "Iris",
    "Jade",
    "Krypton",
    "Lumen",
    "Mistral",
    "Nova",
    "Opale",
    "Pivot",
    "Quartz",
    "Rubis",
    "Sirius",
    "Topaze",
]
MOTS_B = [
    "Conseil",
    "Logistique",
    "Batiment",
    "Informatique",
    "Restauration",
    "Medical",
    "Transports",
    "Immobilier",
    "Energie",
    "Formation",
]
CODES_POSTAUX = ["92100", "92200", "92300"]
COMMUNES = {
    "92100": ("92012", "BOULOGNE-BILLANCOURT"),
    "92200": ("92051", "NEUILLY-SUR-SEINE"),
    "92300": ("92044", "LEVALLOIS-PERRET"),
}
NAF = ["62.01Z", "70.22Z", "41.20A", "56.10A", "86.21Z", "49.41A", "68.20B", "85.59A", "47.11B", "35.11Z"]
TRANCHES = ["NN", "00", "01", "02", "03", "11", "12", "21", "22", "31", "32", "41"]


def luhn_ok(s: str) -> bool:
    total = 0
    for rang, ch in enumerate(reversed(s), start=1):
        d = int(ch)
        if rang % 2 == 0:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def completer_luhn(prefixe: str) -> str:
    return next(prefixe + str(c) for c in range(10) if luhn_ok(prefixe + str(c)))


def fabriquer_sirene(dossier: Path, graine: int = 7) -> None:
    rng = random.Random(graine)
    etabs, uls = [], []
    noms = [f"{a} {b}" for a in MOTS_A for b in MOTS_B]
    rng.shuffle(noms)
    for i, nom in enumerate(noms[:260]):
        siren = completer_luhn(f"{80000000 + i * 37:08d}")
        cas = "normal"
        if i % 40 == 0:
            cas = "ei"  # entrepreneur individuel : doit être exclu
        elif i % 41 == 0:
            cas = "diffusion_p"  # diffusion partielle : doit être exclu
        uls.append(
            {
                "siren": siren,
                "denominationUniteLegale": nom.upper(),
                "categorieJuridiqueUniteLegale": "1000" if cas == "ei" else rng.choice(["5710", "5499", "5599"]),
                "categorieEntreprise": rng.choice(["PME", "PME", "PME", "ETI", "GE", None]),
                "statutDiffusionUniteLegale": "P" if cas == "diffusion_p" else "O",
            }
        )
        nb_etab = 2 if i % 9 == 0 else 1
        for j in range(nb_etab):
            cp = CODES_POSTAUX[i % 3]
            commune, libelle = COMMUNES[cp]
            if i % 25 == 0 and j == 0:
                commune, libelle, cp = "75056", "PARIS", "75008"  # hors département
            etat = "F" if i % 15 == 0 else "A"
            etabs.append(
                {
                    "siren": siren,
                    "nic": None,
                    "siret": completer_luhn(f"{siren}{j + 1:04d}"),
                    "statutDiffusionEtablissement": "P" if cas == "diffusion_p" else "O",
                    "dateCreationEtablissement": f"20{rng.randint(0, 24):02d}-0{rng.randint(1, 9)}-15",
                    "trancheEffectifsEtablissement": rng.choice(TRANCHES),
                    "etablissementSiege": j == 0,
                    "codePostalEtablissement": cp,
                    "libelleCommuneEtablissement": libelle,
                    "codeCommuneEtablissement": commune,
                    "etatAdministratifEtablissement": etat,
                    "enseigne1Etablissement": None,
                    "denominationUsuelleEtablissement": None,
                    "activitePrincipaleEtablissement": rng.choice(NAF),
                    "nomenclatureActivitePrincipaleEtablissement": "NAFRev2",
                }
            )
    con = duckdb.connect()
    for nom, lignes in (("StockEtablissement", etabs), ("StockUniteLegale", uls)):
        cols = list(lignes[0])
        con.execute(
            f"CREATE TABLE t AS SELECT * FROM (VALUES {', '.join(['(' + ', '.join(['?'] * len(cols)) + ')'] * len(lignes))}) v({', '.join(cols)})",
            [v for ligne in lignes for v in ligne.values()],
        )
        con.execute(f"COPY t TO '{dossier / (nom + '.parquet')}' (FORMAT parquet)")
        con.execute("DROP TABLE t")
    con.close()


@pytest.fixture(scope="session")
def cfg(tmp_path_factory):
    racine = tmp_path_factory.mktemp("projet")
    brut = racine / "raw"
    brut.mkdir()
    fabriquer_sirene(brut)
    donnees = yaml.safe_load(FICHIER_CONFIG.read_text(encoding="utf-8"))
    donnees["chemins"] = {
        "brut": str(brut),
        "base": str(racine / "test.duckdb"),
        "crm": str(racine / "crm" / "crm_comptes.csv"),
        "exports": str(racine / "exports"),
    }
    donnees["crm"]["nb_comptes"] = 150
    fichier = racine / "projet.yaml"
    fichier.write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")
    return charger_config(fichier)


# Fixtures chaînées : chaque étape du parcours a la sienne.
@pytest.fixture(scope="session")
def apres_staging(cfg):
    from crm_sirene import staging

    staging.executer(cfg)
    return cfg


@pytest.fixture(scope="session")
def apres_crm(apres_staging):
    from crm_sirene import crm_synthetique, transform

    crm_synthetique.generer(apres_staging)
    transform.executer(apres_staging)  # à l'étape 3 : macros + nettoyage du CRM
    return apres_staging


@pytest.fixture(scope="session")
def verite(apres_crm):
    return apres_crm.chemin("crm").with_name("crm_verite_terrain.csv")
