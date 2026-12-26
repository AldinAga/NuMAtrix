"""Build and open a disposable, empty Firebird database with the ACIS structure.

A bench is a local file that holds structure and invented rows only. It is built from
the exported DDL, or from a metadata-only backup of a copy that the isolated-copy kit
restored. This module never writes to that copy and never opens a remote database.
"""
import hashlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "verification"))
from engine_check import DESCRIPTION, isql, shorten_long_names  # noqa: E402

USER = "SYSDBA"  # embedded access checks no password; nothing listens on the network
CHARSET = "WIN1250"
COPY_MARKER = "NXR_ISOLATED_COPY"  # table created by tools/verification/isolated-copy
BENCH_MARKER = "NXR_PARITY_BENCH"
# The one export this harness was written for. Another script runs only by its own hash.
EXPORT_SHA256 = "602ac48fb22355580e39db22a546d7d494c342e18fccebe32ebea4f559f1ce55"
TOKEN = re.compile(r"--[^\n]*|/\*.*?\*/|'(?:[^']|'')*'|\"[^\"]*\"|[\w$]+|\S", re.S)
# The only statements a script may hold: they create objects inside the one new database.
ALLOWED = re.compile(r"SET (TERM|SQL DIALECT|NAMES|GENERATOR)|CREATE (DATABASE|TABLE|TRIGGER|GENERATOR|SEQUENCE|"
                     r"VIEW|PROCEDURE|DOMAIN|EXCEPTION|(UNIQUE )?((ASC|DESC)(ENDING)? )?INDEX)|"
                     r"ALTER (TABLE|PROCEDURE)|COMMIT")
CREATE_DATABASE = re.compile(r"CREATE DATABASE '[^']*'(\s+USER '[^']*' PASSWORD '[^']*')?")


class Refused(Exception):
    """The database is not one this harness may touch."""


def local_path(value: str | Path) -> Path:
    """Reject every form of Firebird connection string that can reach a server."""
    text = str(value)
    without_drive = re.sub(r"^[A-Za-z]:(?=[\\/])", "", text)
    if ":" in without_drive or text.startswith(("//", "\\\\")):
        raise Refused(f"not a plain local path: {text}")
    return Path(text).resolve()


def connect(path: str | Path):
    import fdb  # only needed when a database is opened

    return fdb.connect(database=str(local_path(path)), user=USER, charset=CHARSET)


def has_table(connection, name: str) -> bool:
    cursor = connection.cursor()
    cursor.execute("SELECT COUNT(*) FROM RDB$RELATIONS WHERE RDB$RELATION_NAME = ?", (name,))
    return cursor.fetchone()[0] == 1


def mentions(path: Path, marker: str) -> bool:
    """Look for a table name in the file itself: attaching would already write to a stranger."""
    wanted, tail = marker.encode(), b""
    with path.open("rb") as file:
        while block := file.read(1 << 20):
            if wanted in tail + block:
                return True
            tail = block[-len(wanted):]
    return False


def open_bench(path: str | Path):
    if not local_path(path).is_file():
        raise Refused(f"no such bench: {path}")
    if not mentions(local_path(path), BENCH_MARKER):
        raise Refused(f"{path} was not built by this harness")
    connection = connect(path)
    if not has_table(connection, BENCH_MARKER):
        connection.close()
        raise Refused(f"{path} was not built by this harness")
    connection.rollback()
    return connection


def _mark(path: Path, source: str) -> None:
    connection = connect(path)
    cursor = connection.cursor()
    cursor.execute(f"CREATE TABLE {BENCH_MARKER} (SOURCE VARCHAR(200))")
    connection.commit()
    cursor.execute(f"INSERT INTO {BENCH_MARKER} VALUES (?)", (source,))
    connection.commit()
    connection.close()


def _new_file(path: str | Path) -> Path:
    target = local_path(path)
    if target.exists():
        raise Refused(f"{target} exists; choose a new file")
    return target


