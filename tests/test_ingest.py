"""Étape 1 — choix de la bonne ressource data.gouv.fr par son titre."""

from crm_sirene.ingest import choisir_ressource

MOTIF = r"^Sirene : Fichier StockEtablissement - .*\(format parquet\)$"


def test_choisir_ressource_par_titre():
    ressources = [
        {"id": "1", "title": "Sirene : Fichier StockEtablissementHistorique - 01 décembre 2026 (format parquet)"},
        {"id": "2", "title": "Sirene : Fichier StockEtablissement - 01 décembre 2026"},
        {
            "id": "3",
            "title": "Sirene : Fichier StockEtablissement - 01 décembre 2026 (format parquet)",
            "last_modified": "2026-12-01",
        },
        {
            "id": "4",
            "title": "Sirene : Fichier StockEtablissement - 01 novembre 2026 (format parquet)",
            "last_modified": "2026-11-01",
        },
    ]
    assert choisir_ressource(ressources, MOTIF)["id"] == "3"


def test_aucune_ressource():
    assert choisir_ressource([{"id": "x", "title": "autre"}], MOTIF) is None
