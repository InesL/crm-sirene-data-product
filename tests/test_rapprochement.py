"""Étape 4 — rapprochement CRM ↔ SIRENE et marts."""

from crm_sirene.crm_synthetique import segment_recommande
from crm_sirene.db import connecter, definir_variables


def test_rapprochement_par_cas(apres_crm, verite):
    with connecter(apres_crm) as con:
        definir_variables(con, verite_csv=str(verite))
        taux = dict(
            con.execute("""
            WITH v AS (SELECT * FROM read_csv(getvariable('verite_csv'), delim=';', all_varchar=true))
            SELECT cas,
                   avg(CASE WHEN m.siret_retenu IS NOT DISTINCT FROM nullif(v.siret_attendu, '')
                            THEN 1 ELSE 0 END)
            FROM v JOIN mart_crm_enrichi m USING (id_compte)
            GROUP BY cas
        """).fetchall()
        )
    # Les cas déterministes doivent être parfaits ; les cas « par le nom » tolèrent des erreurs.
    assert taux["siret_exact"] == 1
    assert taux["siret_formate"] == 1
    assert taux["etab_ferme"] == 1
    assert taux["siret_absent"] >= 0.8
    assert taux["siret_errone"] >= 0.8
    assert taux["entreprise_inconnue"] >= 0.8


def test_segment_python_et_sql_coherents(apres_crm):
    with connecter(apres_crm) as con:
        lignes = con.execute("""
            SELECT categorie_entreprise, classe_taille, segment_recommande
            FROM mart_crm_enrichi WHERE segment_recommande IS NOT NULL
        """).fetchall()
    assert lignes
    for cat, classe, seg in lignes:
        assert segment_recommande(cat, classe) == seg


def test_part_cumulee_du_marche_finit_a_100_pourcent(apres_crm):
    with connecter(apres_crm) as con:
        maxi = con.execute("SELECT max(part_cumulee_marche) FROM mart_marche_sections").fetchone()[0]
    assert maxi == 1
