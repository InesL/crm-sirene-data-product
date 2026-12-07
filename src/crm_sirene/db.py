"""Accès à la base DuckDB et exécution des fichiers SQL du dossier sql/."""

from __future__ import annotations

from pathlib import Path

import duckdb

from crm_sirene.config import DOSSIER_SQL, Config


def connecter(cfg: Config) -> duckdb.DuckDBPyConnection:
    chemin = cfg.chemin("base")
    chemin.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(chemin))


def _litteral(valeur: object) -> str:
    """Transforme une valeur Python en littéral SQL (chaînes échappées)."""
    if isinstance(valeur, bool):
        return "true" if valeur else "false"
    if isinstance(valeur, int | float):
        return repr(valeur)
    return "'" + str(valeur).replace("'", "''") + "'"


def definir_variables(con: duckdb.DuckDBPyConnection, **variables: object) -> None:
    """`SET VARIABLE` : les fichiers SQL lisent ensuite getvariable('nom')."""
    for nom, valeur in variables.items():
        con.execute(f"SET VARIABLE {nom} = {_litteral(valeur)}")


def executer_fichier(con: duckdb.DuckDBPyConnection, nom_fichier: str | Path) -> None:
    chemin = Path(nom_fichier)
    if not chemin.is_absolute():
        chemin = DOSSIER_SQL / chemin
    print(f"  ▸ {chemin.relative_to(DOSSIER_SQL.parent)}")
    con.execute(chemin.read_text(encoding="utf-8"))
