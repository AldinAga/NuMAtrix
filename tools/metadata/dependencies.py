"""Derive static dependencies from PSQL/view bodies, ignoring comments and literals.

Dynamic SQL and everything issued by the legacy client is invisible here.
"""
from __future__ import annotations

import re
from typing import NamedTuple

from ddl_parser import Schema

BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)
LINE_COMMENT = re.compile(r"--[^\n]*")
LITERAL = re.compile(r"'(?:[^']|'')*'")

WRITE = re.compile(r'\b(?:insert\s+into|delete\s+from|(?<!or )update(?!\s+or\b))\s+"?([\w$]+)', re.I)
UPSERT = re.compile(r'update\s+or\s+insert\s+into\s+"?([\w$]+)', re.I)
READ = re.compile(r'\b(?:from|join)\s+"?([\w$]+)', re.I)
# "FROM a, b x" - implicit joins, which the original catalogue missed.
FROM_LIST = re.compile(
    r"\bfrom\s+([\w$\" ,\n]+?)(?:\bwhere\b|\bgroup\b|\border\b|\binto\b|\bjoin\b|\bleft\b|\binner\b|\)|;|$)", re.I)
EXECUTE = re.compile(r'execute\s+procedure\s+"?([\w$]+)', re.I)
GENERATOR = re.compile(r'(?:gen_id\s*\(\s*|next\s+value\s+for\s+)"?([\w$]+)', re.I)


class Edge(NamedTuple):
    source_type: str
    source: str
    target_type: str
    target: str
    mode: str  # R read, W write, X execute, G generator


def strip_comments(sql: str) -> str:
    return LINE_COMMENT.sub(" ", BLOCK_COMMENT.sub(" ", sql))


def executable_sql(sql: str) -> str:
    # Comments first: commented prose contains unbalanced apostrophes.
    return LITERAL.sub(" '' ", strip_comments(sql))


def _names(pattern: re.Pattern, sql: str) -> set[str]:
    return {name.upper() for name in pattern.findall(sql)}


def bodies(schema: Schema):
    for name, sql in schema.views.items():
        yield "VIEW", name, sql
    for name, sql in schema.procedures.items():
        yield "PROCEDURE", name, sql
    for name, trigger in schema.triggers.items():
        yield "TRIGGER", name, trigger.sql


def extract(schema: Schema) -> list[Edge]:
    edges: set[Edge] = set()
    for kind, name, body in bodies(schema):
        sql = executable_sql(body)
        writes = _names(WRITE, sql) | _names(UPSERT, sql)
        reads = _names(READ, sql)
        for clause in FROM_LIST.findall(sql):
            for item in clause.split(","):
                if words := item.replace('"', "").split():
                    reads.add(words[0].upper())
        edges |= {Edge(kind, name, "TABLE", t, "W") for t in writes & schema.tables.keys()}
        edges |= {Edge(kind, name, "TABLE", t, "R") for t in reads & schema.tables.keys()}
        edges |= {Edge(kind, name, "VIEW", t, "R") for t in reads & schema.views.keys()}
        calls = (_names(EXECUTE, sql) | reads) & schema.procedures.keys()
        edges |= {Edge(kind, name, "PROCEDURE", t, "X") for t in calls}
        used = _names(GENERATOR, sql) & schema.generators.keys()
        edges |= {Edge(kind, name, "GENERATOR", t, "G") for t in used}
    return sorted(edges)


def reachable(edges: list[Edge], source: str) -> set[str]:
    """All procedures transitively called by an object."""
    calls: dict[str, set[str]] = {}
    for edge in edges:
        if edge.mode == "X":
            calls.setdefault(edge.source, set()).add(edge.target)
    seen: set[str] = set()
    pending = [source]
    while pending:
        for target in calls.get(pending.pop(), ()):
            if target not in seen:
                seen.add(target)
                pending.append(target)
    return seen
