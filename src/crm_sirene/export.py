"""Étape 7 — Export des marts pour Power BI (Parquet) et pour Excel (CSV).

Sous WSL, Power BI Desktop (application Windows) lit plus sûrement un fichier posé
sur le disque Windows : passe `--vers /mnt/c/Users/<toi>/Documents/powerbi_crm`.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from crm_sirene.config import Config
from crm_sirene.db import connecter

MARTS = ["mart_crm_enrichi", "mart_marche_sections", "mart_marche_communes", "mart_qualite_crm"]


def executer(cfg: Config, vers: Path | None = None) -> Path:
    dossier = cfg.chemin("exports")
    dossier.mkdir(parents=True, exist_ok=True)
    with connecter(cfg) as con:
        for mart in MARTS:
            pq, csv = dossier / f"{mart}.parquet", dossier / f"{mart}.csv"
            con.execute(f"COPY {mart} TO '{pq}' (FORMAT parquet)")
            con.execute(f"COPY {mart} TO '{csv}' (FORMAT csv, DELIMITER ';', HEADER true)")
            n = con.execute(f"SELECT count(*) FROM {mart}").fetchone()[0]
            print(f"✓ {mart:<22} {n:>8,} lignes → {pq.name}, {csv.name}")
    if vers:
        vers.mkdir(parents=True, exist_ok=True)
        for f in dossier.glob("*.parquet"):
            shutil.copy2(f, vers / f.name)
        print(f"✓ fichiers Parquet copiés vers {vers}")
    return dossier
