/* Read-only. Run on a restored, isolated copy only, never on production.
   Lists document numbers used more than once within one object and document kind,
   in the initial (RM_) and the final set, including the LIKVIDATURA tables.
   GOTOVINA: 1 cash, 0 other, -1 when the kind has one common sequence. Cash and other
   are numbered separately when the kind says so; the same number once in each is not listed.
   RM_ZAGLAVLJE_LIKVIDATURA always numbers cash as other (suspicion D-2), so it has one sequence.
   Firm-wide numbering (NOMENKLATURA_NA_NIVOU_FIRME other than 0, NULL included) ignores the object. */
SET TRANSACTION READ ONLY ISOLATION LEVEL SNAPSHOT;

SELECT x.SKUP, x.VRSTA_DOKUMENTA_ID, x.OBJEKAT_ID, x.GOTOVINA, x.BROJ_DOKUMENTA,
       COUNT(*) AS BROJ_PONAVLJANJA, MIN(x.ID) AS PRVI_ID, MAX(x.ID) AS POSLEDNJI_ID
FROM (
  SELECT 'RM' AS SKUP, z.ID, z.VRSTA_DOKUMENTA_ID,
         IIF(v.NOMENKLATURA_NA_NIVOU_FIRME = 0, z.OBJEKAT_ID, 0) AS OBJEKAT_ID,
         IIF(v.NOMENKLATURA_ZA_KES_PLACANJE = 0, -1, IIF(z.NACIN_PLACANJA_ID = 2, 1, 0)) AS GOTOVINA,
         z.BROJ_DOKUMENTA
  FROM RM_ZAGLAVLJE z JOIN VRSTA_DOKUMENTA v ON v.ID = z.VRSTA_DOKUMENTA_ID
  UNION ALL
  SELECT 'KONACNA', z.ID, z.VRSTA_DOKUMENTA_ID,
         IIF(v.NOMENKLATURA_NA_NIVOU_FIRME = 0, z.OBJEKAT_ID, 0),
         IIF(v.NOMENKLATURA_ZA_KES_PLACANJE = 0, -1, IIF(z.NACIN_PLACANJA_ID = 2, 1, 0)),
         z.BROJ_DOKUMENTA
  FROM ZAGLAVLJE z JOIN VRSTA_DOKUMENTA v ON v.ID = z.VRSTA_DOKUMENTA_ID
  UNION ALL
  SELECT 'RM_LIKV', z.ID, z.VRSTA_DOKUMENTA_ID,
         IIF(v.NOMENKLATURA_NA_NIVOU_FIRME = 0, z.OBJEKAT_ID, 0),
         -1,
         z.BROJ_DOKUMENTA
  FROM RM_ZAGLAVLJE_LIKVIDATURA z JOIN VRSTA_DOKUMENTA v ON v.ID = z.VRSTA_DOKUMENTA_ID
  UNION ALL
  SELECT 'KONACNA_LIKV', z.ID, z.VRSTA_DOKUMENTA_ID,
         IIF(v.NOMENKLATURA_NA_NIVOU_FIRME = 0, z.OBJEKAT_ID, 0),
         IIF(v.NOMENKLATURA_ZA_KES_PLACANJE = 0, -1, IIF(z.NACIN_PLACANJA_ID = 2, 1, 0)),
         z.BROJ_DOKUMENTA
  FROM ZAGLAVLJE_LIKVIDATURA z JOIN VRSTA_DOKUMENTA v ON v.ID = z.VRSTA_DOKUMENTA_ID
) x
WHERE x.BROJ_DOKUMENTA IS NOT NULL
GROUP BY x.SKUP, x.VRSTA_DOKUMENTA_ID, x.OBJEKAT_ID, x.GOTOVINA, x.BROJ_DOKUMENTA
HAVING COUNT(*) > 1
ORDER BY 1, 2, 3, 5;

COMMIT;
