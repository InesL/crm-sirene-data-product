"""Lecture de la configuration (config/projet.yaml) et des chemins du projet."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

RACINE = Path(__file__).resolve().parents[2]
FICHIER_CONFIG = RACINE / "config" / "projet.yaml"
DOSSIER_SQL = RACINE / "sql"
DOSSIER_SEEDS = RACINE / "seeds"
DOSSIER_CONTRATS = RACINE / "contracts"

# Départements : 01..95 (20 n'existe plus), 2A/2B, ou 971..976 (outre-mer).
MOTIF_DEPARTEMENT = re.compile(r"^(0[1-9]|1[0-9]|2[1-9]|[3-8][0-9]|9[0-5]|2A|2B|97[1-6])$")


@dataclass(frozen=True)
class Config:
    brut: dict[str, Any]

    @property
    def departement(self) -> str:
        return self.brut["departement"]

    def chemin(self, cle: str) -> Path:
        """Chemin absolu d'une entrée de la section `chemins`."""
        return RACINE / self.brut["chemins"][cle]

    @property
    def sirene(self) -> dict[str, Any]:
        return self.brut["sirene"]

    @property
    def crm(self) -> dict[str, Any]:
        return self.brut["crm"]

    @property
    def rapprochement(self) -> dict[str, Any]:
        return self.brut["rapprochement"]


def charger_config(fichier: Path = FICHIER_CONFIG, **surcharges: Any) -> Config:
    """Charge le YAML ; `surcharges` permet aux tests de remplacer des clés de 1er niveau."""
    with open(fichier, encoding="utf-8") as f:
        donnees = yaml.safe_load(f)
    donnees.update({k: v for k, v in surcharges.items() if v is not None})
    dep = str(donnees["departement"]).upper()
    if not MOTIF_DEPARTEMENT.match(dep):
        raise ValueError(f"Département invalide : {dep!r} (attendu 01-95, 2A, 2B ou 971-976)")
    donnees["departement"] = dep
    return Config(donnees)
