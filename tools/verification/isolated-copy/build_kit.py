"""Developer tool: make the ZIP that the administrator receives.

    python build_kit.py --output FOLDER [--downloads FOLDER]

The two programs come from their official release pages and are accepted only with the pinned hash.
The ZIP is not committed: it holds third-party binaries.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "ACIS-KOPIJA"
FIREBIRD = ("https://github.com/FirebirdSQL/firebird/releases/download/v3.0.14/Firebird-3.0.14.33856-0-x64.zip",
            "a070bc5633f9fb5ad261d87d19276324679e8ec77afb03a2bec056ba7e2d2dad")
PYTHON = ("https://api.nuget.org/v3-flatcontainer/python/3.13.17/python.3.13.17.nupkg",
          "dce409744b088f94c6e37ba41f8100c384c27e029e843237364c602d30d475e5")
# Without the server, its service installers and external functions: the kit must not be able to serve anybody.
FIREBIRD_FILES = re.compile(r"(isql|gbak|gfix)\.exe|[\w]+\.dll|\w+\.dat|firebird\.msg|plugins\.conf|IPLicense\.txt"
                            r"|IDPLicense\.txt|plugins/engine12\.dll|intl/.+")
MODULES = ("benchmark", "engine", "error_checks", "guard", "kit", "privacy", "schema_check", "settings_export", "stock", "usage")
COMMANDS = {"1-PRIPREMI": "pripremi", "1B-PRIPREMI-BEZ-PROVERE": "pripremi --bez-provere-podataka",
            "2-POKRENI": "pokreni", "3-OBRISI": "obrisi"}
# -I keeps out other Python installations, -X utf8 lets the console show Serbian letters.
COMMAND = """@echo off
chcp 65001 >nul
cd /d "%~dp0"
python\\python.exe -I -B -X utf8 skripte\\kit.py {arguments}
echo.
pause
"""


def download(source: tuple[str, str], folder: Path) -> Path:
    url, expected = source
    target = folder / url.rsplit("/", 1)[1]
    if not target.exists():
        with urllib.request.urlopen(url) as response, open(target, "wb") as output:
            shutil.copyfileobj(response, output)
    actual = hashlib.sha256(target.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"{target.name}: unexpected SHA-256 {actual}")
    return target


def unpack(archive: Path, target: Path, prefix: str = "", only: re.Pattern | None = None) -> None:
    with zipfile.ZipFile(archive) as source:
        for name in source.namelist():
            relative = name.removeprefix(prefix)
            if name.endswith("/") or not name.startswith(prefix) or (only and not only.fullmatch(relative)):
                continue
            path = target / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.read(name))


def build(home: Path, downloads: Path) -> None:
    unpack(download(FIREBIRD, downloads), home / "firebird", only=FIREBIRD_FILES)
    unpack(download(PYTHON, downloads), home / "python", prefix="tools/")
    scripts = home / "skripte"
    (scripts / "expected").mkdir(parents=True)
    for module in MODULES:
        shutil.copyfile(HERE / f"{module}.py", scripts / f"{module}.py")
    for path in sorted((HERE / "expected").glob("*.csv")):
        shutil.copyfile(path, scripts / "expected" / path.name)
    for name, arguments in COMMANDS.items():
        (home / f"{name}.cmd").write_text(COMMAND.format(arguments=arguments), encoding="ascii", newline="\r\n")
    guide = (HERE / "UPUTSTVO.txt").read_text(encoding="utf-8")
    (home / "UPUTSTVO.txt").write_text(guide, encoding="utf-8-sig", newline="\r\n")
    (home / "backup").mkdir()
    (home / "backup" / "OVDE-STAVITE-BACKUP.txt").write_text("MAIN.fbk\r\nSUF.fbk\r\n", encoding="ascii", newline="")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--downloads", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        downloads = args.downloads or Path(temporary)
        downloads.mkdir(parents=True, exist_ok=True)
        home = Path(temporary) / NAME
        build(home, downloads)
        archive = args.output / f"{NAME}.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
            for path in sorted(p for p in home.rglob("*") if p.is_file()):
                target.write(path, path.relative_to(home.parent).as_posix())
    print(f"{archive} {archive.stat().st_size} bytes\nSHA-256 {hashlib.sha256(archive.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
