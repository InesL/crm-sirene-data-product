"""Étape 7 — export des marts pour Power BI."""

from crm_sirene import export


def test_export(apres_crm, tmp_path):
    dossier = export.executer(apres_crm, vers=tmp_path / "windows")
    for mart in export.MARTS:
        assert (dossier / f"{mart}.parquet").exists()
        assert (tmp_path / "windows" / f"{mart}.parquet").exists()
