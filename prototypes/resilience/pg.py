"""Throwaway PostgreSQL servers on loopback ports for the two checks. PGBIN must point to PostgreSQL 18."""
import os
import subprocess
import time
from pathlib import Path

import psycopg

BIN = Path(os.environ.get("PGBIN", "/usr/lib/postgresql/18/bin"))
SYSTEM_USER = os.environ.get("PGTESTUSER", "postgres")  # PostgreSQL refuses to run as root


def run(*command, check=True):
    prefix = ["setpriv", "--reuid", SYSTEM_USER, "--regid", SYSTEM_USER, "--clear-groups"] if os.getuid() == 0 else []
    result = subprocess.run([*prefix, *map(str, command)], capture_output=True, text=True, cwd="/")
    if check and result.returncode:
        raise RuntimeError(f"{command}: {result.stdout}{result.stderr}")
    return result


def init(folder, extra=()):
    run(BIN / "initdb", "-D", folder, "-U", "admin", "-A", "trust", "--no-sync")
    configure(folder, ["listen_addresses='127.0.0.1'", "unix_socket_directories=''", "wal_level=replica", *extra])


def configure(folder, lines):
    path = Path(folder, "postgresql.conf")
    path.write_text(path.read_text() + "\n" + "\n".join(lines) + "\n")


def start(folder, port, wait=True):
    return run(BIN / "pg_ctl", "-D", folder, "-l", f"{folder}.log", "-o", f"-p {port}", "-t", "30",
               *([] if wait else ["-W"]), "start", check=wait)


def stop(folder, mode="immediate"):
    return run(BIN / "pg_ctl", "-D", folder, "-m", mode, "stop", check=False)


def connect(port, user="admin", **kw):
    return psycopg.connect(host="127.0.0.1", port=port, user=user, dbname="postgres", autocommit=True, **kw)


def wait_for(condition, seconds=20):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if condition():
                return True
        except psycopg.Error:
            pass
        time.sleep(0.05)
    raise TimeoutError
