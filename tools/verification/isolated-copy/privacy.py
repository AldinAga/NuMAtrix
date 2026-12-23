"""What may leave the machine: counts, shares, durations, names of known database objects and pseudonyms.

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

HIDDEN = "<sakriveno>"
# Looked for in every line that is about to leave.
PATTERNS = {
    "e-adresa": re.compile(r"[\w.+-]+@\w"),
    "JMBG ili drugi broj od 13 cifara": re.compile(r"(?<![\w.])\d{13}(?![\w.])"),
    "broj računa": re.compile(r"(?<!\d)\d{3}-\d{1,13}-\d{2}(?!\d)|(?<!\d)\d{18}(?!\d)"),
    "mrežna adresa": re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])"),
    "mrežna adresa IPv6": re.compile(r"\b(?:[0-9a-f]{1,4}:){3,}|\b[0-9a-f]{1,4}(?::[0-9a-f]{1,4})*::", re.I),
    "veb adresa": re.compile(r"\b(?:https?|ftp)://|\bwww\.", re.I),
    "putanja": re.compile(r"\w:[\\/]|\\\\\w"),
    "ključ": re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-", re.I),
    "lozinka ili ključ": re.compile(r"\b(?:lozink\w*|password|passwd|pwd|api[ _-]?klju\w*|api[ _-]?key)\s*[:=]", re.I),
    "telefon": re.compile(r"(?<!\d)(?:\+381|00381|06\d)[\s/-]?\d[\d\s/-]{5,}\d"),
}
# Looked for only in texts from the configuration tables, where a false alarm costs one hidden name.
STRICT = (
    re.compile(r"\d(?:[\s./()-]*\d){6,}"),  # seven digits, however they are grouped
    re.compile(r"\b(?=\w*\d)(?=\w*[A-Za-z])\w{10,}\b"),
    re.compile(r"\b[\w-]+\.(?:rs|com|net|org|eu|info|local|lan|firma)\b", re.I),
    re.compile(r"(?:^|\s)/\w+/|\b(?:srv|server|host|desktop|laptop)\b", re.I),
)
# "Zaključni", "isključen", "priključak" and "uključi" have nothing to do with a key.
SENSITIVE_WORD = re.compile(r"lozink|[šs]ifr|parol|\bkod\b|\bcode\b|autoriz|supervizor|pristup|secret|\bpass|\bpwd|\bpin\b|token|(?<!za)(?<!is)(?<!pri)(?<!u)klju[čc]|\bapi\b|sertifikat|licenc|jmbg|mati[čc]n|"
                            r"\bpib\b|\bmb\b|\blk\b|ra[čc]un\s*\d|\btel", re.I)
# Words after which the secret itself can follow without any digit or sign: "lozinka masterkey".
SECRET_WORD = re.compile(r"lozink|\bpass\b|pass(?:word|wd)|pwd|secret|token|(?<!za)(?<!is)(?<!pri)(?<!u)klju[čc]", re.I)
LONG_NUMBER = re.compile(r"\d{8,}")


def scrub(text: str | None, name_of_setting: bool = False) -> str:
    """Text from the configuration tables. Anything suspicious is replaced as a whole.

    The name of a setting may speak of a password; its value is closed elsewhere.
    """
    if text is None:
        return ""
    text = " ".join(text.split())
    if any(p.search(text) for p in (*PATTERNS.values(), *STRICT)):
        return HIDDEN
    if SENSITIVE_WORD.search(text) and re.search(r"[\d:=]", text):
        return HIDDEN
    if SECRET_WORD.search(text) and not name_of_setting:
        return HIDDEN
    return text


def masked(text: str | None) -> str:
    return HIDDEN if text else ""


def figure(text: str) -> str:
    """A quantity with eight digits is a mistyped barcode or phone number, not a quantity."""
    return "preko 9999999" if LONG_NUMBER.search(text.split(".")[0]) else text


def scan(folder: Path) -> list[str]:
    """Return 'file, line N: kind' for every suspicious line. The value itself is not repeated."""
    found = []
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        for number, line in enumerate(path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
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
        digest = hmac.new(self.key, f"{kind}:{value}".encode(), hashlib.sha256).hexdigest()[:12]
        # Letters only: a label with digits can look like a phone number to the last scan.
        label = f"{kind}-" + digest.translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))
        self.pairs[label] = (kind, value)
        return label

    def save(self) -> None:
        """Add the new pairs to the list, so that stages of different runs share one file."""
        path = self.private / "oznake.csv"
        known = {tuple(r.values()) for r in read_csv(path)} if path.exists() else set()
        known |= {(label, *pair) for label, pair in self.pairs.items()}
        write_csv(path, ["oznaka", "vrsta", "vrednost"], [list(row) for row in sorted(known)])


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows([["" if v is None else v for v in row] for row in rows])


def read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))
