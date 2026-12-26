"""Runs the kit's own Firebird 3 programs in embedded mode.

No server is started and no password is used. The configuration written here is itself a
guard: the engine has no network provider and refuses every file outside the kit's folder.
"""
from __future__ import annotations

import contextlib
import os
import re
import subprocess
import sys
import time
from collections.abc import Iterable
from pathlib import Path

import guard

USER = "SYSDBA"  # Embedded mode does not ask for a password; the file system is the gate.
ROW = "@@ROW"
SNAPSHOT_READ = "SET TRANSACTION READ ONLY ISOLATION LEVEL SNAPSHOT;\n"

CONFIG = """# Written by the isolated copy kit. Do not edit: the scripts compare this file before every run.
Providers = Engine12
ServerMode = Classic
DatabaseAccess = Restrict {databases}
ExternalFileAccess = None
UdfAccess = None
TempDirectories = {temporary}
"""


class QueryError(Exception):
    """A query failed. `code` is safe to export; `detail` may contain data and stays local."""

    def __init__(self, code: str, detail: str):
        super().__init__(code)
        self.code, self.detail = code, detail


class QueryTimeout(Exception):
    code = "upit je trajao predugo"
    detail = ""


class Engine:
    def __init__(self, home: Path):
        self.home = home
        self.root = home / "firebird"
        self.databases = home / "baze"
        self.temporary = home / "tmp"
        self._scripts = 0
        self.limit: float | None = None  # seconds for a query whose caller names no limit

    # Set-up -----------------------------------------------------------------------------

    def config_text(self) -> str:
        return CONFIG.format(databases=self.databases, temporary=self.temporary)

    def write_config(self) -> None:
        self.databases.mkdir(exist_ok=True)
        self.temporary.mkdir(exist_ok=True)
        (self.root / "firebird.conf").write_text(self.config_text(), encoding="ascii")
        # An alias could point outside the folder, so the kit has none.
        (self.root / "databases.conf").write_text("# No aliases.\n", encoding="ascii")

    def check_config(self) -> None:
        try:
            current = (self.root / "firebird.conf").read_text(encoding="ascii")
            aliases = (self.root / "databases.conf").read_text(encoding="ascii")
        except (OSError, UnicodeDecodeError):
            current = aliases = ""
        if current != self.config_text() or aliases != "# No aliases.\n":
            raise guard.Refused("Podešavanje Firebirda u paketu nije ono koje je paket napravio. "
                                "Pokrenite 1-PRIPREMI u novom, praznom folderu paketa.")

    def program(self, name: str) -> str:
        for candidate in (self.root / f"{name}.exe", self.root / "bin" / name):
            if candidate.exists():
                return str(candidate)
        raise guard.Refused(f"U folderu firebird nedostaje program {name}. Raspakujte ceo paket ponovo.")

    def environment(self) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("ISC_", "FIREBIRD", "FB_"))}
        env.update(FIREBIRD=str(self.root), FIREBIRD_LOCK=str(self.temporary), FIREBIRD_TMP=str(self.temporary))
        return env

    def popen(self, args: list[str], **options) -> subprocess.Popen:
        # Without a console gbak ends with an error on an incomplete backup instead of asking for the next volume.
        apart = {"creationflags": subprocess.DETACHED_PROCESS} if sys.platform == "win32" else {"start_new_session": True}
        return subprocess.Popen(args, env=self.environment(), cwd=self.temporary, stdin=subprocess.DEVNULL, **apart, **options)

    def wait(self, process: subprocess.Popen, message: str, timeout: float | None = None) -> int:
        """Wait for a program and show every minute that it is still working. On any interruption end it."""
        started = shown = time.monotonic()
        try:
            while True:
                passed = time.monotonic() - started
                if timeout and passed >= timeout:
                    raise QueryTimeout()
                try:
                    return process.wait(timeout=min(5, timeout - passed) if timeout else 5)
                except subprocess.TimeoutExpired:
                    if time.monotonic() - shown > 60:
                        shown = time.monotonic()
                        print(f"   {message}: još radi, {int((shown - started) / 60)} min", flush=True)
        except BaseException:
            process.kill()  # Embedded mode: the query lives in this process and ends with it.
            process.wait()
            raise

    def tool(self, name: str, *args: str, message: str = "") -> str:
        """Run gbak or gfix."""
        log = self.temporary / f"{name}.log"
        with open(log, "wb") as output:
            process = self.popen([self.program(name), "-user", USER, *args], stdout=output, stderr=output)
            code = self.wait(process, message or name)
        text = log.read_bytes().decode("utf-8", errors="replace")
        if code:
            raise QueryError(f"{name}, kod {code}", text[-4000:])
        return text

    # Queries ----------------------------------------------------------------------------

    def start_script(self, database: Path, sql: str, stdout, keep_going: bool = False) -> tuple[subprocess.Popen, Path]:
        guard.check_copy_path(database, self.databases)
        self._scripts += 1
        script = self.temporary / f"q{os.getpid()}_{self._scripts}.sql"
        script.write_text(sql, encoding="utf-8", newline="\n")
        args = [self.program("isql"), "-q", *([] if keep_going else ["-b"]), "-m", "-nod", "-ch", "UTF8", "-user", USER,
                "-i", str(script), str(database)]
        return self.popen(args, stdout=stdout, stderr=subprocess.STDOUT), script

    @contextlib.contextmanager
    def output_of(self, database: Path, sql: str, timeout: float | None):
        """Run a script and open its output. It goes through a file, because a result can be larger than memory."""
        path = self.temporary / f"izlaz{os.getpid()}.txt"
        try:
            with open(path, "wb") as output:
                process, script = self.start_script(database, sql, output)
                try:
                    code = self.wait(process, "upit", timeout or self.limit)
                finally:
                    script.unlink(missing_ok=True)
            with open(path, "rb") as output:
                output.seek(max(0, path.stat().st_size - 8000))
                check_output(output.read().decode("utf-8", errors="replace").replace("\r\n", "\n"), code)
            with open(path, encoding="utf-8", errors="replace", newline="\n") as output:
                yield output
        finally:
            for attempt in range(5):  # An antivirus can hold a new file for a moment.
                try:
                    path.unlink(missing_ok=True)
                    break
                except PermissionError:
                    time.sleep(1)

    def script(self, database: Path, sql: str, timeout: float | None = None) -> str:
        with self.output_of(database, sql, timeout) as output:
            return output.read().replace("\r\n", "\n")

    def attempt(self, database: Path, statements: list[str], message: str) -> str:
        """Run every statement, also after one of them fails. Return what isql wrote."""
        log = self.temporary / "pokusaj.log"
        with open(log, "wb") as output:
            process, script = self.start_script(database, "SET AUTODDL ON;\n" + ";\n".join(statements) + ";\n", output, True)
            try:
                self.wait(process, message)
            finally:
                script.unlink(missing_ok=True)
        return log.read_text(encoding="utf-8", errors="replace")

    def select(self, database: Path, columns: dict[str, str], source: str, *,
               timeout: float | None = None, before: str = SNAPSHOT_READ) -> list[dict[str, str | None]]:
        """Run one SELECT. `columns` maps an alias to its expression, `source` starts at FROM."""
        # isql pads names by bytes, so it sees only plain ones; the callers' names can hold Serbian letters.
        plain = [f"C{index}" for index in range(len(columns))]
        fields = ", ".join(f"{expression} AS {name}" for name, expression in zip(plain, columns.values()))
        sql = f"{before}SET LIST ON;\nSET BLOB ALL;\nSELECT {fields}, '{ROW}' AS \"@\"\n{source};\n"
        with self.output_of(database, sql, timeout) as output:
            return [dict(zip(columns, row.values())) for row in parse_rows(output, plain)]


