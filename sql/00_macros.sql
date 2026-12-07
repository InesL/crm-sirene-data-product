-- =====================================================================
-- 00_macros.sql — fonctions réutilisables (macros DuckDB)
-- Compétence : SQL avancé (S1) — factoriser une règle métier en un seul endroit.
-- =====================================================================

-- Normalise une raison sociale pour la comparer à une autre :
-- minuscules, sans accents, sans points (S.A.S. -> sas), sans ponctuation, sans forme juridique.
-- RE2 (moteur regex de DuckDB) gère \b (frontière de mot).
CREATE OR REPLACE MACRO normaliser_nom(s) AS
    trim(regexp_replace(
        regexp_replace(
            regexp_replace(replace(lower(strip_accents(coalesce(s, ''))), '.', ''), '[^a-z0-9]+', ' ', 'g'),
            '\b(sas|sasu|sarl|eurl|sa|sci|snc|selarl|scp|scop|sca|gie)\b', ' ', 'g'),
        '\s+', ' ', 'g'));

-- Clé de contrôle d'un SIRET (algorithme de Luhn).
-- En partant de la droite, un chiffre sur deux est doublé (on retire 9 si > 9) ;
-- la somme doit être un multiple de 10. Pour 14 chiffres, les rangs impairs en partant
-- de la GAUCHE (1, 3, …, 13) sont ceux qui sont doublés.
-- Exception documentée par l'INSEE : La Poste (SIREN 356000000), dont les SIRET
-- vérifient « somme des 14 chiffres multiple de 5 ».
CREATE OR REPLACE MACRO siret_luhn_valide(s) AS
    CASE
        WHEN s IS NULL OR NOT regexp_full_match(s, '[0-9]{14}') THEN false
        WHEN s[1:9] = '356000000' THEN
            list_sum(list_transform(range(1, 15), lambda i: CAST(s[i] AS INTEGER))) % 5 = 0
        ELSE
            list_sum(list_transform(range(1, 15), lambda i:
                CASE
                    WHEN i % 2 = 1 THEN CAST(s[i] AS INTEGER) * 2
                         - CASE WHEN CAST(s[i] AS INTEGER) * 2 > 9 THEN 9 ELSE 0 END
                    ELSE CAST(s[i] AS INTEGER)
                END)) % 10 = 0
    END;
