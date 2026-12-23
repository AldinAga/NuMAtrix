"""Parse an IBExpert Firebird DDL export into an object inventory.

Reads text only; never connects to a database.
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

IDENT = r'("[^"]+"|[A-Za-z_$][\w$]*)'
FLAGS = re.I | re.S

TABLE_RE = re.compile(r"CREATE\s+(?:GLOBAL\s+TEMPORARY\s+)?TABLE\s+" + IDENT + r"\s*\(", FLAGS)
VIEW_RE = re.compile(r"CREATE\s+(?:OR\s+ALTER\s+)?VIEW\s+" + IDENT, FLAGS)
PROC_RE = re.compile(r"(CREATE\s+OR\s+ALTER|CREATE|ALTER)\s+PROCEDURE\s+" + IDENT, FLAGS)
TRIGGER_RE = re.compile(
    r"CREATE\s+(?:OR\s+ALTER\s+)?TRIGGER\s+" + IDENT + r"(?:\s+FOR\s+" + IDENT + r")?"
    r"\s+(ACTIVE|INACTIVE)?\s*(.*?)\s*POSITION\s+(\d+)", FLAGS)
GENERATOR_RE = re.compile(r"CREATE\s+(?:GENERATOR|SEQUENCE)\s+" + IDENT, FLAGS)
SET_GENERATOR_RE = re.compile(r"SET\s+GENERATOR\s+" + IDENT + r"\s+TO\s+(-?\d+)", FLAGS)
DOMAIN_RE = re.compile(r"CREATE\s+DOMAIN\s+" + IDENT + r"\s+AS\s+(.*)", FLAGS)
INDEX_RE = re.compile(
    r"CREATE\s+(UNIQUE\s+)?(?:ASC\w*\s+|DESC\w*\s+)?INDEX\s+" + IDENT + r"\s+ON\s+" + IDENT + r"\s*(.*)", FLAGS)
CONSTRAINT_RE = re.compile(r"ALTER\s+TABLE\s+" + IDENT + r"\s+ADD\s+(.*)", FLAGS)
FK_RE = re.compile(r"FOREIGN\s+KEY\s*\((.*?)\)\s*REFERENCES\s+" + IDENT + r"\s*\((.*?)\)(.*)", FLAGS)
COMMENT_RE = re.compile(r"COMMENT\s+ON\s+(\w+)\s+(\S+)", FLAGS)


@dataclass
class Trigger:
    line: int
    sql: str
    table: str
    active: bool
    event: str
    position: int


@dataclass
class ForeignKey:
    table: str
    columns: str
    target: str
    target_columns: str
    rule: str
    line: int


@dataclass
class Schema:
    source_bytes: int
    sha256: str
    undecodable: int
    statements: int = 0
    domains: dict[str, str] = field(default_factory=dict)
    tables: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    table_lines: dict[str, int] = field(default_factory=dict)
    views: dict[str, str] = field(default_factory=dict)
    procedures: dict[str, str] = field(default_factory=dict)
    triggers: dict[str, Trigger] = field(default_factory=dict)
    generators: dict[str, int] = field(default_factory=dict)
    indices: list[tuple[str, str, bool, str]] = field(default_factory=list)
    constraints: list[tuple[str, str, str]] = field(default_factory=list)
    foreign_keys: list[ForeignKey] = field(default_factory=list)
    comments: Counter = field(default_factory=Counter)

    @property
    def column_count(self) -> int:
        return sum(len(columns) for columns in self.tables.values())


def unquote(name: str) -> str:
    return name[1:-1] if name.startswith('"') else name.upper()


def split_statements(text: str) -> list[tuple[int, str]]:
    """Return (line, statement), honouring SET TERM, quoting and comments."""
    found: list[tuple[int, str]] = []
    terminator, start, pos, size = ";", 0, 0, len(text)

    def skip_to(end: int) -> int:
        nonlocal start
        if not text[start:pos].strip():
            start = end
        return end

    while pos < size:
        char = text[pos]
        if char in "'\"":
            end = text.find(char, pos + 1)
            pos = size if end < 0 else end + 1
        elif text.startswith("/*", pos):
            end = text.find("*/", pos + 2)
            pos = skip_to(size if end < 0 else end + 2)
        elif text.startswith("--", pos):
            end = text.find("\n", pos)
            pos = skip_to(size if end < 0 else end)
        elif text.startswith(terminator, pos):
            chunk = text[start:pos]
            statement = chunk.strip()
            if statement:
                found.append((start + len(chunk) - len(chunk.lstrip()), statement))
            pos += len(terminator)
            start = pos
            if match := re.fullmatch(r"SET\s+TERM\s+(\S+)", statement, re.I):
                terminator = match[1]
        else:
            pos += 1
    if tail := text[start:].strip():
        found.append((start, tail))

    result, line, previous = [], 1, 0
    for offset, statement in found:
        line += text.count("\n", previous, offset)
        previous = offset
        result.append((line, statement))
    return result


def split_columns(body: str) -> list[str]:
    parts, current, depth, quote = [], "", 0, None
    for char in body:
        if quote:
            quote = None if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "," and depth == 0:
            parts.append(current.strip())
            current = ""
            continue
        current += char
    if current.strip():
        parts.append(current.strip())
    return parts


def constraint_kind(sql: str) -> str:
    for kind, pattern in (("FK", r"FOREIGN\s+KEY"), ("PK", r"PRIMARY\s+KEY"),
                          ("UNIQUE", r"\bUNIQUE\b"), ("CHECK", r"\bCHECK\b")):
        if re.search(pattern, sql, re.I):
            return kind
    return "OTHER"


def parse_text(text: str, source_bytes: int = 0, sha256: str = "") -> Schema:
    schema = Schema(source_bytes, sha256, text.count("\ufffd"))
    statements = split_statements(text.replace("\r\n", "\n"))
    schema.statements = len(statements)
    for line, sql in statements:
        if m := TABLE_RE.match(sql):
            name = unquote(m[1])
            columns = []
            for item in split_columns(sql[m.end():sql.rfind(")")]):
                column = re.match(IDENT + r"\s+(.*)", item, re.S)
                columns.append((unquote(column[1]), " ".join(column[2].split())))
            schema.tables[name], schema.table_lines[name] = columns, line
        elif m := VIEW_RE.match(sql):
            schema.views[unquote(m[1])] = sql
        elif m := PROC_RE.match(sql):
            # IBExpert emits an empty CREATE stub first and the real body as ALTER.
            schema.procedures[unquote(m[2])] = sql
        elif m := TRIGGER_RE.match(sql):
            schema.triggers[unquote(m[1])] = Trigger(
                line, sql, unquote(m[2]) if m[2] else "", (m[3] or "ACTIVE").upper() == "ACTIVE",
                " ".join(m[4].upper().split()), int(m[5]))
        elif m := GENERATOR_RE.match(sql):
            schema.generators.setdefault(unquote(m[1]), 0)
        elif m := SET_GENERATOR_RE.match(sql):
            schema.generators[unquote(m[1])] = int(m[2])
        elif m := DOMAIN_RE.match(sql):
            schema.domains[unquote(m[1])] = " ".join(m[2].split())
        elif m := INDEX_RE.match(sql):
            schema.indices.append((unquote(m[2]), unquote(m[3]), bool(m[1]), " ".join(m[4].split())))
        elif m := CONSTRAINT_RE.match(sql):
            table, body = unquote(m[1]), " ".join(m[2].split())
            schema.constraints.append((table, constraint_kind(body), body))
            if fk := FK_RE.search(body):
                clean = lambda names: names.replace('"', "").replace(" ", "")
                schema.foreign_keys.append(
                    ForeignKey(table, clean(fk[1]), unquote(fk[2]), clean(fk[3]), fk[4].strip(), line))
        elif m := COMMENT_RE.match(sql):
            schema.comments[m[1].upper()] += 1
    return schema


def parse_file(path: str | Path, encoding: str = "cp1250") -> Schema:
    raw = Path(path).read_bytes()
    return parse_text(raw.decode(encoding, errors="replace"), len(raw), hashlib.sha256(raw).hexdigest())
