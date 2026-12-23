import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ddl_parser import parse_text  # noqa: E402
from dependencies import Edge, extract, reachable  # noqa: E402
from modules import module_of  # noqa: E402

DDL = """
CREATE DOMAIN DN_ID AS INTEGER;
CREATE GENERATOR GEN_A_ID START WITH 0 INCREMENT BY 1;
SET GENERATOR GEN_A_ID TO 42;
SET TERM ^ ;
CREATE PROCEDURE P1 AS BEGIN EXIT; END^
CREATE PROCEDURE P2 AS BEGIN EXIT; END^
SET TERM ; ^
CREATE TABLE A (ID DN_ID NOT NULL, PRICE NUMERIC(17,4) DEFAULT 0, "Odd;Name" VARCHAR(5) DEFAULT ',');
CREATE TABLE B (ID DN_ID NOT NULL, A_ID DN_ID);
CREATE TABLE C (ID DN_ID);
CREATE VIEW V1 (ID) AS SELECT A.ID FROM A, B X WHERE X.A_ID = A.ID;
ALTER TABLE A ADD CONSTRAINT PK_A PRIMARY KEY (ID);
ALTER TABLE B ADD CONSTRAINT FK_B FOREIGN KEY (A_ID) REFERENCES A (ID) ON DELETE CASCADE;
CREATE UNIQUE INDEX IX_B ON B (A_ID);
SET TERM ^ ;
CREATE TRIGGER B_BI FOR B
ACTIVE BEFORE INSERT POSITION 0
AS BEGIN
  /* it's disabled: execute procedure P2; delete from C; */
  new.id = gen_id(GEN_A_ID, 1);
  execute procedure P1;
END^
ALTER PROCEDURE P1 AS BEGIN
  UPDATE A SET PRICE = 1 WHERE ID = 1; -- insert into C
  EXECUTE PROCEDURE P2;
END^
SET TERM ; ^
COMMENT ON COLUMN A.ID IS 'text; with terminator';
"""


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.schema = parse_text(DDL)
        self.edges = extract(self.schema)

    def test_inventory(self):
        s = self.schema
        self.assertEqual((len(s.tables), s.column_count, len(s.views), len(s.triggers)), (3, 6, 1, 1))
        self.assertEqual(s.generators, {"GEN_A_ID": 42})
        self.assertEqual(s.tables["A"][2], ("Odd;Name", "VARCHAR(5) DEFAULT ','"))
        self.assertEqual(s.indices, [("IX_B", "B", True, "(A_ID)")])
        self.assertEqual(s.comments["COLUMN"], 1)

    def test_foreign_key(self):
        fk = self.schema.foreign_keys[0]
        self.assertEqual((fk.table, fk.target, fk.rule), ("B", "A", "ON DELETE CASCADE"))

    def test_alter_body_replaces_stub(self):
        self.assertIn("UPDATE A", self.schema.procedures["P1"])

    def test_commented_code_is_not_a_dependency(self):
        self.assertFalse([e for e in self.edges if e.target == "C"])
        self.assertNotIn(Edge("TRIGGER", "B_BI", "PROCEDURE", "P2", "X"), self.edges)

    def test_implicit_join_is_a_dependency(self):
        self.assertIn(Edge("VIEW", "V1", "TABLE", "B", "R"), self.edges)

    def test_reachable_procedures(self):
        self.assertEqual(reachable(self.edges, "B_BI"), {"P1", "P2"})

    def test_module_rules(self):
        self.assertEqual(module_of("RM_ZAGLAVLJE_VEZA_SEF"), "SEF_EINVOICE")
        self.assertEqual(module_of("RM_DNEVNIK"), "DOCUMENTS")
        self.assertEqual(module_of("SOMETHING_NEW"), "UNCLASSIFIED")


if __name__ == "__main__":
    unittest.main()
