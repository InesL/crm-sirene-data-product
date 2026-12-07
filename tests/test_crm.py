"""Étape 3 — CRM synthétique et nettoyage (SIRET, doublons)."""

from crm_sirene.crm_synthetique import REPARTITION
from crm_sirene.db import connecter, definir_variables


def test_crm_genere_selon_la_repartition(apres_crm):
    with connecter(apres_crm) as con:
        n = con.execute("SELECT count(*) FROM stg_crm").fetchone()[0]
    assert n == 150
    assert abs(sum(REPARTITION.values()) - 1) < 1e-9


def test_siret_formates_sont_nettoyes(apres_crm, verite):
    with connecter(apres_crm) as con:
        definir_variables(con, verite_csv=str(verite))
        mal_nettoyes = con.execute("""
            WITH v AS (SELECT * FROM read_csv(getvariable('verite_csv'), delim=';', all_varchar=true))
            SELECT count(*) FROM v JOIN stg_crm c USING (id_compte)
            WHERE v.cas = 'siret_formate' AND c.siret_nettoye <> v.siret_attendu
        """).fetchone()[0]
    assert mal_nettoyes == 0


def test_siret_errones_detectes_par_luhn(apres_crm, verite):
    with connecter(apres_crm) as con:
        definir_variables(con, verite_csv=str(verite))
        non_detectes = con.execute("""
            WITH v AS (SELECT * FROM read_csv(getvariable('verite_csv'), delim=';', all_varchar=true))
            SELECT count(*) FROM v JOIN stg_crm c USING (id_compte)
            WHERE v.cas = 'siret_errone' AND c.siret_luhn_valide
        """).fetchone()[0]
    assert non_detectes == 0


def test_doublons_detectes(apres_crm, verite):
    with connecter(apres_crm) as con:
        definir_variables(con, verite_csv=str(verite))
        taux = con.execute("""
            WITH v AS (SELECT * FROM read_csv(getvariable('verite_csv'), delim=';', all_varchar=true))
            SELECT avg(CASE WHEN c.est_doublon THEN 1 ELSE 0 END)
            FROM v JOIN stg_crm c USING (id_compte) WHERE v.cas = 'doublon'
        """).fetchone()[0]
    assert taux >= 0.9