def check_output(text: str, returncode: int) -> None:
    state = re.search(r"^Statement failed, SQLSTATE = (\w+)", text, re.M)
    if state or returncode:
        raise QueryError(f"SQLSTATE {state[1]}" if state else f"isql, kod {returncode}", text[-2000:])


def parse_rows(lines: Iterable[str], columns: list[str]) -> list[dict[str, str | None]]:
    """Read the output of SET LIST ON. The last column of every row is "@" with a fixed text.

    Columns come in a known order, so text with line breaks is safe.
    """
    rows: list[dict[str, str | None]] = []
    parts: list[list[str]] = []
    for line in lines:
        line = line.rstrip("\r\n")
        if len(parts) < len(columns) and line[:31] == columns[len(parts)][:31].ljust(31):
            parts.append([line[32:]])
        elif len(parts) == len(columns) and line[:31] == "@".ljust(31) and line[32:].rstrip() == ROW:
            # Balances repeat the same few numbers, so equal texts share one object.
            values = [sys.intern("\n".join(p).rstrip()) for p in parts]
            rows.append({c: None if v == "<null>" else v for c, v in zip(columns, values)})
            parts = []
        elif parts:
            parts[-1].append(line)
    if parts:
        raise QueryError("izlaz programa isql nije pročitan", repr(parts)[-500:])
    return rows


def quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"
