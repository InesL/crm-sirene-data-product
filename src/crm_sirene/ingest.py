"""Étape 1 — Ingestion : téléchargement des fichiers stock SIRENE (Parquet) dans data/raw.

Principes :
- on retrouve la ressource par son TITRE via l'API data.gouv.fr (les identifiants
  peuvent changer quand l'INSEE republie) ; l'identifiant du YAML sert de secours ;
- on télécharge dans un fichier `.part` puis on renomme : un fichier final n'est
  jamais à moitié écrit ;
- on écrit un manifeste (`_manifest.json`) : d'où vient chaque fichier, quand, quelle
  taille — c'est le début du lignage (data lineage).
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from crm_sirene.config import Config

AGENT = "crm-sirene-data-product/1.0 (projet de formation)"
TAILLE_BLOC = 1024 * 1024  # 1 Mo


def lire_json(url: str) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as rep:
        return json.load(rep)


def choisir_ressource(ressources: list[dict[str, Any]], titre_regex: str) -> dict[str, Any] | None:
    """Renvoie la ressource dont le titre correspond au motif (la plus récente si plusieurs)."""
    motif = re.compile(titre_regex)
    candidates = [r for r in ressources if motif.search(r.get("title", ""))]
    if not candidates:
        return None
    return max(candidates, key=lambda r: r.get("last_modified") or "")


def resoudre_ressources(cfg: Config) -> dict[str, dict[str, Any]]:
    """Associe chaque ressource attendue (etablissements, unites_legales) à une URL."""
    s = cfg.sirene
    try:
        meta = lire_json(s["api_datasets"] + s["dataset_slug"] + "/")
        ressources = meta.get("resources", [])
    except Exception as exc:  # réseau, proxy, API indisponible…
        print(f"⚠ API data.gouv.fr injoignable ({exc}) : identifiants de secours utilisés.")
        ressources = []

    resultat = {}
    for nom, r in s["ressources"].items():
        trouvee = choisir_ressource(ressources, r["titre_regex"])
        if trouvee:
            resultat[nom] = {
                "id": trouvee["id"],
                "titre": trouvee.get("title"),
                "url": s["url_stable"].format(id=trouvee["id"]),
                "derniere_modification": trouvee.get("last_modified"),
                "taille_annoncee": trouvee.get("filesize"),
                "source": "api",
            }
        else:
            resultat[nom] = {
                "id": r["id_secours"],
                "titre": None,
                "url": s["url_stable"].format(id=r["id_secours"]),
                "source": "secours",
            }
    return resultat


def telecharger(url: str, cible: Path) -> int:
    """Télécharge `url` vers `cible` en reprenant un éventuel `.part` interrompu."""
    partiel = cible.with_suffix(cible.suffix + ".part")
    deja = partiel.stat().st_size if partiel.exists() else 0
    entetes = {"User-Agent": AGENT}
    if deja:
        entetes["Range"] = f"bytes={deja}-"
    req = urllib.request.Request(url, headers=entetes)
    with urllib.request.urlopen(req, timeout=120) as rep:
        if deja and rep.status != 206:  # le serveur ignore la reprise : on repart de zéro
            deja = 0
        mode = "ab" if deja else "wb"
        total = rep.length + deja if rep.length else None
        recu, prochain = deja, deja + 100 * TAILLE_BLOC
        with open(partiel, mode) as f:
            while bloc := rep.read(TAILLE_BLOC):
                f.write(bloc)
                recu += len(bloc)
                if recu >= prochain:
                    pct = f" ({recu / total:.0%})" if total else ""
                    print(f"  … {recu / 1e6:,.0f} Mo{pct}", flush=True)
                    prochain += 100 * TAILLE_BLOC
    partiel.rename(cible)
    return recu


def executer(cfg: Config, forcer: bool = False) -> Path:
    dossier = cfg.chemin("brut")
    dossier.mkdir(parents=True, exist_ok=True)
    manifeste_path = dossier / "_manifest.json"
    manifeste = json.loads(manifeste_path.read_text()) if manifeste_path.exists() else {}

    for nom, info in resoudre_ressources(cfg).items():
        cible = dossier / cfg.sirene["ressources"][nom]["fichier_local"]
        if cible.exists() and not forcer:
            print(f"✓ {cible.name} déjà présent (utilise --forcer pour le retélécharger)")
            continue
        print(f"↓ {nom} : {info.get('titre') or info['id']}\n  {info['url']}")
        taille = telecharger(info["url"], cible)
        manifeste[nom] = {
            **info,
            "fichier": cible.name,
            "octets": taille,
            "telecharge_le": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        manifeste_path.write_text(json.dumps(manifeste, indent=2, ensure_ascii=False))
        print(f"✓ {cible.name} : {taille / 1e6:,.0f} Mo")
    return dossier


if __name__ == "__main__":  # pragma: no cover
    from crm_sirene.config import charger_config

    executer(charger_config(), forcer="--forcer" in sys.argv)
