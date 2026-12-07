"""Étapes 3 et 4 — Transformations SQL : nettoyage CRM, rapprochement, marts."""

from __future__ import annotations

from crm_sirene.config import DOSSIER_SQL, Config
from crm_sirene.db import connecter, definir_variables, executer_fichier

FICHIERS = ["00_macros.sql", "02_crm_nettoyage.sql", "03_rapprochement.sql", "04_marts.sql"]


def executer(cfg: Config) -> None:
    crm = cfg.chemin("crm")
    if not crm.exists():
        raise FileNotFoundError(f"{crm} absent → lance d'abord : make crm")
    with connecter(cfg) as con:
        definir_variables(
            con,
            crm_csv=str(crm),
            seuil_nom=float(cfg.rapprochement["seuil_similarite_nom"]),
            ecart_min=float(cfg.rapprochement["ecart_min_candidats"]),
        )
        print("Transformations :")
        for f in FICHIERS:
            executer_fichier(con, f)

        print("\nMéthodes de rapprochement :")
        con.sql("""
            SELECT methode_rapprochement, count(*) AS nb_comptes
            FROM mart_crm_enrichi GROUP BY ALL ORDER BY nb_comptes DESC
        """).show()
        print("Indicateurs qualité du CRM :")
        con.sql("SELECT * FROM mart_qualite_crm").show(max_width=150)


def evaluer(cfg: Config) -> None:
    """Compare le rapprochement à la vérité terrain (possible car le CRM est synthétique)."""
    verite = cfg.chemin("crm").with_name("crm_verite_terrain.csv")
    with connecter(cfg) as con:
        definir_variables(con, verite_csv=str(verite))
        sql = DOSSIER_SQL / "analyses" / "evaluation_rapprochement.sql"
        con.sql(sql.read_text(encoding="utf-8")).show()