def build_from_ddl(ddl: Path, target: str | Path, isql_path: str = "isql-fb",
                   sha256: str = EXPORT_SHA256) -> dict:
    """Create the bench from the exported DDL. Any failed statement is an error."""
    bench = _new_file(target)
    raw = Path(ddl).read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    if actual != sha256:
        raise Refused(f"{ddl} is not the known export (sha256 {actual}); isql runs whatever a script says, "
                      "so read it first and then name its hash with --sha256")
    # latin-1 keeps every source byte unchanged; the database itself is WIN1250.
    sql, renamed = shorten_long_names(DESCRIPTION.sub("", raw.decode("latin-1")))
    sql, created = CREATE_DATABASE.subn(lambda _: f"CREATE DATABASE '{bench}'", sql, count=1)
    if not created:
        raise Refused("the DDL has no CREATE DATABASE statement to redirect")
    check_script(sql)
    with tempfile.TemporaryDirectory(prefix="parity-") as folder:
        script = Path(folder, "ddl.sql")
        script.write_text(sql, encoding="latin-1")
        output = isql(isql_path, "-b", "-i", str(script))
    failed = output.count("Statement failed")
    if failed:
        bench.unlink(missing_ok=True)
        raise RuntimeError(f"{failed} statements failed:\n{output[:2000]}")
    source = f"ddl sha256 {actual}"
    _mark(bench, source)
    return {"source": source, "renamed_identifiers": len(renamed)}


def check_script(sql: str) -> None:
    """Refuse a script that could reach anything besides the one new database.

    This is the second barrier; the first is the hash of the script in build_from_ddl.
    isql obeys abbreviated commands (INP, OUTP) and reads quotes its own way, so the check
    names what is allowed instead of what is forbidden, and refuses unusual quoting.
    """
    created = 0
    for words in statements(sql):
        start = " ".join(words[:4])
        if not (allowed := ALLOWED.match(start)) or not (start + " ").startswith(allowed[0] + " "):
            raise Refused(f"the DDL holds a statement this harness does not run: {start}")
        created += words[:2] == ["CREATE", "DATABASE"]
        # a trigger without a table fires for the whole database, already when it is opened
        loose = words[:2] == ["CREATE", "TRIGGER"] and words[3:4] != ["FOR"]
        if loose or {"EXTERNAL", "AUTONOMOUS"} & set(words) or words[1:2] == ["DATABASE"] and "FILE" in words:
            raise Refused(f"the DDL reaches outside the new database: {start}")
    if created != 1:
        raise Refused(f"the DDL creates {created} databases, expected one")


def statements(sql: str):
    """Yield the upper-case words of each statement, without comments and literals."""
    if stray := re.search(r"[^\S \t\r\n]|[\x00-\x08\x0e-\x1f\x7f-\xa0]", re.sub(r"'(?:[^']|'')*'", "", sql)):
        raise Refused(f"the DDL has an unusual blank or control character: {stray[0]!r}")
    # isql knows SET TERM only in its plain form and otherwise goes on with the old terminator
    if len(re.findall(r"\bSET\s*TERM", sql, re.I)) != len(re.findall(r"^SET TERM (?:\^ ;|; \^)[ \t\r]*$", sql, re.M)):
        raise Refused("the DDL changes the statement terminator in an unusual way")
    terminator, words, previous = ";", [], None
    for match in TOKEN.finditer(sql):
        token = match.group()
        if token.startswith(("--", "/*")):
            continue
        if token in ("'", '"') or token.startswith('"') and not re.fullmatch(r'"[\w $(),]*"', token):
            raise Refused(f"the DDL has quoting that isql may read differently: {token[:40]!r}")
        if token.startswith("'") and previous == ("Q", match.start()):
            raise Refused("the DDL uses an alternative string literal")
        if token == terminator:
            if words[:2] == ["SET", "TERM"]:
                if words[2:] not in (["^"], [";"]):
                    raise Refused(f"unexpected statement terminator: {' '.join(words[2:])}")
                terminator = words[2]
            if words:
                yield words
            words = []
        else:
            words.append("''" if token.startswith("'") else token.upper())
        previous = token.upper(), match.end()
    if words:
        raise Refused(f"the DDL ends inside a statement: {' '.join(words[:4])}")


