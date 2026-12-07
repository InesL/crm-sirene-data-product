"""Étape 2 — le staging filtre le département et protège les personnes physiques."""

from crm_sirene.db import connecter


def test_staging_protege_les_personnes_et_filtre_le_departement(apres_staging):
    with connecter(apres_staging) as con:
        ei, hors_dep, sans_section, total = con.execute("""
            SELECT count(*) FILTER (WHERE categorie_juridique = '1000'),
                   count(*) FILTER (WHERE NOT starts_with(code_commune, '92')),
                   count(*) FILTER (WHERE section_naf IS NULL),
                   count(*)
            FROM stg_etablissements
        """).fetchone()
    assert ei == 0, "aucun entrepreneur individuel"
    assert hors_dep == 0, "uniquement le département 92"
    assert sans_section == 0, "toutes les sections NAF sont connues"
    assert total > 200


def test_aucune_unite_en_diffusion_partielle(apres_staging):
    brut = apres_staging.chemin("brut") / "StockUniteLegale.parquet"
    with connecter(apres_staging) as con:
        n = con.execute(
            f"""
            SELECT count(*) FROM stg_etablissements
            WHERE siren IN (SELECT siren FROM read_parquet('{brut}') WHERE statutDiffusionUniteLegale = 'P')
            """
        ).fetchone()[0]
    assert n == 0
