import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ddl_parser import parse_text  # noqa: E402
from rm_twins import (compare_branches, compare_halves, compare_routines,  # noqa: E402
                      compare_tables, find_crossed, flag_values, fold_aliases, is_flag_only, normal,
                      tokens, twin_name, unify_locals)

LINE_TRIGGER = """
CREATE TRIGGER {prefix}LINE_BIU0 FOR {prefix}LINE
ACTIVE BEFORE INSERT OR UPDATE POSITION {position}
AS BEGIN
  /* {comment} */
  new.id = gen_id(GEN_{prefix}LINE_ID, 1);
  execute procedure P_KIND(new.head_id, {flag}) returning_values {colon}kind;
  if (kind in ({kinds})) then new.price = 0;
END^
"""

DDL = """
CREATE TABLE HEAD (ID INTEGER NOT NULL, NOTE VARCHAR(5));
CREATE TABLE RM_HEAD (ID INTEGER NOT NULL, NOTE VARCHAR(9));
CREATE TABLE LINE (ID INTEGER NOT NULL, HEAD_ID INTEGER, PRICE INTEGER);
CREATE TABLE RM_LINE (ID INTEGER NOT NULL, HEAD_ID INTEGER, PRICE INTEGER);
CREATE TABLE RM_ALONE (ID INTEGER);
ALTER TABLE LINE ADD CONSTRAINT FK_1 FOREIGN KEY (HEAD_ID) REFERENCES HEAD (ID);
ALTER TABLE RM_LINE ADD CONSTRAINT FK_2 FOREIGN KEY (HEAD_ID) REFERENCES RM_HEAD (ID);
CREATE VIEW VW_LINE (ID) AS SELECT ID FROM LINE;
CREATE VIEW VW_RM_LINE (ID) AS SELECT ID FROM RM_LINE;
SET TERM ^ ;
""" + LINE_TRIGGER.format(prefix="", position=0, comment="a", flag=0, colon=":", kinds="55, 57") \
    + LINE_TRIGGER.format(prefix="RM_", position=0, comment="b", flag=1, colon="", kinds="55, 56, 57, 58") + """
CREATE PROCEDURE P_SUM (HEAD_ID INTEGER, RM_DOKUMENT INTEGER) RETURNS (S INTEGER) AS BEGIN
  IF (RM_DOKUMENT = 1) THEN
    SELECT SUM(PRICE) FROM RM_LINE WHERE HEAD_ID = :HEAD_ID AND PRICE > 0 INTO :S;
  ELSE
    SELECT SUM(PRICE) FROM LINE WHERE HEAD_ID = :HEAD_ID INTO :S;
END^
SET TERM ; ^
"""


