"""Runs the kit's own Firebird 3 programs in embedded mode.

No server is started and no password is used. The configuration written here is itself a
guard: the engine has no network provider and refuses every file outside the kit's folder.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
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
    pass


class Engine:
    def __init__(self, home: Path):
        self.home = home
        self.root = home / "firebird"
        self.databases = home / "baze"
        self.temporary = home / "tmp"
        self._scripts = 0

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
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        return subprocess.Popen(args, env=self.environment(), cwd=self.temporary, stdin=subprocess.DEVNULL,
                                creationflags=flags, **options)

    def tool(self, name: str, *args: str, message: str = "") -> str:
        """Run gbak or gfix and show that it is still working."""
        log = self.temporary / f"{name}.log"
        with open(log, "wb") as output:
            process = self.popen([self.program(name), "-user", USER, *args], stdout=output, stderr=output)
            started = shown = time.monotonic()
            while True:
                try:
                    code = process.wait(timeout=5)
                    break
                except subprocess.TimeoutExpired:
                    if message and time.monotonic() - shown > 60:
                        shown = time.monotonic()
                        print(f"   {message}: još radi, {int((shown - started) / 60)} min", flush=True)
                except BaseException:
                    process.kill()
                    raise
        text = log.read_bytes().decode("utf-8", errors="replace")
        if code:
            raise QueryError(f"{name}, kod {code}", text[-4000:])
        return text

    # Queries ----------------------------------------------------------------------------

    def start_script(self, database: Path, sql: str, stdout) -> tuple[subprocess.Popen, Path]:
        guard.check_copy_path(database, self.databases)
        self._scripts += 1
        script = self.temporary / f"q{os.getpid()}_{self._scripts}.sql"
        script.write_text(sql, encoding="utf-8", newline="\n")
        args = [self.program("isql"), "-q", "-b", "-m", "-nod", "-ch", "UTF8", "-user", USER,
                "-i", str(script), str(database)]
        return self.popen(args, stdout=stdout, stderr=subprocess.STDOUT), script

    def script(self, database: Path, sql: str, timeout: float | None = None) -> str:
        process, path = self.start_script(database, sql, subprocess.PIPE)
        try:
            output, _ = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()  # Embedded mode: the query lives in this process and ends with it.
            process.communicate()
            raise QueryTimeout() from None
        except BaseException:
            process.kill()
            process.communicate()
            raise
        finally:
            path.unlink(missing_ok=True)
        text = output.decode("utf-8", errors="replace").replace("\r\n", "\n")
        check_output(text, process.returncode)
        return text

    def select(self, database: Path, columns: dict[str, str], source: str, *,
               timeout: float | None = None, before: str = SNAPSHOT_READ) -> list[dict[str, str | None]]:
        """Run one SELECT. `columns` maps an alias to its expression, `source` starts at FROM."""
        # isql pads names by bytes, so it sees only plain ones; the callers' names can hold Serbian letters.
        plain = [f"C{index}" for index in range(len(columns))]
        fields = ", ".join(f"{expression} AS {name}" for name, expression in zip(plain, columns.values()))
        sql = f"{before}SET LIST ON;\nSET BLOB ALL;\nSELECT {fields}, '{ROW}' AS \"@\"\n{source};\n"
        return [dict(zip(columns, row.values())) for row in parse_rows(self.script(database, sql, timeout), plain)]


def check_output(text: str, returncode: int) -> None:
    state = re.search(r"^Statement failed, SQLSTATE = (\w+)", text, re.M)
    if state or returncode:
        raise QueryError(f"SQLSTATE {state[1]}" if state else f"isql, kod {returncode}", text[-2000:])


def parse_rows(text: str, columns: list[str]) -> list[dict[str, str | None]]:
    """Read the output of SET LIST ON. The last column of every row is "@" with a fixed text.

    Columns come in a known order, so text with line breaks is safe.
    """
    rows: list[dict[str, str | None]] = []
    parts: list[list[str]] = []
    for line in text.split("\n"):
        if len(parts) < len(columns) and line[:31] == columns[len(parts)][:31].ljust(31):
            parts.append([line[32:]])
        elif len(parts) == len(columns) and line[:31] == "@".ljust(31) and line[32:].rstrip() == ROW:
            values = ["\n".join(p).rstrip() for p in parts]
            rows.append({c: None if v == "<null>" else v for c, v in zip(columns, values)})
            parts = []
        elif parts:
            parts[-1].append(line)
    if parts:
        raise QueryError("izlaz programa isql nije pročitan", text[-500:])
    return rows


def quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"
