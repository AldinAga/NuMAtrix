"""Run cases on a bench and record everything the database changed.

Each case runs in one transaction that is rolled back. After every step a second
attachment asks the engine which tables the transaction wrote, so side effects in
tables nobody thought of are recorded too. Generated keys and clock values are replaced
by names, which makes two runs comparable.
"""
import datetime as dt
import decimal
import re

FIRST_GENERATED = 1_000_000_000  # every generator starts at its own million above this
FIRST_CASE_ID = 100_000_001      # keys the harness gives to rows named by the case
SETS = ("final", "initial")
SECRET_COLUMN = re.compile(r"PASS|LOZINK|LOGIN|TOKEN|(^|_)API(_|$)|SERVER|MAIL|URL|USER|KORISNICKO|(^|_)PIN(_|$)")
INTEGER_TYPES = (7, 8, 16)
TEXT_TYPES = (14, 37, 261)
CHANGED_TABLES = """
SELECT TRIM(t.MON$TABLE_NAME), r.MON$RECORD_INSERTS + r.MON$RECORD_UPDATES + r.MON$RECORD_DELETES
  FROM MON$TRANSACTIONS x
  JOIN MON$TABLE_STATS t ON t.MON$STAT_ID = x.MON$STAT_ID
  JOIN MON$RECORD_STATS r ON r.MON$STAT_ID = t.MON$RECORD_STAT_ID
 WHERE x.MON$TRANSACTION_ID = ?"""
COLUMNS = """
SELECT TRIM(rf.RDB$RELATION_NAME), TRIM(rf.RDB$FIELD_NAME), f.RDB$FIELD_TYPE,
       COALESCE(rf.RDB$DEFAULT_SOURCE, f.RDB$DEFAULT_SOURCE)
  FROM RDB$RELATION_FIELDS rf JOIN RDB$FIELDS f ON f.RDB$FIELD_NAME = rf.RDB$FIELD_SOURCE
 WHERE COALESCE(rf.RDB$SYSTEM_FLAG, 0) = 0 ORDER BY 1, rf.RDB$FIELD_POSITION"""
KEY_COLUMNS = """
SELECT TRIM(rc.RDB$RELATION_NAME), TRIM(rc.RDB$CONSTRAINT_TYPE), TRIM(s.RDB$FIELD_NAME)
  FROM RDB$RELATION_CONSTRAINTS rc JOIN RDB$INDEX_SEGMENTS s ON s.RDB$INDEX_NAME = rc.RDB$INDEX_NAME
 WHERE rc.RDB$CONSTRAINT_TYPE IN ('PRIMARY KEY', 'FOREIGN KEY') ORDER BY 1, 2, s.RDB$FIELD_POSITION"""


class CaseError(Exception):
    """The case cannot be recorded: a step failed, or a stated value was not reproduced."""


