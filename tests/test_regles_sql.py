"""Tests unitaires des règles SQL (macros) et de la configuration."""

import random

import duckdb
import pytest

from crm_sirene.config import DOSSIER_SQL, FICHIER_CONFIG, charger_config


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect()
    c.execute((DOSSIER_SQL / "00_macros.sql").read_text(encoding="utf-8"))
    return c


def luhn_python(s: str) -> bool:
    """Implémentation de référence, indépendante du SQL."""
    total = 0
    for rang, ch in enumerate(reversed(s), start=1):
        d = int(ch) * (2 if rang % 2 == 0 else 1)
        total += d - 9 if d > 9 else d
    return total % 10 == 0


def luhn_sql(con, s):
    return con.execute("SELECT siret_luhn_valide(?)", [s]).fetchone()[0]


def test_luhn_siret_reel(con):
    # SIRET du siège de STOCKS DIFFUSION (avis de situation INSEE public, SIREN 330 119 694).
    assert luhn_sql(con, "33011969400074") is True
    assert luhn_sql(con, "33011969400075") is False


@pytest.mark.parametrize("entree", [None, "", "1234", "3301196940007A", "330119694000741"])
def test_luhn_formats_invalides(con, entree):
    assert luhn_sql(con, entree) is False


def test_luhn_exception_la_poste(con):
    # Règle La Poste : somme des chiffres multiple de 5.
    assert luhn_sql(con, "35600000000001") is True  # 3+5+6+1 = 15
    assert luhn_sql(con, "35600000000002") is False  # 16


def test_luhn_sql_identique_python(con):
    rng = random.Random(1)
    for _ in range(500):
        s = "".join(rng.choice("0123456789") for _ in range(14))
        if s.startswith("356000000"):
            continue
        assert luhn_sql(con, s) == luhn_python(s), s


@pytest.mark.parametrize(
    ("brut", "attendu"),
    [
        ("Société Générale SA", "societe generale"),
        ("ATLAS-CONSEIL S.A.S.", "atlas conseil"),
        ("  L'Oréal  ", "l oreal"),
        (None, ""),
    ],
)
def test_normaliser_nom(con, brut, attendu):
    assert con.execute("SELECT normaliser_nom(?)", [brut]).fetchone()[0] == attendu


@pytest.mark.parametrize("dep", ["92", "2A", "974", "01"])
def test_departements_valides(dep):
    assert charger_config(FICHIER_CONFIG, departement=dep).departement == dep


@pytest.mark.parametrize("dep", ["9", "20", "99", "975x", "2C"])
def test_departements_invalides(dep):
    with pytest.raises(ValueError):
        charger_config(FICHIER_CONFIG, departement=dep)
