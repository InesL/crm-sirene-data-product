"""Étape 5 — Validation d'une table DuckDB contre un contrat ODCS v3 (YAML).

Validateur volontairement simple (≈150 lignes) pour COMPRENDRE ce que fait un outil
comme Data Contract CLI. Il contrôle :
  * schéma : chaque propriété existe, et son type DuckDB est compatible avec logicalType ;
  * required / unique / primaryKey ;
  * logicalTypeOptions : pattern, minimum, maximum ;
  * quality de type `library` (rowCount, nullValues, duplicateValues) et `sql`,
    avec les seuils mustBe, mustNotBe, mustBeGreaterThan, mustBeLessThan, mustBeBetween.
Une règle avec `severity: warning` n'entraîne pas l'échec du contrat.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import duckdb
import yaml

# logicalType ODCS -> préfixes de types DuckDB acceptés
TYPES_COMPATIBLES = {
    "string": ("VARCHAR",),
    "integer": ("TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT", "UTINYINT", "USMALLINT", "UINTEGER", "UBIGINT"),
    "number": ("DOUBLE", "FLOAT", "DECIMAL", "TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT"),
    "boolean": ("BOOLEAN",),
    "date": ("DATE",),
    "timestamp": ("TIMESTAMP",),
}


@dataclass
class Resultat:
    regle: str
    statut: str  # OK, KO, AVERTISSEMENT
    detail: str


def _q(nom: str) -> str:
    return '"' + nom.replace('"', '""') + '"'


def comparer(valeur: Any, regle: dict[str, Any]) -> tuple[bool, str]:
    """Applique le seuil ODCS de la règle à la valeur mesurée."""
    if "mustBe" in regle:
        return valeur == regle["mustBe"], f"= {regle['mustBe']}"
    if "mustNotBe" in regle:
        return valeur != regle["mustNotBe"], f"≠ {regle['mustNotBe']}"
    if "mustBeGreaterThan" in regle:
        return valeur > regle["mustBeGreaterThan"], f"> {regle['mustBeGreaterThan']}"
    if "mustBeLessThan" in regle:
        return valeur < regle["mustBeLessThan"], f"< {regle['mustBeLessThan']}"
    if "mustBeBetween" in regle:
        bas, haut = regle["mustBeBetween"]
        return bas <= valeur <= haut, f"∈ [{bas}, {haut}]"
    raise ValueError(f"Règle sans seuil reconnu : {regle}")


def valider(con: duckdb.DuckDBPyConnection, fichier_contrat: Path) -> list[Resultat]:
    contrat = yaml.safe_load(fichier_contrat.read_text(encoding="utf-8"))
    resultats: list[Resultat] = []

    def noter(regle: str, ok: bool, detail: str, severite: str | None = None) -> None:
        statut = "OK" if ok else ("AVERTISSEMENT" if severite == "warning" else "KO")
        resultats.append(Resultat(regle, statut, detail))

    def regle_qualite(prefixe: str, regle: dict[str, Any], table: str, colonne: str | None) -> None:
        nom = f"{prefixe} · {regle.get('name') or regle.get('metric') or regle.get('description', 'règle')}"
        if regle["type"] == "sql":
            try:
                valeur = con.execute(regle["query"]).fetchone()[0]
            except duckdb.Error as exc:
                noter(nom, False, f"erreur SQL : {str(exc).splitlines()[0]}")
                return
        elif regle["type"] == "library":
            metrique = regle["metric"]
            if metrique == "rowCount":
                sql = f"SELECT count(*) FROM {table}"
            elif metrique == "nullValues" and colonne:
                sql = f"SELECT count(*) FROM {table} WHERE {_q(colonne)} IS NULL"
            elif metrique == "duplicateValues" and colonne:
                sql = f"SELECT count(*) - count(DISTINCT {_q(colonne)}) FROM {table}"
            else:
                noter(nom, False, f"métrique non gérée : {metrique}")
                return
            valeur = con.execute(sql).fetchone()[0]
        else:  # text / custom : documentaires pour ce validateur
            return
        ok, attendu = comparer(valeur, regle)
        noter(nom, ok, f"mesuré {valeur!r}, attendu {attendu}", regle.get("severity"))

    for objet in contrat.get("schema", []):
        table = _q(objet.get("physicalName") or objet["name"])
        try:
            types = {r[0]: r[1] for r in con.execute(f"DESCRIBE {table}").fetchall()}
        except duckdb.CatalogException:
            noter(f"{objet['name']} · existence", False, "table introuvable")
            continue
        noter(f"{objet['name']} · existence", True, f"{len(types)} colonnes")

        attendues = {p["name"] for p in objet.get("properties", [])}
        en_trop = sorted(set(types) - attendues)
        noter(f"{objet['name']} · colonnes non documentées", not en_trop, ", ".join(en_trop) or "aucune")

        for regle in objet.get("quality", []) or []:
            regle_qualite(objet["name"], regle, table, None)

        for p in objet.get("properties", []):
            col, prefixe = p["name"], f"{objet['name']}.{p['name']}"
            if col not in types:
                noter(f"{prefixe} · existence", False, "colonne absente")
                continue
            lt = p.get("logicalType")
            if lt in TYPES_COMPATIBLES:
                ok = types[col].startswith(TYPES_COMPATIBLES[lt])
                noter(f"{prefixe} · type", ok, f"{types[col]} pour logicalType {lt}")
            if p.get("required") or p.get("primaryKey"):
                n = con.execute(f"SELECT count(*) FROM {table} WHERE {_q(col)} IS NULL").fetchone()[0]
                noter(f"{prefixe} · required", n == 0, f"{n} valeur(s) nulle(s)")
            if p.get("unique") or p.get("primaryKey"):
                n = con.execute(f"SELECT count(*) - count(DISTINCT {_q(col)}) FROM {table}").fetchone()[0]
                noter(f"{prefixe} · unique", n == 0, f"{n} doublon(s)")
            opts = p.get("logicalTypeOptions") or {}
            if "pattern" in opts:
                n = con.execute(
                    f"SELECT count(*) FROM {table} WHERE {_q(col)} IS NOT NULL "
                    f"AND NOT regexp_full_match(CAST({_q(col)} AS VARCHAR), ?)",
                    [opts["pattern"].lstrip("^").rstrip("$")],
                ).fetchone()[0]
                noter(f"{prefixe} · pattern", n == 0, f"{n} valeur(s) hors motif {opts['pattern']}")
            for borne, op in (("minimum", "<"), ("maximum", ">")):
                if borne in opts:
                    n = con.execute(f"SELECT count(*) FROM {table} WHERE {_q(col)} {op} ?", [opts[borne]]).fetchone()[0]
                    noter(f"{prefixe} · {borne}", n == 0, f"{n} valeur(s) {op} {opts[borne]}")
            for regle in p.get("quality", []) or []:
                regle_qualite(prefixe, regle, table, col)
    return resultats


def afficher(resultats: list[Resultat]) -> bool:
    largeur = max(len(r.regle) for r in resultats)
    for r in resultats:
        icone = {"OK": "✓", "KO": "✗", "AVERTISSEMENT": "!"}[r.statut]
        print(f"{icone} {r.regle:<{largeur}}  {r.detail}")
    ko = [r for r in resultats if r.statut == "KO"]
    av = [r for r in resultats if r.statut == "AVERTISSEMENT"]
    print(
        f"\n{len(resultats)} règles : {len(resultats) - len(ko) - len(av)} OK, "
        f"{len(av)} avertissement(s), {len(ko)} échec(s)"
    )
    return not ko


def ecrire_rapport(resultats: list[Resultat], chemin: Path) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps([asdict(r) for r in resultats], indent=2, ensure_ascii=False))
