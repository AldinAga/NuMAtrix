"""Compare two sets of recordings row by row, the way a stock or ledger check would.

Both sides use the format of store.py. A new system does not have to repeat the changes
ACIS made; it may give the full rows after a step under "state" instead of "changes".
Numbers are compared as numbers, and every difference must be explained in
differences.json before the result counts as accepted.
"""
import datetime
import decimal
import json
import re
from pathlib import Path

from . import runner, store

SCOPE = store.HERE / "scope.json"
DIFFERENCES = store.HERE / "differences.json"
REQUIRED = ("id", "cases", "table", "row", "values", "reason", "approved_by", "approved_on")
ALLOWED = {*REQUIRED, "column", "accountant", "set"}
MISSING = "<no row>"
UNKNOWN = "<not recorded>"
PARTIAL = "<partial>"  # marks a row whose other columns were never recorded
DELETED = "<deleted>"


BadRecording = store.BadRecording


class BadRegister(Exception):
    """differences.json holds an entry that explains nothing or that nobody approved."""


def load_scope(path: Path = SCOPE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_register(path: Path, scope: dict) -> list[dict]:
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        raise BadRegister(f"{path} must be a list of entries")
    seen = set()
    for entry in entries:
        if unknown := sorted(set(entry) - ALLOWED):
            raise BadRegister(f"{entry.get('id', '?')}: unknown field {', '.join(unknown)}")
        absent = [field for field in REQUIRED if not entry.get(field)]
        if absent:
            raise BadRegister(f"{entry.get('id', '?')}: missing {', '.join(absent)}")
        _check_entry(entry)
        if "column" not in entry:
            raise BadRegister(f"{entry['id']}: missing column (empty when the whole row is the difference)")
        if entry["id"] in seen:
            raise BadRegister(f"{entry['id']}: used twice")
        seen.add(entry["id"])
        if own_name(entry["table"]) in scope["financial"] and not entry.get("accountant"):
            raise BadRegister(f"{entry['id']}: {entry['table']} is financial, the accountant must be named")
    return entries


def _check_entry(entry: dict) -> None:
    def wrong(what):
        raise BadRegister(f"{entry['id']}: {what}")

    for field in ("id", "table", "row", "reason", "approved_by", *({"accountant", "column"} & set(entry))):
        value = entry[field]
        if not isinstance(value, str) or field != "column" and not value.strip():
            wrong(f"{field} must be a text")
    cases, pairs = entry["cases"], entry["values"]
    if not isinstance(cases, list) or not all(isinstance(c, str) and re.fullmatch(r"[A-Z]+-\d+", c) for c in cases):
        wrong("name the cases one by one in a list")
    if not isinstance(pairs, list) or not all(
            isinstance(p, list) and len(p) == 2 and not any(isinstance(v, (list, dict)) for v in p) for p in pairs):
        wrong("values must be a list of [ACIS, new system] pairs")
    if entry.get("set", "final") not in runner.SETS:
        wrong("set must be final or initial")
    try:
        if datetime.date.fromisoformat(entry["approved_on"]).isoformat() != entry["approved_on"]:
            raise ValueError
    except (TypeError, ValueError):
        wrong("approved_on must be a date, YYYY-MM-DD")


def own_name(table: str) -> str:
    """'other~X' is table X of the other set; it matters as much as '~X'."""
    return table.removeprefix("other")


def states(steps: list[dict], defaults: dict):
    """Yield (step number, rows after the step, result, error); rows are (table, row) -> columns."""
    rows, seen = {}, set()
    for step in steps:
        if step["step"] in seen:
            raise BadRecording(f"step {step['step']} is given twice")
        seen.add(step["step"])
        if "state" in step:
            keys = [(r["table"], r["row"]) for r in step["state"]]
            if len(keys) != len(set(keys)):
                raise BadRecording(f"step {step['step']} lists a row twice")
            rows = {key: dict(r["set"]) for key, r in zip(keys, step["state"])}
        for change in step.get("changes", []):
            key = change["table"], change["row"]
            if change["op"] == "delete":
                if rows.pop(key, None) is None:
                    rows[key] = {DELETED: True}
            elif change["op"] == "insert":
                if key in rows and DELETED not in rows[key]:
                    raise BadRecording(f"step {step['step']} inserts {key[1]} twice")
                rows[key] = {**defaults.get(change["table"], {}), **change["set"]}
            else:
                rows.setdefault(key, {PARTIAL: True}).update(change["set"])
        yield step["step"], {k: dict(v) for k, v in rows.items()}, step.get("result", []), step.get("error")


def compare(left: tuple, right: tuple, scope: dict | None) -> list[dict]:
    """Differences between (recordings, defaults) pairs. Without a scope every column counts."""
    found = []
    # a new system does not have to say which columns are text; ACIS does
    text = {(own_name(table), column) for _, defaults in (left, right)
            for table, columns in defaults.get("text", {}).items() for column in columns}
    for number in sorted(set(left[0]) | set(right[0])):
        for which in runner.SETS:
            sides = [store.steps_of(side[0].get(number, {}), which) for side in (left, right)]
            if sides == [None, None]:
                continue
            if None in sides:
                found.append(_entry(number, which, 0, "", "", "", *("recorded" if s else "not recorded" for s in sides)))
                continue
            found += _compare_set(number, which, sides, [defaults_of(s[1], which) for s in (left, right)], scope, text)
    return found


def defaults_of(defaults: dict, which: str) -> dict:
    return defaults["final"] if which == "final" else {**defaults["final"], **defaults["initial"]}


def _entry(case, which, step, table, row, column, left, right) -> dict:
    return {"case": case, "set": which, "step": step, "table": table, "row": row, "column": column,
            "left": left, "right": right}


def _compare_set(number, which, sides, defaults, scope, text):
    left, right = ({step: rest for step, *rest in states(s, d)} for s, d in zip(sides, defaults))
    found, reported = [], set()
    for step in sorted(set(left) | set(right)):
        if step not in left or step not in right:
            found.append(_entry(number, which, step, "", "", "", *("step" if step in s else "no step"
                                                                    for s in (left, right))))
            continue
        (rows, result, error), (rows2, result2, error2) = left[step], right[step]
        # The engine code of an error is an ACIS detail; that the step was refused is not.
        if (error is None) != (error2 is None):
            found.append(_entry(number, which, step, "", "", "refused", error is not None, error2 is not None))
        for key in sorted(set(rows) | set(rows2)):
            table, row = key
            if scope and own_name(table) not in scope["tables"]:
                continue
            for column, a, b in _columns(rows.get(key), rows2.get(key), scope, own_name(table), text):
                mark = key, column, str(a), str(b)
                if mark not in reported:  # a difference that stays is reported where it starts
                    reported.add(mark)
                    found.append(_entry(number, which, step, table, row, column, a, b))
                    if (own_name(table), column) in text:
                        found[-1]["text"] = True
        found += _compare_results(number, which, step, result, result2, scope)
    return found


def _columns(a: dict | None, b: dict | None, scope: dict | None, table: str = "", text=frozenset()):
    if a is None or b is None:
        yield "", *("row" if side is not None else MISSING for side in (a, b))
        return
    partial = PARTIAL in a or PARTIAL in b
    for column in sorted(set(a) | set(b)):
        if column == PARTIAL or scope and column in scope["technical_columns"]:
            continue
        if partial and (column not in a or column not in b):
            # what the other side knows is a change; the missing value must not pass as zero
            yield column, a.get(column, UNKNOWN), b.get(column, UNKNOWN)
            continue
        x, y = a.get(column), b.get(column)
        if not equal(x, y, scope, (table, column) in text):
            yield column, x, y


def _compare_results(number, which, step, result, result2, scope):
    if len(result) != len(result2):
        yield _entry(number, which, step, "result", "", "", f"{len(result)} rows", f"{len(result2)} rows")
        return
    for position, (a, b) in enumerate(zip(result, result2), 1):
        for column, x, y in _columns(a, b, scope):
            yield _entry(number, which, step, "result", f"row {position}", column, x, y)


def equal(x, y, scope: dict | None, text: bool = False) -> bool:
    if scope and scope["null_equals_zero"] and None in (x, y):
        other = y if x is None else x
        if other in (None, ""):
            return True
        if text:
            return False
        try:
            return decimal.Decimal(str(other)) == 0
        except decimal.InvalidOperation:
            return False
    return runner.same(x, y, text)


def skipped_tables(left: tuple, right: tuple, scope: dict) -> list[str]:
    """Tables outside the scope that nevertheless differ, so the skip is never silent."""
    whole = {**scope, "tables": _Everything()}
    return sorted({d["table"] for d in compare(left, right, whole)
                   if d["table"] and d["table"] != "result" and own_name(d["table"]) not in scope["tables"]})


class _Everything:
    def __contains__(self, _):
        return True


def explain(found: list[dict], register: list[dict]) -> tuple[list[dict], list[dict], list[str]]:
    """Split differences into (explained, open) and name the register entries nobody needed.

    An entry covers only the value pairs it lists, so a later change of the same column is
    a new difference.
    """
    explained, still_open, used = [], [], set()
    for difference in found:
        entry = next((e for e in register if difference["case"] in e["cases"]
                      and e["table"] == difference["table"] and e["column"] == difference["column"]
                      and e["row"] == difference["row"] and e.get("set", difference["set"]) == difference["set"]
                      and any(runner.same(difference["left"], a, difference.get("text", False))
                              and runner.same(difference["right"], b, difference.get("text", False))
                              for a, b in e["values"])), None)
        if entry:
            used.add(entry["id"])
            explained.append({**difference, "difference": entry["id"]})
        else:
            still_open.append(difference)
    return explained, still_open, [e["id"] for e in register if e["id"] not in used]