def build_from_copy(copy: str | Path, target: str | Path, gbak: str = "gbak") -> dict:
    """Create the bench from the structure of a restored copy, without its rows.

    The copy must carry the marker of the isolated-copy kit and be read-only. gbak -m
    backs up metadata only, so no business row can reach the bench.
    """
    source, bench = local_path(copy), _new_file(target)
    check_copy(source)
    with tempfile.TemporaryDirectory(prefix="parity-") as folder:
        backup = Path(folder, "structure.fbk")
        for arguments in (["-b", "-m", "-g", str(source), str(backup)],
                          ["-c", "-mode", "read_write", str(backup), str(bench)]):
            done = subprocess.run([gbak, "-user", USER, *arguments], capture_output=True,
                                  encoding="latin-1")
            if done.returncode:
                raise RuntimeError(f"gbak failed: {done.stdout}{done.stderr}"[:2000])
    connection = connect(bench)
    try:
        filled = tables_with_rows(connection)
    finally:
        connection.close()
    if filled:
        bench.unlink()
        raise Refused(f"the metadata backup carried rows in {len(filled)} tables")
    _mark(bench, "structure of an isolated copy")
    return {"source": "structure of an isolated copy"}


def read_only(source: Path) -> bool:
    """The read-only flag of a Firebird 3 file, from its header page: Firebird has no other way
    to ask without attaching, and attaching to a writable file changes it."""
    with source.open("rb") as file:
        header = file.read(44)
    if len(header) < 44 or header[0] != 1 or struct.unpack_from("<H", header, 18)[0] != 0x800C:
        raise Refused(f"{source} is not a Firebird 3 database")
    return bool(struct.unpack_from("<H", header, 42)[0] & 0x20)


def check_copy(source: Path) -> None:
    """Both checks read the file only; a database that is refused was never attached."""
    if not source.is_file():
        raise Refused(f"no such file: {source}")
    if not read_only(source):
        raise Refused("the copy is not read-only")
    if not mentions(source, COPY_MARKER):
        raise Refused("the copy does not carry the isolated-copy marker")
    connection = connect(source)  # read-only, so attaching changes nothing
    try:
        if not has_table(connection, COPY_MARKER):
            raise Refused("the copy does not carry the isolated-copy marker")
    finally:
        connection.close()


def user_tables(connection) -> list[str]:
    cursor = connection.cursor()
    cursor.execute("SELECT TRIM(RDB$RELATION_NAME) FROM RDB$RELATIONS WHERE RDB$SYSTEM_FLAG = 0 "
                   "AND RDB$VIEW_BLR IS NULL AND COALESCE(RDB$RELATION_TYPE, 0) = 0 ORDER BY 1")
    return [name for (name,) in cursor.fetchall()]


def tables_with_rows(connection) -> list[str]:
    cursor, filled = connection.cursor(), []
    for name in user_tables(connection):
        cursor.execute(f'SELECT FIRST 1 1 FROM "{name}"')
        if cursor.fetchone():
            filled.append(name)
    return filled


def working_copy(bench: str | Path, target: Path) -> Path:
    """Each run works on its own file, so a run can never dirty the next one."""
    shutil.copyfile(local_path(bench), target)
    return target


def describe(path: str | Path) -> tuple[str, str]:
    """Engine version and origin of a bench, for the manifest."""
    connection = open_bench(path)
    try:
        cursor = connection.cursor()
        cursor.execute(f"SELECT RDB$GET_CONTEXT('SYSTEM', 'ENGINE_VERSION'), SOURCE FROM {BENCH_MARKER}")
        engine, source = cursor.fetchone()
        return engine.strip(), source.strip()
    finally:
        connection.close()


def read_settings(copy: str | Path) -> dict:
    """The two numeric columns of the parameters. Text columns are never read."""
    source = local_path(copy)
    check_copy(source)
    connection = connect(source)
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT ID, VREDNOST, NUM_VREDNOST FROM PARAMETAR ORDER BY ID")
        return {"parameters": {str(number): {"VREDNOST": value, "NUM_VREDNOST": other}
                               for number, value, other in cursor.fetchall()}}
    finally:
        connection.close()
