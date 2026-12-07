"""Étape 5 — le contrat ODCS est respecté, et une violation est bien détectée."""

import duckdb

from crm_sirene import contract
from crm_sirene.config import DOSSIER_CONTRATS
from crm_sirene.db import connecter

CONTRAT = DOSSIER_CONTRATS / "mart_crm_enrichi.odcs.yaml"


def test_contrat_respecte(apres_crm):
    with connecter(apres_crm) as con:
        res = contract.valider(con, CONTRAT)
    echecs = [r for r in res if r.statut == "KO"]
    assert not echecs, echecs


def test_contrat_detecte_une_violation():
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE mart_crm_enrichi AS
        SELECT 'CPT-00001' AS id_compte, 'X' AS raison_sociale_crm
        UNION ALL SELECT 'CPT-00001', NULL
    """)
    ko = {r.regle for r in contract.valider(con, CONTRAT) if r.statut == "KO"}
    assert "mart_crm_enrichi.id_compte · unique" in ko
    assert "mart_crm_enrichi.raison_sociale_crm · required" in ko
    assert "mart_crm_enrichi.methode_rapprochement · existence" in ko


def test_seuils():
    assert contract.comparer(0.9, {"mustBeBetween": [0.85, 1]})[0]
    assert not contract.comparer(3, {"mustBe": 0})[0]
    assert contract.comparer(5, {"mustBeGreaterThan": 0})[0]
