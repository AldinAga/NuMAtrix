import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ddl_parser import parse_text  # noqa: E402
from hard_coded_ids import find  # noqa: E402

DDL = """
SET TERM ^ ;
CREATE PROCEDURE P_A (VRSTA_DOKUMENTA_ID INTEGER) AS
DECLARE VARIABLE TMPTIP_DOKUMENTA INTEGER;
BEGIN
  TMPTIP_DOKUMENTA = 0;
  /* SELECT VREDNOST FROM PARAMETAR WHERE ID = 99 INTO :OLD; */
  SELECT VREDNOST FROM PARAMETAR WHERE PARAMETAR.ID = 134 INTO :TMP_REGION;
  SELECT VREDNOST FROM PARAMETAR WHERE ID = :X INTO :Y;
  SELECT NAZIV FROM PARAMETAR_OBJEKAT WHERE ID = 7 INTO :Z;
  SELECT X FROM vrsta_dokumenta
  WHERE id = 182 INTO :Z;
  IF (:VRSTA_DOKUMENTA_ID IN (17, 29)) THEN EXIT;
  IF (:TMPTIP_DOKUMENTA <> 5 OR 6 = :TMPTIP_DOKUMENTA) THEN EXIT;
END^
SET TERM ; ^
CREATE VIEW V_A (ID) AS SELECT Z.ID FROM ZAGLAVLJE Z, VRSTA_DOKUMENTA V WHERE VRSTA_DOKUMENTA.ID = 882
  AND Z.VRSTA_DOKUMENTA_ID = 77 AND V.TIP_DOKUMENTA NOT IN ('10', '15');
"""


class HardCodedIdTests(unittest.TestCase):
    def setUp(self):
        self.found, self.unresolved = find(parse_text(DDL))

    def test_parameters(self):
        self.assertEqual({k: dict(v) for k, v in self.found["PARAMETAR"].items()},
                         {134: {"P_A": {"TMP_REGION"}}})
        self.assertEqual(self.unresolved, ["P_A"])

    def test_documents(self):
        self.assertEqual(sorted(self.found["VRSTA"]), [17, 29, 77, 182, 882])
        self.assertEqual(sorted(self.found["TIP"]), [5, 6, 10, 15])


if __name__ == "__main__":
    unittest.main()