class Structure:
    """What the runner needs to know about the tables."""

    def __init__(self, connection):
        cursor = connection.cursor()
        cursor.execute(COLUMNS)
        self.columns, self.types, self.defaults = {}, {}, {}
        for table, column, kind, default in cursor.fetchall():
            self.columns.setdefault(table, []).append(column)
            self.types[table, column] = kind
            self.defaults[table, column] = _default(default)
        self.primary, self.foreign = {}, {}
        cursor.execute(KEY_COLUMNS)
        for table, kind, column in cursor.fetchall():
            keys = self.primary if kind == "PRIMARY KEY" else self.foreign
            keys.setdefault(table, []).append(column)
        self.unkeyed = {t for t, columns in self.columns.items() if t not in self.primary and "ID" in columns}
        self.primary.update({table: ["ID"] for table in self.unkeyed})
        connection.rollback()

    def twin(self, name: str, which: str) -> str:
        """~NAME is the final object NAME or its initial twin, RM_NAME or for two books NAME_RM."""
        if not name.startswith("~"):
            return name
        base = name[1:]
        if which == "final":
            return base
        return base + "_RM" if base + "_RM" in self.columns else "RM_" + base

    def shown(self, table: str, which: str) -> str:
        """Name a table the same way in both sets; 'other~' marks a write across sets."""
        base = table.removeprefix("RM_").removesuffix("_RM")
        initial = self.twin("~" + base, "initial")
        if base not in self.columns or initial not in self.columns:
            return table
        own = (table == initial) == (which == "initial")
        return ("~" if own else "other~") + base

    def shown_defaults(self, table: str, which: str) -> dict:
        """Values a row has although the recording does not list them; NULL is left out."""
        name = table.removeprefix("other")
        other = {"final": "initial", "initial": "final"}[which]
        name = self.twin(name, other if name != table else which)
        return {c: "<withheld>" if SECRET_COLUMN.search(c) and self.defaults[name, c] else
                shown_default(self.defaults[name, c])
                for c in self.columns[name] if self.defaults[name, c] is not None}

    def text_columns(self, table: str, which: str) -> list[str]:
        name = table.removeprefix("other")
        name = self.twin(name, which)  # both sets have the same column types
        return [c for c in self.columns[name] if self.types[name, c] in TEXT_TYPES]

    def unusable_defaults(self, table: str) -> list[str]:
        """Columns that must be NULL unless given.

        Many foreign keys default to a row that an empty database does not have, and some
        integer columns default to an empty string, which Firebird cannot convert.
        """
        bad = [c for c in self.columns[table] if self.types[table, c] in INTEGER_TYPES
               and self.defaults[table, c] == ""]
        keys = [c for c in self.foreign.get(table, []) if c not in self.primary.get(table, [])]
        return sorted(set(bad + keys))


def _default(source):
    if source is None:
        return None
    text = re.sub(r"^\s*(DEFAULT|=)\s*", "", source.strip(), flags=re.I).strip()
    if text.upper() == "NULL":
        return None
    return text[1:-1].replace("''", "'") if text.startswith("'") else text


def prepare(connection) -> dict[int, str]:
    """Give every generator its own range, so a key tells which generator made it."""
    cursor = connection.cursor()
    cursor.execute("SELECT TRIM(RDB$GENERATOR_NAME) FROM RDB$GENERATORS "
                   "WHERE COALESCE(RDB$SYSTEM_FLAG, 0) = 0 ORDER BY 1")
    names = [name for (name,) in cursor.fetchall()]
    if FIRST_GENERATED + len(names) * 1_000_000 > 2**31 - 1:
        raise CaseError("too many generators for 32-bit keys")
    ranges = {}
    for position, name in enumerate(names):
        cursor.execute(f'ALTER SEQUENCE "{name}" RESTART WITH {FIRST_GENERATED + position * 1_000_000}')
        ranges[position] = name
    connection.commit()
    return ranges