class RmTwinTests(unittest.TestCase):
    def setUp(self):
        self.schema = parse_text(DDL)

    def test_marker(self):
        self.assertEqual([twin_name(n) for n in ("RM_A_BI", "A_RM_BI", "VW_RM_A", "FARM_A")],
                         ["A_BI", "A_BI", "VW_A", "FARM_A"])

    def test_tables(self):
        head, line = compare_tables(self.schema)
        self.assertEqual((head.only_final, head.only_initial),
                         (["column NOTE VARCHAR(5)"], ["column NOTE VARCHAR(9)"]))
        self.assertTrue(line.equal, "a foreign key to the own twin is not a difference")

    def test_document_types_are_found_and_noise_is_not(self):
        routines, single = compare_routines(self.schema)
        trigger = next(r for r in routines if r.kind == "TRIGGER")
        self.assertEqual(trigger.only_final, ["IF ( KIND IN ( 55 , 57 ) )"])
        self.assertEqual(trigger.only_initial, ["IF ( KIND IN ( 55 , 56 , 57 , 58 ) )"])
        self.assertTrue(next(r for r in routines if r.kind == "VIEW").equal)
        self.assertEqual(single, [])

    def test_flag(self):
        self.assertTrue(is_flag_only("EXECUTE PROCEDURE P ( 0 )", "EXECUTE PROCEDURE P ( 1 )"))
        self.assertFalse(is_flag_only("EXECUTE PROCEDURE P ( 1 )", "EXECUTE PROCEDURE P ( 0 )"))

    def test_branches_in_one_procedure(self):
        branch, = compare_branches(self.schema)
        self.assertEqual((branch.final, len(branch.only_final), len(branch.only_initial)), ("P_SUM", 1, 1))
        self.assertIn("PRICE > 0", branch.only_initial[0])

    def test_known_renamed_column(self):
        self.assertEqual(normal(tokens("RM_A.NOSIOC_AKCIJE_ID = :X")), normal(tokens("A.NOSIOC_AKCIJE = X")))

    def test_table_pair_with_another_name(self):
        item, = compare_tables(parse_text("CREATE TABLE KNJIGA_TRGOVACKA (ID INTEGER);"
                                          "CREATE TABLE KNJIGA_TRGOVACKA_RM (ID SMALLINT);"))
        self.assertEqual((item.kind, item.initial, item.only_initial),
                         ("RENAMED", "KNJIGA_TRGOVACKA_RM", ["column ID SMALLINT"]))
        self.assertEqual(normal(tokens("KNJIGA_TRGOVACKA_RM.ID")), "KNJIGA_TRGOVACKA . ID")

    def test_aliases_are_noise_unless_the_table_is_used_twice(self):
        plain = "SELECT HEAD . ID FROM HEAD LEFT JOIN LINE ON LINE . ID = HEAD . ID".split()
        alias = "SELECT H . ID FROM HEAD H LEFT JOIN LINE L ON L . ID = H . ID".split()
        self.assertEqual(fold_aliases(alias), plain)
        twice = "SELECT A . ID FROM CITY A JOIN CITY B ON A . ID = B . ID".split()
        self.assertEqual(fold_aliases(twice), twice)

    def test_renamed_locals_are_noise_unless_types_differ(self):
        final = ["CREATE T AS DECLARE VARIABLE KIND_ID INTEGER", "IF ( KIND_ID = 1 )"]
        initial = ["CREATE T AS DECLARE VARIABLE KIND INTEGER", "IF ( KIND = 1 )"]
        self.assertEqual(unify_locals(final, initial), final)
        other = [initial[0].replace("INTEGER", "SMALLINT"), initial[1]]
        self.assertEqual(unify_locals(final, other), other)

    def test_flag_values(self):
        both = frozenset({0, 1})
        for condition, expected in (("RM_DOKUMENT = 0", {0}), (":RM_DOKUMENT IN (1, 3, 5)", {1}),
                                    ("RM_DOKUMENT <> 1", {0}), ("RM_DOKUMENT = 1 OR RM_DOKUMENT = 100", {1}),
                                    ("X = 1", both), ("RM_DOKUMENT = 1 AND X = 2", both)):
            self.assertEqual(flag_values(tokens(condition), "RM_DOKUMENT", both), expected, condition)

    def test_halves_show_an_assignment_without_a_table(self):
        schema = parse_text("""SET TERM ^ ;
CREATE PROCEDURE P_SIGN (RM_DOKUMENT INTEGER, V INTEGER) RETURNS (S INTEGER) AS BEGIN
  IF (RM_DOKUMENT = 0) THEN BEGIN IF (V > 0) THEN S = V; ELSE S = 0; END
  IF (RM_DOKUMENT = 1) THEN BEGIN IF (V > 0) THEN S = - V; ELSE S = 0; END
END^
SET TERM ; ^""")
        half, = compare_halves(schema)
        self.assertEqual((half.only_final, half.only_initial), (["S = V"], ["S = - V"]))

    def test_crossed_table_and_flag(self):
        self.assertTrue(all(item.equal for item in find_crossed(self.schema)))
        wrong = DDL.replace("P_KIND(new.head_id, 0)", "P_KIND(new.head_id, 1)").replace(
            "AS BEGIN\n  /* a */", "AS BEGIN\n  select note from RM_HEAD into :n;")
        wrong = wrong.replace("CREATE PROCEDURE P_SUM", """
CREATE PROCEDURE P_KIND (HEAD_ID INTEGER, RM_DOKUMENT INTEGER) RETURNS (K INTEGER) AS BEGIN K = 1; END^
CREATE PROCEDURE P_SUM""")
        found, = [item for item in find_crossed(parse_text(wrong)) if not item.equal]
        self.assertEqual((found.final, len(found.only_final), found.only_initial), ("LINE_BIU0", 2, []))

    def test_default_of_the_domain_counts_as_default_of_the_column(self):
        schema = parse_text("""CREATE DOMAIN DN_SUM AS NUMERIC(18,4) DEFAULT 0;
CREATE DOMAIN "DN_TEXT(9)" AS VARCHAR(9);
CREATE TABLE A (ID INTEGER, S DN_SUM NOT NULL, T "DN_TEXT(9)", U DN_SUM DEFAULT 1);
CREATE TABLE RM_A (ID INTEGER, S DN_SUM DEFAULT 0 NOT NULL, T "DN_TEXT(9)" DEFAULT '', U DN_SUM);""")
        difference, = compare_tables(schema)
        self.assertEqual([line.split()[1] for line in difference.only_initial], ["T", "U"])


if __name__ == "__main__":
    unittest.main()
