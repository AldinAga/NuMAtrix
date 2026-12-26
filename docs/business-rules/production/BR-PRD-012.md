# BR-PRD-012: Radni nalog i radna lista

- **Proces / tip dokumenta:** tip dokumenta 31 i veza `RADNI_NALOG_ID`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Pogledi za radne naloge uzimaju dokumente **tipa 31**. Naziv „radni nalog“ dolazi iz imena pogleda; komentar kolone tipa ne sadrži broj 31 [pročitano].
2. `VW_RADNI_NALOZI_ZA_NORMATIVE` čita početne, a `VW_RADNI_NALOZI_KON_ZA_NORMAT` konačne dokumente. Nalog je vidljiv samo ako je vezan za finansijski nalog koji ima grupu; oznaka je grupa-broj [izvršeno za početne].
3. Pogledi ne isključuju zatvorene, obrađene ni stornirane naloge [`ZATVOREN` izvršeno; ostalo pročitano].
4. `RADNI_NALOG_ID` postoji u 28 tabela: zaglavlja, stavke, troškovi, likvidatura, putni nalozi i učinak radnika. **Nigde nema stranog ključa** [pročitano]. Prihvata se nepostojeći broj, a posle brisanja naloga veze ostaju [izvršeno].
5. Baza ne menja nalog kada se upiše predajnica sa njegovim brojem: ne menja količinu, status ni oznaku zatvoren [izvršeno]. Predajnica na zatvoren nalog se prihvata [izvršeno].
6. Zbir troška po nalogu (materijal, rad, ostalo) ne postoji u bazi. Nijedna procedura ne čita `RADNI_NALOG_ID` [pročitano].
7. `ZAGLAVLJE_RADNA_LISTA` i `RM_ZAGLAVLJE_RADNA_LISTA` povezuju dokument sa radnim listama. Baza im samo dodeljuje ID [pročitano].
8. Učinak radnika po nalogu je u TASK-0006-006.

## Zaokruživanje
Nema.

## Parametri
Nema u ovim pogledima.

## Primer
| Korak | Rezultat |
|---|---|
| nalog tipa 31 bez finansijskog naloga | nije u pogledu |
| vezan za nalog 5 iz grupe 3 | u pogledu, oznaka 3-5 |
| predajnica sa brojem naloga | nalog bez promene |
| nalog zatvoren, nova predajnica | prihvaćena; nalog i dalje u pogledu |
| nalog obrisan | dve predajnice imaju vezu na obrisan nalog |

## Dokazi
`VW_RADNI_NALOZI_ZA_NORMATIVE` i `VW_RADNI_NALOZI_KON_ZA_NORMAT` 130–145. Poređenje pogleda: razlikuju se samo tabele. Kolone `RADNI_NALOG_ID` u izvozu tabela.

## Test na kopiji
Prebrojati naloge tipa 31 po stanju oznaka, naloge bez finansijskog naloga i veze na nepostojeći nalog. Za jedan nalog ručno sabrati trebovanja, učinak i predajnice.
