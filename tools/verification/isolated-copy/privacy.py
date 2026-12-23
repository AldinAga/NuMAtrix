"""What may leave the machine: counts, shares, durations, names of database objects and pseudonyms.

Everything else stays in the folder NE-IZNOSITI. A last scan looks for personal data and secrets
before the archive is made, and stops it when something is found.
"""
from __future__ import annotations

import csv
import hashlib
import hmac
import re
import secrets
from pathlib import Path

PATTERNS = {
    "e-adresa": re.compile(r"[\w.+-]+@[\w-]+\.\w+"),
    "JMBG ili drugi broj od 13 cifara": re.compile(r"(?<![\w.])\d{13}(?![\w.])"),
    "broj računa": re.compile(r"(?<!\d)\d{3}-\d{1,13}-\d{2}(?!\d)|(?<!\d)\d{18}(?!\d)"),
    "mrežna adresa": re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])"),
    "veb adresa": re.compile(r"\b(?:https?|ftp)://|\bwww\.", re.I),
    "putanja": re.compile(r"\b[A-Za-z]:[\\/]|\\\\\w"),
    "lozinka ili ključ": re.compile(r"\b(?:lozink\w*|password|passwd|pwd|api[ _-]?klju\w*|api[ _-]?key)\s*[:=]", re.I),
    "telefon": re.compile(r"(?<!\d)(?:\+381|00381|06\d)[\s/-]?\d[\d\s/-]{5,}\d"),
}
LONG_NUMBER = re.compile(r"(?<!\d)\d{8,}(?!\d)")


def scrub(text: str | None) -> str:
    """Text from the configuration tables. Anything suspicious is replaced as a whole."""
    if text is None:
        return ""
    text = " ".join(text.split())
    if LONG_NUMBER.search(text) or any(p.search(text) for p in PATTERNS.values()):
        return masked(text)
    return text


def masked(text: str | None) -> str:
    return "" if not text else f"<sakriveno, dužina {len(text)}>"


def scan(folder: Path) -> list[str]:
    """Return 'file, line N: kind' for every suspicious line. The value itself is not repeated."""
    found = []
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            found += [f"{path.relative_to(folder).as_posix()}, red {number}: {kind}"
                      for kind, pattern in PATTERNS.items() if pattern.search(line)]
    return found


class Pseudonyms:
    """Stable labels for IDs. The key and the list of pairs never leave the machine."""

    def __init__(self, private: Path):
        self.private = private
        self.pairs: dict[str, tuple[str, str]] = {}
        key_file = private / "kljuc.txt"
        if not key_file.exists():
            key_file.write_text(secrets.token_hex(32), encoding="ascii")
        self.key = bytes.fromhex(key_file.read_text(encoding="ascii"))

    def label(self, kind: str, value: str) -> str:
        digest = hmac.new(self.key, f"{kind}:{value}".encode(), hashlib.sha256).hexdigest()
        # A letter in front keeps a label from looking like a number.
        label = f"{kind}-x{digest[:12]}"
        self.pairs[label] = (kind, value)
        return label

    def save(self, name: str) -> None:
        write_csv(self.private / name, ["oznaka", "vrsta", "id"],
                  [[label, *pair] for label, pair in sorted(self.pairs.items())])


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows([["" if v is None else v for v in row] for row in rows])


def read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))