class Run:
    """One case in one set (final or initial)."""

    def __init__(self, connection, monitor, structure, generators, fixture, case, which):
        self.connection, self.monitor, self.structure = connection, monitor, structure
        self.generators, self.fixture, self.case, self.which = generators, fixture, case, which
        self.cursor = connection.cursor()
        self.ids, self.rows_of = {}, {}      # alias -> key value, alias -> (table, key)
        self.names = {}                       # generated key value -> name in the recording
        self.count, self.given = {}, 0
        self.state, self.writes = {}, {}      # table -> {row key: row}, table -> write count
        self.result = []
        self.kinds, self.type_of = {}, {}     # kind -> document type, document alias -> type
        self.started = dt.datetime.now().replace(microsecond=0)

    # -- values ---------------------------------------------------------------
    def value(self, item):
        if isinstance(item, str) and item.startswith("@"):
            if item[1:] not in self.ids:
                raise CaseError(f"unknown row {item}")
            return self.ids[item[1:]]
        if item == "$rm":
            return int(self.which == "initial")
        return item

    def execute(self, sql, values=()):
        self.cursor.execute(sql, tuple(self.value(v) for v in values))

    def shown_value(self, value, column=None):
        if value is None or isinstance(value, bool):
            return value
        if isinstance(value, int):
            return self.names.get(value, value) if value >= FIRST_CASE_ID else value
        if isinstance(value, decimal.Decimal):
            return format(value, "f")
        if isinstance(value, float):
            return repr(value)
        if isinstance(value, dt.datetime):
            return "<now>" if value >= self.started else value.isoformat(" ")
        if isinstance(value, dt.date):
            return "<today>" if value == self.started.date() else value.isoformat()
        if isinstance(value, dt.time):
            return "<now>" if value >= self.started.time() else value.isoformat()
        if isinstance(value, bytes):
            return value.hex()
        text = value.rstrip()
        return re.sub(r"\d{9,10}", lambda m: str(self.names.get(int(m[0]), m[0])), text)

    # -- observation ----------------------------------------------------------
    def observe(self) -> dict:
        """Rows of this transaction in every table it wrote since the last look."""
        self.cursor.execute("SELECT CURRENT_TRANSACTION FROM RDB$DATABASE")
        transaction = self.cursor.fetchone()[0]
        cursor = self.monitor.cursor()
        cursor.execute(CHANGED_TABLES, (transaction,))
        writes = dict(cursor.fetchall())
        self.monitor.rollback()
        changed = [t for t, n in sorted(writes.items())
                   if n != self.writes.get(t, 0) and t in self.structure.columns]
        self.writes = writes
        return {table: self.read(table) for table in changed}

    def read(self, table: str) -> dict:
        columns = self.structure.columns[table]
        listed = ", ".join(f'"{c}"' for c in columns)
        self.cursor.execute(f'SELECT RDB$DB_KEY, {listed} FROM "{table}" '
                            "WHERE RDB$RECORD_VERSION = CURRENT_TRANSACTION")
        key = self.structure.primary.get(table)
        rows = {}
        for row in self.cursor.fetchall():
            data = dict(zip(columns, row[1:]))
            identity = tuple(data[c] for c in key) if key else (row[0],)
            if identity in rows or None in identity:  # only possible without a primary key
                identity = (*identity, row[0])
            rows[identity] = data
        return dict(sorted(rows.items(), key=lambda pair: tuple(map(_order, pair[0]))))

    def name_new_rows(self, table: str, rows: dict) -> None:
        shown = self.structure.shown(table, self.which)
        for key in rows:
            if (table, key) in self.rows_of.values():
                continue
            if all(isinstance(k, (int, str)) and not _generated(k) for k in key):
                alias = f"{shown}[{','.join(str(self.shown_value(k)) for k in key)}]"
            else:
                number = self.count[table] = self.count.get(table, 0) + 1
                alias = f"{shown}#{number}"
            self.rows_of[alias] = (table, key)
            if len(key) == 1 and _generated(key[0]):
                self.names.setdefault(key[0], alias)

    def name_loose_keys(self, tables: dict) -> None:
        """Generated numbers that are no row's key, for example from a rolled back insert."""
        for table, rows in tables.items():
            for row in rows.values():
                for value in row.values():
                    if isinstance(value, int) and value >= FIRST_GENERATED and value not in self.names:
                        name = self.generators.get((value - FIRST_GENERATED) // 1_000_000)
                        if name:
                            number = self.count[name, "loose"] = self.count.get((name, "loose"), 0) + 1
                            self.names[value] = f"{name}!{number}"

    def changes(self) -> list[dict]:
        tables = self.observe()
        for table, rows in tables.items():
            self.name_new_rows(table, {k: r for k, r in rows.items() if k not in self.state.get(table, {})})
        self.name_loose_keys(tables)
        alias_of = {row: alias for alias, row in self.rows_of.items()}
        found = []
        for table, rows in tables.items():
            before = self.state.get(table, {})
            shown = self.structure.shown(table, self.which)
            for key in [*rows, *(k for k in before if k not in rows)]:
                old, new = before.get(key), rows.get(key)
                entry = {"table": shown, "row": alias_of[table, key]}
                if new is None:
                    entry["op"] = "delete"
                elif old is None:
                    entry["op"] = "insert"
                    entry["set"] = {c: self.shown_value(v) for c, v in new.items()
                                    if not self.is_default(table, c, v)}
                else:
                    entry["op"] = "update"
                    entry["set"] = {c: self.shown_value(v) for c, v in new.items() if v != old[c]}
                    if not entry["set"]:
                        continue
                found.append(entry)
            self.state[table] = rows
        for alias, (table, key) in list(self.rows_of.items()):
            if table in tables and key not in tables[table]:
                del self.rows_of[alias]  # the key may be used again
        return found

    def is_default(self, table, column, value) -> bool:
        return same(self.shown_value(value), shown_default(self.structure.defaults[table, column]),
                    self.structure.types[table, column] in TEXT_TYPES)

    # -- steps ----------------------------------------------------------------
    def insert(self, alias, table, values):
        table = self.structure.twin(table, self.which)
        if table not in self.structure.columns:
            raise CaseError(f"no table {table}")
        values = dict(values)
        key = self.structure.primary.get(table, ["ID"])
        if key == ["ID"] and "ID" not in values:
            values["ID"] = FIRST_CASE_ID + self.given
            self.given += 1
        for column in self.structure.unusable_defaults(table):
            values.setdefault(column, None)
        self.execute(f'INSERT INTO "{table}" ({", ".join(values)}) VALUES ({", ".join("?" * len(values))})',
                     values.values())
        if alias:
            identity = tuple(self.value(values[c]) for c in key)
            self.ids[alias] = identity[0]
            self.rows_of[alias] = (table, identity)
            if isinstance(identity[0], int) and identity[0] >= FIRST_CASE_ID:
                self.names[identity[0]] = alias

    def where(self, alias):
        if alias not in self.rows_of:
            raise CaseError(f"unknown row {alias}")
        table, key = self.rows_of[alias]
        columns = self.structure.primary[table]
        return table, " AND ".join(f"{c} = ?" for c in columns), key

    def update(self, alias, values):
        table, condition, key = self.where(alias)
        self.execute(f'UPDATE "{table}" SET {", ".join(c + " = ?" for c in values)} WHERE {condition}',
                     [*values.values(), *key])

    def delete(self, alias):
        table, condition, key = self.where(alias)
        self.execute(f'DELETE FROM "{table}" WHERE {condition}', key)

    def doc(self, alias, values):
        values = {**self.fixture["document_defaults"], **values}
        kind = values.pop("type", None)
        if kind is not None:
            values["VRSTA_DOKUMENTA_ID"] = kind_of(kind)
        self.type_of[alias] = self.kinds.get(values["VRSTA_DOKUMENTA_ID"])
        self.insert(alias, "~ZAGLAVLJE", values)

    def line(self, alias, document, values, table=None):
        """Enter a line as a clerk does: first the item, then one column after another."""
        table = table or line_table(self.fixture, self.type_of.get(document))[0]
        values = dict(values)
        first = {"ZAGLAVLJE_ID": "@" + document, "ARTIKAL_ID": values.pop("ARTIKAL_ID")}
        first.update(values.pop("with_item", {}))
        self.insert(alias, table, first)
        for column, value in values.items():
            self.update(alias, {column: value})

    def article(self, number, tariff, kind=1):
        """An invented article with one tax rate; ACIS may have added a default rate itself."""
        self.insert(None, "ARTIKAL", {"ID": number, "NAZIV": f"ARTICLE {number}",
                                       "ARTIKAL_VRSTA_ID": kind})
        self.execute("DELETE FROM ARTIKAL_TARIFA WHERE ARTIKAL_ID = ?", [number])
        self.insert(None, "ARTIKAL_TARIFA", {"ARTIKAL_ID": number, "TARIFA_ID": tariff,
                                             "OD_DATUMA": "2010-01-01", "DO_DATUMA": "2999-12-31"})

    def price(self, article, values, site=1):
        """Prices that ACIS falls back to when no price list applies."""
        self.insert(f"stock{article}" if site == 1 else f"stock{article}/{site}", "~TRENUTNO_STANJE",
                    {"ARTIKAL_ID": article, "OBJEKAT_ID": site, **values})

    def stock(self, article, site=1):
        """Recalculate the stock record of one article, as the client is expected to ask."""
        self.call("P_AZURIRAJ_TRENUTNO_STANJE", ["$rm", site, article, 1, 0, 0, 0, 0])

    def call(self, procedure, arguments):
        self.execute(f'EXECUTE PROCEDURE "{procedure}" ({", ".join("?" * len(arguments))})'
                     if arguments else f'EXECUTE PROCEDURE "{procedure}"', arguments)
        self.result = self.fetch() if self.cursor.description else []

    def read_step(self, source, where=None, arguments=None):
        source = self.structure.twin(source, self.which)
        sql, values = f'SELECT * FROM "{source}"', []
        if arguments:
            sql, values = f'{sql} ({", ".join("?" * len(arguments))})', list(arguments)
        if where:
            sql += " WHERE " + " AND ".join(f"{c} = ?" for c in where)
            values += where.values()
        self.execute(sql, values)
        self.result = self.fetch()

    def fetch(self) -> list[dict]:
        columns = [d[0] for d in self.cursor.description]
        return [dict(zip(columns, row)) for row in self.cursor.fetchall()]

    def perform(self, step) -> None:
        action, *rest = step
        actions = {"insert": self.insert, "update": self.update, "delete": self.delete, "doc": self.doc,
                   "line": self.line, "call": self.call, "read": self.read_step,
                   "article": self.article, "price": self.price, "stock": self.stock}
        actions[action](*rest)

    def shown_result(self) -> list:
        rows = [{c: self.shown_value(v) for c, v in row.items() if v is not None} for row in self.result]
        return sorted(rows, key=repr)

    # -- checks ---------------------------------------------------------------
    def look_up(self, path: str):
        source, _, column = path.rpartition(".")
        if source == "result":
            rows = self.result
        elif match := re.fullmatch(r"([~\w$]+)\[(.*)\]", source):
            table = self.structure.twin(match[1], self.which)
            pairs = [pair.split("=") for pair in match[2].split(",") if pair]
            condition = " AND ".join(f"{c} = ?" for c, _ in pairs) or "1 = 1"
            self.execute(f'SELECT {column} FROM "{table}" WHERE {condition}', [v for _, v in pairs])
            rows = self.fetch()
        else:
            table, condition, key = self.where(source)
            self.execute(f'SELECT {column} FROM "{table}" WHERE {condition}', key)
            rows = self.fetch()
        if len(rows) != 1:
            raise CaseError(f"{path}: {len(rows)} rows, expected one")
        if column not in rows[0]:
            raise CaseError(f"{path}: no such column")
        return rows[0][column]

    def check(self, expected: dict) -> list[str]:
        wrong = []
        for path, value in expected.items():
            if path.startswith("count "):
                actual = self.count_rows(path[6:])
            else:
                actual = self.shown_value(self.look_up(path))
            if not same(actual, value):
                wrong.append(f"{path}: card says {value}, ACIS gives {actual}")
        return wrong

    def count_rows(self, source: str) -> int:
        match = re.fullmatch(r"([~\w$]+)\[(.*)\]", source)
        table = self.structure.twin(match[1], self.which)
        pairs = [pair.split("=") for pair in match[2].split(",") if pair]
        self.execute(f'SELECT COUNT(*) FROM "{table}" WHERE ' +
                     (" AND ".join(f"{c} = ?" for c, _ in pairs) or "1 = 1"), [v for _, v in pairs])
        return self.cursor.fetchone()[0]

    # -- the case -------------------------------------------------------------
    def set_up(self) -> None:
        for step in self.fixture["steps"]:
            self.perform(step)
        self.changes()  # the shared master data is in cases/fixture.json, not in every recording
        parameters = dict(self.fixture.get("settings", {}).get("parameters", {}))
        parameters.update({n: {"VREDNOST": v} for n, v in self.case.get("parameters", {}).items()})
        for number, values in parameters.items():
            self.insert(f"parameter{number}", "PARAMETAR", {"ID": int(number), **values})
        kinds = {kind_of(t): {"TIP_DOKUMENTA": t} for t in types_used(self.case)}
        for number, values in self.case.get("kinds", {}).items():
            kinds.setdefault(int(number), {}).update(values)
        self.kinds = {number: values.get("TIP_DOKUMENTA") for number, values in kinds.items()}
        for number, values in kinds.items():
            self.insert(None, "VRSTA_DOKUMENTA",
                        {"ID": number, "NAZIV": f"KIND {number}", **self.fixture["kind_defaults"],
                         "TABELA_VRSTA_ID": line_table(self.fixture, values.get("TIP_DOKUMENTA"))[1], **values})
        for step in self.case.get("setup", []):
            if step[0] == "only":
                if step[1] != self.which:
                    continue
                step = step[2]
            self.perform(step)

    def run(self) -> list[dict]:
        import fdb

        try:
            try:
                self.set_up()
            except fdb.DatabaseError as error:
                raise CaseError(f"setup: {_flat(error)}") from error
            recorded = [{"step": 0, "changes": self.changes()}]  # the rows the case starts from
            for number, step in enumerate(self.case["steps"], 1):
                where = f"step {number} {step[0]} {step[1] if isinstance(step[1], str) else ''}".strip()
                if step[0] == "check":
                    if len(step) == 2 or step[2] == self.which:
                        try:
                            wrong = self.check(step[1])
                        except fdb.DatabaseError as error:
                            raise CaseError(f"{where}: {_flat(error)}") from error
                        if wrong:
                            raise CaseError(f"{where}: " + "; ".join(wrong))
                    continue
                if step[0] == "only":
                    if step[1] != self.which:
                        continue
                    step = step[2]
                fails = step[0] == "fails"
                entry = {"step": number}
                self.result = []
                try:
                    self.perform(step[1] if fails else step)
                except fdb.DatabaseError as error:
                    if not fails:
                        raise CaseError(f"{where}: {_flat(error)}") from error
                    entry["error"] = {"sqlcode": error.args[1], "gdscode": error.args[2]}
                    if name := re.search(r"exception \d+\s*-\s*(\w+)", _flat(error)):
                        entry["error"]["exception"] = name[1]
                else:
                    if fails:
                        raise CaseError(f"{where}: ACIS accepted a step that the case expects to fail")
                if self.result:
                    entry["result"] = self.shown_result()
                entry["changes"] = self.changes()
                recorded.append(entry)
            return recorded
        finally:
            self.connection.rollback()


def kind_of(document_type: int) -> int:
    """Kinds made for a type stay clear of the kind numbers that ACIS code names."""
    return 90_000 + document_type


def line_table(fixture: dict, document_type: int | None) -> tuple[str, int | None]:
    """The line table of a document type and the number that ACIS totals use for it."""
    for table, entry in fixture["line_tables"].items():
        if document_type in entry["types"]:
            return table, entry["TABELA_VRSTA_ID"]
    return "~DNEVNIK", None


def types_used(case: dict) -> list[int]:
    steps = [*case.get("setup", []), *case["steps"]]
    found = set()
    while steps:
        step = steps.pop()
        if step[0] == "fails":
            steps.append(step[1])
        elif step[0] == "only":
            steps.append(step[2])
        elif step[0] == "doc" and "type" in step[2]:
            found.add(step[2]["type"])
    return sorted(found)


def shown_default(default):
    if isinstance(default, str) and default.upper() in ("NOW", "CURRENT_DATE", "CURRENT_TIME",
                                                       "CURRENT_TIMESTAMP", "TODAY"):
        return "<clock>"
    return default


NUMBER = re.compile(r"-?(0|[1-9]\d*)(\.\d+)?")


def same(left, right, text: bool = False) -> bool:
    """Equal as numbers when both are plain numbers, as text otherwise; '0012' is a code.

    In a text column '3.1' and '3.10' are two codes, so nothing there is a number.
    """
    if left is None or right is None:
        return left is right
    if "<clock>" in (left, right):
        return {left, right} <= {"<clock>", "<today>", "<now>"}
    texts = str(left), str(right)
    if not text and all(NUMBER.fullmatch(text) for text in texts):
        return decimal.Decimal(texts[0]) == decimal.Decimal(texts[1])
    return texts[0] == texts[1]


def _generated(key) -> bool:
    return isinstance(key, int) and key >= FIRST_CASE_ID


def _order(value):
    return (value is not None, isinstance(value, (str, bytes)), str(value) if isinstance(value, bytes) else value)


def _flat(error) -> str:
    return " ".join(str(error).replace("\\n", " ").split())[:400]
