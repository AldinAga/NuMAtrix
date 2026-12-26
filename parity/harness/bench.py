"""Build and open a disposable, empty Firebird database with the ACIS structure.

A bench is a local file that holds structure and invented rows only. It is built from
the exported DDL, or from a metadata-only backup of a copy that the isolated-copy kit
restored. This module never writes to that copy and never opens a remote database.
"""
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "verification"))
from engine_check import DESCRIPTION, isql, shorten_long_names  # noqa: E402

USER = "SYSDBA"  # embedded access checks no password; nothing listens on the network
CHARSET = "WIN1250"
COPY_MARKER = "NXR_ISOLATED_COPY"  # table created by tools/verification/isolated-copy
BENCH_MARKER = "NXR_PARITY_BENCH"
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


def open_bench(path: str | Path):
    if not local_path(path).is_file():
        raise Refused(f"no such bench: {path}")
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


def build_from_ddl(ddl: Path, target: str | Path, isql_path: str = "isql-fb") -> dict:
    """Create the bench from the exported DDL. Any failed statement is an error."""
    bench = _new_file(target)
    raw = Path(ddl).read_bytes()
    # latin-1 keeps every source byte unchanged; the database itself is WIN1250.
    sql, renamed = shorten_long_names(DESCRIPTION.sub("", raw.decode("latin-1")))
    sql, created = CREATE_DATABASE.subn(lambda _: f"CREATE DATABASE '{bench}'", sql, count=1)
    if not created:
        raise Refused("the DDL has no CREATE DATABASE statement to redirect")
    if re.search(r"^\s*CONNECT\s", sql, re.M | re.I):
        raise Refused("the DDL connects to another database")
    script = bench.with_suffix(".ddl.sql")
    try:
        script.write_text(sql, encoding="latin-1")
        output = isql(isql_path, "-i", str(script))
    finally:
        script.unlink(missing_ok=True)
    failed = output.count("Statement failed")
    if failed:
        bench.unlink(missing_ok=True)
        raise RuntimeError(f"{failed} statements failed:\n{output[:2000]}")
    source = f"ddl sha256 {hashlib.sha256(raw).hexdigest()}"
    _mark(bench, source)
    return {"source": source, "renamed_identifiers": len(renamed)}


def build_from_copy(copy: str | Path, target: str | Path, gbak: str = "gbak") -> dict:
    """Create the bench from the structure of a restored copy, without its rows.

    The copy must carry the marker of the isolated-copy kit and be read-only. gbak -m
    backs up metadata only, so no business row can reach the bench.
    """
    source, bench = local_path(copy), _new_file(target)
    check_copy(source)
    backup = bench.with_suffix(".meta.fbk")
    try:
        for arguments in (["-b", "-m", "-g", str(source), str(backup)],
                          ["-c", "-mode", "read_write", str(backup), str(bench)]):
            done = subprocess.run([gbak, "-user", USER, *arguments], capture_output=True,
                                  encoding="latin-1")
            if done.returncode:
                raise RuntimeError(f"gbak failed: {done.stdout}{done.stderr}"[:2000])
    finally:
        backup.unlink(missing_ok=True)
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


def check_copy(source: Path) -> None:
    if not source.is_file():
        raise Refused(f"no such file: {source}")
    connection = connect(source)
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT MON$READ_ONLY FROM MON$DATABASE")
        if cursor.fetchone()[0] != 1:
            raise Refused("the copy is not read-only")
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
    """The numeric parameters of the real copy. Text columns are never read."""
    source = local_path(copy)
    check_copy(source)
    connection = connect(source)
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT ID, VREDNOST FROM PARAMETAR WHERE VREDNOST IS NOT NULL ORDER BY ID")
        return {"parameters": {str(number): value for number, value in cursor.fetchall()}}
    finally:
        connection.close()
