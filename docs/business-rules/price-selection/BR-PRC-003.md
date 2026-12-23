# BR-PRC-003: Uslov akcije: način plaćanja ili isporuke

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-003 |
| Proces / tip dokumenta | Izlaz, akcije cene i praga |
| Parametri | 122 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: zadržati. Odlučuje vlasnik posle merenja na kopiji. |

## Pravilo

Ako je parametar 122 = 1, tabela `AKCIJA_USLOV` čita se po koloni `PRIORITET`.

1. Uslov važi ako je `USLOV_VREDNOST_ID` > 0 i jednak načinu plaćanja iz zaglavlja (tabela uslova `NACIN_PLACANJA`) ili načinu isporuke (`NACIN_ISPORUKE`).
2. Prvi važeći uslov koji ima bar jednu aktivnu akciju zaustavlja traženje uslova.
3. Opšta akcija (`AKCIJA_USLOV_ID` = 1) gleda se samo ako nijedan poseban uslov nema aktivnu akciju.

Ako je 122 = 0, gledaju se samo opšte akcije.
Provera u koraku 2 broji i akcije sa pragom količine ili iznosa. Takva akcija ne daje cenu, ali blokira opštu.

## Zaokruživanje

Nema.

## Dokazi

- `P_NADJI_CENU_IZLAZ_PP`, linije 208–223: petlja i poređenje; 232–249: brojanje i zaustavljanje.
- Ista struktura je u ostalim listovima `CENU_IZLAZ_*` i `C_IZL_*`.

## Primer

Način plaćanja u zaglavlju je 3.

| Akcije | Rabat |
|---|---|
| Uslov „plaćanje 3“ 12 %, opšta 5 % | 12,00 |
| Uslov „plaćanje 2“ 12 %, opšta 5 % | 5,00 |
| Uslov „plaćanje 3“ 12 % samo za količinu 5–10, opšta 5 % | 0,00 |

## Test koji potvrđuje pravilo na kopiji

Popisati `AKCIJA_USLOV` na kopiji. Ponoviti sva tri reda na jednom artiklu, promenom načina plaćanja u zaglavlju.

## Napomene i sumnje

Ulazne akcije, marža, rok i način plaćanja imaju drugačije pravilo: vidi protivrečnost P-05.
