"""Point d'entrée en ligne de commande : `uv run crm-sirene <commande>`.

Les imports sont faits DANS chaque commande : à une étape donnée du parcours
(git checkout etape-0X), les modules des étapes suivantes n'existent pas encore,
et la commande l'indique au lieu de planter.
"""

from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

from crm_sirene.config import DOSSIER_CONTRATS, charger_config

ETAPE_DU_MODULE = {
    "ingest": 1,
    "staging": 2,
    "crm_synthetique": 3,
    "transform": 4,
    "contract": 5,
    "export": 7,
}


def _module(nom: str):
    try:
        return importlib.import_module(f"crm_sirene.{nom}")
    except ModuleNotFoundError as exc:
        if exc.name == f"crm_sirene.{nom}":
            sys.exit(f"Cette commande arrive à l'étape {ETAPE_DU_MODULE[nom]} du parcours (module {nom}.py).")
        raise


def main(argv: list[str] | None = None) -> int:
    try:
        return _main(argv)
    except (FileNotFoundError, RuntimeError) as exc:  # erreurs « attendues » : message clair, sans pile
        print(f"✗ {exc}", file=sys.stderr)
        return 1


def _main(argv: list[str] | None) -> int:
    parser = argparse.ArgumentParser(prog="crm-sirene", description="Mini-projet CRM × SIRENE")
    parser.add_argument("--departement", help="surcharge le département de config/projet.yaml")
    sous = parser.add_subparsers(dest="commande", required=True)

    p = sous.add_parser("telecharger", help="étape 1 : télécharger les stocks SIRENE")
    p.add_argument("--forcer", action="store_true", help="retélécharger même si présent")
    sous.add_parser("staging", help="étape 2 : extraire le département")
    sous.add_parser("crm", help="étape 3 : générer le CRM synthétique")
    sous.add_parser("transformer", help="étape 4 : nettoyage, rapprochement, marts")
    sous.add_parser("evaluer", help="étape 4 : précision du rapprochement")
    sous.add_parser("contrat", help="étape 5 : valider le contrat ODCS")
    p = sous.add_parser("exporter", help="étape 7 : exporter pour Power BI")
    p.add_argument("--vers", type=Path, help="copier aussi les Parquet vers ce dossier (ex. /mnt/c/...)")
    p = sous.add_parser("tout", help="enchaîner staging → crm → transformer → contrat → exporter")
    p.add_argument("--vers", type=Path)

    args = parser.parse_args(argv)
    cfg = charger_config(departement=args.departement)

    def contrat() -> bool:
        m = _module("contract")
        from crm_sirene.db import connecter

        with connecter(cfg) as con:
            res = m.valider(con, DOSSIER_CONTRATS / "mart_crm_enrichi.odcs.yaml")
        ok = m.afficher(res)
        m.ecrire_rapport(res, cfg.chemin("exports") / "rapport_contrat.json")
        return ok

    match args.commande:
        case "telecharger":
            _module("ingest").executer(cfg, forcer=args.forcer)
        case "staging":
            _module("staging").executer(cfg)
        case "crm":
            _module("crm_synthetique").generer(cfg)
        case "transformer":
            _module("transform").executer(cfg)
        case "evaluer":
            _module("transform").evaluer(cfg)
        case "contrat":
            return 0 if contrat() else 1
        case "exporter":
            _module("export").executer(cfg, vers=args.vers)
        case "tout":
            _module("staging").executer(cfg)
            _module("crm_synthetique").generer(cfg)
            _module("transform").executer(cfg)
            if not contrat():
                print("✗ Contrat non respecté : export annulé (on ne publie pas un data product cassé).")
                return 1
            _module("export").executer(cfg, vers=args.vers)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
