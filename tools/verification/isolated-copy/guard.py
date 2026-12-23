"""Checks that must pass before any script of the kit touches a database.

The kit works only on databases that it restored itself, on a machine without a network.
There is no switch that turns a check off.
"""
from __future__ import annotations

import contextlib
import ctypes
import os
import socket
import subprocess
import sys
from pathlib import Path

FIREBIRD_PORT = 3050
MARKER_TABLE = "NXR_ISOLATED_COPY"
# Addresses reserved for documentation (RFC 5737, RFC 3849). connect() on a UDP socket
# only asks the system for a route; it sends nothing.
ROUTE_PROBES = ((socket.AF_INET, "192.0.2.1"), (socket.AF_INET6, "2001:db8::1"))


class Refused(Exception):
    """The kit must not continue. The message is shown to the administrator."""


def is_local_only(address: str) -> bool:
    address = address.split("%")[0].lower()
    return address.startswith(("127.", "169.254.", "fe80:", "0.")) or address in ("::1", "::", "")


def network_addresses() -> list[str]:
    """Addresses through which this machine could reach another one."""
    found = set()
    for family, target in ROUTE_PROBES:
        try:
            with socket.socket(family, socket.SOCK_DGRAM) as probe:
                probe.connect((target, 9))
                found.add(probe.getsockname()[0])
        except OSError:
            pass
    try:
        found |= {item[4][0] for item in socket.getaddrinfo(socket.gethostname(), None)}
    except OSError:
        pass
    return sorted(a for a in found if not is_local_only(a))


def port_in_use(port: int = FIREBIRD_PORT) -> bool:
    """True when some program already listens on the port. Nothing is contacted."""
    for host in ("", "127.0.0.1"):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                probe.bind((host, port))
            except OSError:
                return True
    return False


def server_running() -> bool:
    """True when a Firebird server process exists, whatever port it uses."""
    servers = ("firebird", "fbserver", "fb_inet_server", "fb_smp_server")
    if sys.platform == "win32":
        done = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace")
        if done.returncode or not done.stdout.strip():
            raise Refused("Windows nije dao spisak pokrenutih programa. Restartujte računar i pokrenite ponovo.")
        names = [line.split(",")[0].strip('"').lower() for line in done.stdout.splitlines()]
    else:
        names = []
        for path in Path("/proc").glob("[0-9]*/comm"):
            try:
                names.append(path.read_text().strip().lower())
            except OSError:  # The process has just ended.
                pass
    return any(name.removesuffix(".exe") in servers for name in names)


def is_remote_path(path: Path) -> bool:
    """True for UNC paths and mapped network drives."""
    text = str(path)
    if text.startswith(("\\\\", "//")):
        return True
    if sys.platform == "win32":
        drive_remote = 4
        return ctypes.windll.kernel32.GetDriveTypeW(path.anchor) == drive_remote
    return False


def check_machine() -> None:
    addresses = network_addresses()
    if addresses:
        raise Refused(
            "Ovaj računar je povezan na mrežu. Isključite mrežni kabl, Wi-Fi i VPN, pa pokrenite ponovo.\n"
            "Broj aktivnih mrežnih adresa: " + str(len(addresses)))
    if port_in_use() or server_running():
        raise Refused(
            "Na ovom računaru već radi neki server baze. "
            "To može biti pravi ACIS server. Koristite drugi, prazan računar.")


def check_folder(folder: Path) -> None:
    if is_remote_path(folder):
        raise Refused("Paket je na mrežnom disku. Prekopirajte ga na lokalni disk, na primer C:\\ACIS-KOPIJA.")
    if not str(folder).isascii() or any(c in str(folder) for c in "';\"$()"):
        raise Refused("Putanja paketa sme da ima samo obična slova. Koristite C:\\ACIS-KOPIJA.")


@contextlib.contextmanager
def only_one(folder: Path):
    """Two windows of the kit would delete each other's files. The system drops the lock when the program ends."""
    with open(folder / "radi.lck", "a+b") as handle:
        handle.seek(0)
        try:
            if sys.platform == "win32":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Refused("Paket već radi u drugom prozoru. Sačekajte da taj prozor završi.") from None
        yield


def check_backup(path: Path) -> None:
    """Accept a gbak backup only. A live database file is refused."""
    if not path.is_file():
        raise Refused(f"Nedostaje fajl {path.name} u folderu {path.parent.name}.")
    if is_remote_path(path.resolve()):
        raise Refused(f"{path.name} je na mrežnom disku. Prekopirajte ga na ovaj računar.")
    with open(path, "rb") as handle:
        head = handle.read(4)
    # A gbak file starts with the record rec_burp (0) and the attribute att_backup_format (2... length 4).
    if len(head) < 4 or head[0] != 0 or head[2] != 4:
        raise Refused(f"{path.name} nije backup napravljen programom gbak. "
                      "Ne kopirajte živu bazu (.FDB); pitajte Art Computer za gbak backup.")


def check_copy_path(database: Path, folder: Path) -> None:
    """The file must be a plain file directly inside the kit's own database folder."""
    if database.is_symlink() or not database.is_file():
        raise Refused(f"Baza {database.name} ne postoji. Prvo pokrenite 1-PRIPREMI.")
    if database.resolve().parent != folder.resolve() or is_remote_path(database.resolve()):
        raise Refused("Baza nije u folderu paketa. Skripte rade samo nad kopijom koju je paket sam napravio.")
    if os.stat(database).st_nlink != 1:
        raise Refused("Fajl baze ima još jedno ime na disku. Skripte rade samo nad sopstvenom kopijom.")
