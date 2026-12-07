"""Étapes 3 et 4 — Transformations SQL : nettoyage CRM (étape 3), rapprochement et marts (étape 4)."""

from __future__ import annotations

from crm_sirene.config import Config
from crm_sirene.db import connecter, definir_variables, executer_fichier

# Étape 3 : macros + nettoyage du CRM. L'étape 4 ajoutera 03_rapprochement et 04_marts.
FICHIERS = ["00_macros.sql", "02_crm_nettoyage.sql"]


def executer(cfg: Config) -> None:
    crm = cfg.chemin("crm")
    if not crm.exists():
        raise FileNotFoundError(f"{crm} absent → lance d'abord : make crm")
    with connecter(cfg) as con:
        definir_variables(con, crm_csv=str(crm))
        print("Transformations :")
        for f in FICHIERS:
            executer_fichier(con, f)

        print("\nContrôles du CRM :")
        con.sql("""
            SELECT siret_renseigne, siret_luhn_valide, est_doublon, count(*) AS nb_comptes
            FROM stg_crm GROUP BY ALL ORDER BY nb_comptes DESC
        """).show()
