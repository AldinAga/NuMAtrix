"""Write COVERAGE.md: which document types and rule cards the cases exercise."""
import csv
import re
from pathlib import Path

from . import runner, store

ROOT = store.HERE.parent
TYPES = ROOT / "data" / "catalog" / "hard_coded_ids.csv"
CARDS = ROOT / "docs" / "business-rules"
VALUE = re.compile(r"_VRED(_|NOST)|^VRED_")
CARD = re.compile(r"^# (BR-[A-Z]+-\d+): (.+)$", re.M)


def document_types(path: Path = TYPES) -> list[int]:
    with path.open(encoding="utf-8", newline="") as file:
        return sorted({int(row["id"]) for row in csv.DictReader(file) if row["group"] == "TIP"})


def rule_cards(folder: Path = CARDS) -> dict[str, tuple[str, Path]]:
    found = {}
    for path in sorted(folder.glob("*/BR-*.md")):
        if match := CARD.search(path.read_text(encoding="utf-8")):
            found[match[1]] = (match[2].strip(), path)
    return found


def types_of(case: dict) -> set[int]:
    kinds = case.get("kinds", {}).values()
    return {*runner.types_used(case), *(k["TIP_DOKUMENTA"] for k in kinds if "TIP_DOKUMENTA" in k)}


def checked_values(case: dict) -> int:
    return sum(len(step[1]) for step in case["steps"] if step[0] == "check")


def values_computed(recording: dict, which: str) -> bool:
    """Whether the database itself put a value on any document line of the recording."""
    return any(VALUE.search(column) and value not in (None, 0, "0")
               for step in store.steps_of(recording, which) or [] for change in step["changes"]
               if change["table"].startswith("~DNEVNIK") for column, value in change.get("set", {}).items())


def _computed(ids: list[str], recordings: dict) -> str:
    """Only the case made for the type is asked; other cases may use odd settings."""
    own = [recordings[n] for n in ids if n.startswith("TYP-") and n in recordings]
    sets = [name for which, name in (("final", "konačni"), ("initial", "početni"))
            if any(values_computed(r, which) for r in own)]
    return {0: "ne", 1: f"samo {sets[0]}" if sets else "", 2: "da"}[len(sets)]


def render(cases: dict, recordings: dict) -> str:
    types = {number: [c["id"] for c in cases.values() if number in types_of(c)] for number in document_types()}
    cards = rule_cards()
    by_card = {number: [c["id"] for c in cases.values() if number in c["rules"]] for number in cards}
    covered = [n for n in cards if by_card[n]]
    lines = ["# Pokrivenost referentnog skupa", "",
             "Pravi je `python parity/parity.py coverage`. Ne menjati ručno.", "",
             f"- Slučajeva: {len(cases)}, sa {sum(map(checked_values, cases.values()))} vrednosti prepisanih iz "
             "kartica pravila ili izračunatih ručno.",
             f"- Slučajeva bez takve vrednosti: {sum(not checked_values(c) for c in cases.values())}. Oni samo "
             "snimaju ponašanje ili proveravaju da ACIS odbija unos.",
             f"- Tipovi dokumenata koje kod ACIS-a imenuje: {sum(map(bool, types.values()))} od {len(types)}.",
             f"- Kartice pravila: {len(covered)} od {len(cards)}.", "",
             "Pokriven tip znači da je dokument tog tipa unet i menjan na praznoj bazi. "
             "Ne znači da je tip u upotrebi u firmi, ni da su sve njegove opcije isprobane.", "",
             "Kolona \"Baza računa\" kaže da li je baza sama upisala neku vrednost na stavku. Gde piše ne, "
             "vrednost u ACIS-u dolazi iz klijenta ili je nema, pa je može pokazati samo snimljen rad u ACIS-u.", "",
             "## Tipovi dokumenata", "", "| Tip | Baza računa | Slučajevi |", "|---|---|---|"]
    lines += [f"| {number} | {_computed(ids, recordings)} | {', '.join(ids) or 'nema'} |" for number, ids in types.items()]
    lines += ["", "## Kartice pravila sa slučajem", "", "| Kartica | Pravilo | Slučajevi |", "|---|---|---|"]
    lines += [f"| {_link(n, cards[n][1])} | {_cell(cards[n][0])} | {', '.join(by_card[n])} |" for n in covered]
    lines += ["", "## Kartice bez slučaja", "", "| Kartica | Pravilo |", "|---|---|"]
    lines += [f"| {_link(n, cards[n][1])} | {_cell(cards[n][0])} |" for n in cards if not by_card[n]]
    return "\n".join(lines) + "\n"


def _link(number: str, path: Path) -> str:
    return f"[{number}](../{path.relative_to(ROOT).as_posix()})"


def _cell(text: str) -> str:
    return text.replace("|", "\\|")
