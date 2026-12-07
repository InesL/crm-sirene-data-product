"""Étape 2 — Staging : extraire le département étudié des fichiers stock SIRENE."""

from __future__ import annotations

from crm_sirene.config import DOSSIER_SEEDS, Config
from crm_sirene.db import connecter, definir_variables, executer_fichier


def executer(cfg: Config) -> None:
    brut = cfg.chemin("brut")
    fichiers = {nom: brut / r["fichier_local"] for nom, r in cfg.sirene["ressources"].items()}
    manquants = [str(p) for p in fichiers.values() if not p.exists()]
    if manquants:
        raise FileNotFoundError(
            "Fichiers SIRENE absents : " + ", ".join(manquants) + "\n→ lance d'abord : make telecharger"
        )

    with connecter(cfg) as con:
        definir_variables(
            con,
            raw_etab=str(fichiers["etablissements"]),
            raw_ul=str(fichiers["unites_legales"]),
            departement=cfg.departement,
            seeds_dir=str(DOSSIER_SEEDS),
        )
        print(f"Staging du département {cfg.departement} :")
        executer_fichier(con, "00_macros.sql")
        executer_fichier(con, "01_staging.sql")

        # Contrôles d'observation : à lire, pas seulement à exécuter !
        print("\nÉtablissements retenus par état administratif :")
        con.sql("""
            SELECT etat_administratif, count(*) AS nb
            FROM stg_etablissements GROUP BY ALL ORDER BY nb DESC
        """).show()
        print("Nomenclatures d'activité rencontrées (NAFRev2 attendue avant janvier 2027) :")
        con.sql("""
            SELECT nomenclature_naf, count(*) AS nb,
                   count(*) FILTER (WHERE section_naf IS NULL) AS sans_section
            FROM stg_etablissements GROUP BY ALL ORDER BY nb DESC
        """).show()
