"""Case files, recordings and the manifest that ties them together."""
import concurrent.futures
import hashlib
import json
import multiprocessing
import os
import random
import tempfile
from pathlib import Path

from . import bench, runner

HERE = Path(__file__).resolve().parents[1]
CASES = HERE / "cases"
RECORDED = HERE / "recorded"
SAME = "same as final"
DEFAULTS = (*runner.SETS, "text")  # "text" names the text columns, where 3.1 and 3.10 are two codes
MANIFEST_KEYS = {"structure", "engine", "company_settings", "cases", "defaults", "fingerprints", "contents"}


class DuplicateCase(Exception):
    pass


class BadRecording(Exception):
    """A set of recordings contradicts itself, so it cannot be compared."""


class UnsafeFolder(Exception):
    """The output folder holds something that is not a set of recordings."""


def load_fixture(cases: Path = CASES) -> dict:
    return json.loads((cases / "fixture.json").read_text(encoding="utf-8"))


def load_cases(cases: Path = CASES) -> dict[str, dict]:
    """Every case by its number; 'theme' is the file it comes from."""
    found = {}
    for path in sorted(cases.glob("*.json")):
        if path.name == "fixture.json":
            continue
        for case in json.loads(path.read_text(encoding="utf-8")):
            if case["id"] in found:
                raise DuplicateCase(case["id"])
            found[case["id"]] = {**case, "theme": path.stem}
    return found


def fingerprint(case: dict, fixture: dict) -> str:
    """Changes when anything that decides the outcome of the case changes."""
    decisive = {k: case[k] for k in ("parameters", "kinds", "setup", "steps", "sets") if k in case}
    shared = {k: v for k, v in fixture.items() if k != "settings"}
    text = json.dumps([shared, decisive], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _run_chunk(job) -> tuple[dict, dict, dict]:
    path, fixture, cases = job
    recordings, failures, defaults = {}, {}, {name: {} for name in DEFAULTS}
    with tempfile.TemporaryDirectory(prefix="parity-") as folder:
        copy = bench.working_copy(path, Path(folder) / "bench.fdb")
        connection, monitor = bench.open_bench(copy), bench.open_bench(copy)
        try:
            generators, structure = runner.prepare(connection), runner.Structure(connection)
            for case in cases:
                outcome = {}
                for which in case.get("sets", runner.SETS):
                    try:
                        outcome[which] = runner.Run(connection, monitor, structure, generators,
                                                    fixture, case, which).run()
                    except runner.CaseError as error:
                        failures[f"{case['id']} {which}"] = str(error)
                        continue
                    for table in tables_of(outcome[which]):
                        defaults[which].setdefault(table, structure.shown_defaults(table, which))
                        defaults["text"].setdefault(table, structure.text_columns(table, which))
                if outcome.get("initial") == outcome.get("final"):
                    outcome["initial"] = SAME
                recordings[case["id"]] = {"id": case["id"], **outcome}
        finally:
            monitor.close()
            connection.close()
    return recordings, failures, defaults


def run_cases(path: Path, cases: dict[str, dict], fixture: dict, seed: int | None = None,
              workers: int | None = None) -> tuple[dict, dict, dict]:
    """Record the cases on private copies of the bench; seed shuffles their order."""
    order = [cases[number] for number in sorted(cases)]
    if seed is not None:
        random.Random(seed).shuffle(order)
    workers = max(1, min(workers or min(4, os.cpu_count() or 1), len(order)))
    jobs = [(path, fixture, order[start::workers]) for start in range(workers)]
    recordings, failures, defaults = {}, {}, {name: {} for name in DEFAULTS}
    with concurrent.futures.ProcessPoolExecutor(workers, multiprocessing.get_context("spawn")) as pool:
        for part, failed, touched in pool.map(_run_chunk, jobs):
            recordings.update(part)
            failures.update(failed)
            for which, tables in touched.items():
                defaults[which].update(tables)
    return dict(sorted(recordings.items())), dict(sorted(failures.items())), _compact(defaults)


def _compact(defaults: dict) -> dict:
    final = dict(sorted(defaults["final"].items()))
    return {"final": final,
            "initial": {t: d for t, d in sorted(defaults["initial"].items()) if final.get(t) != d},
            "text": {t: c for t, c in sorted(defaults["text"].items()) if c}}


def tables_of(steps: list[dict]) -> set[str]:
    return {change["table"] for step in steps for change in step["changes"]}


# -- files --------------------------------------------------------------------
def write_recordings(folder: Path, recordings: dict, defaults: dict, cases: dict, fixture: dict,
                     engine: str, source: str) -> None:
    for path in check_folder(folder):
        path.unlink()
        if path.parent != folder and not any(path.parent.iterdir()):
            path.parent.rmdir()
    folder.mkdir(parents=True, exist_ok=True)
    for number, recording in recordings.items():
        path = folder / cases[number]["theme"] / f"{number}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render(recording), encoding="utf-8", newline="\n")
    _write(folder / "defaults.json", defaults)
    _write(folder / "MANIFEST.json", {
        "structure": source, "engine": engine, "company_settings": "settings" in fixture,
        "cases": len(recordings), "defaults": content_hash(defaults),
        "fingerprints": {number: fingerprint(cases[number], fixture) for number in recordings},
        "contents": {number: content_hash(recording) for number, recording in recordings.items()}})


def check_folder(folder: Path) -> list[Path]:
    """The files a new recording replaces. A folder with anything else in it is refused."""
    files = [p for p in folder.rglob("*") if p.is_symlink() or not p.is_dir()] if folder.exists() else []
    if not files:
        return []
    refusal = UnsafeFolder(f"{folder} is not empty and does not hold only recordings; choose a new folder")
    try:
        manifest = json.loads((folder / "MANIFEST.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise refusal from None
    if not isinstance(manifest, dict) or not MANIFEST_KEYS <= set(manifest) \
            or not isinstance(manifest["contents"], dict):
        raise refusal
    if any(path.is_symlink() for path in files) or len({path.stem for path in files}) != len(files):
        raise refusal
    for path in files:
        place = path.relative_to(folder)
        listed = len(place.parts) == 2 and path.suffix == ".json" and path.stem in manifest["contents"]
        if not listed and place.as_posix() not in ("defaults.json", "MANIFEST.json"):
            raise refusal
    return files


def content_hash(content) -> str:
    return hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def _write(path: Path, content) -> None:
    path.write_text(json.dumps(content, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def render(recording: dict) -> str:
    """One changed row per line, so a difference in Git points at the row."""
    def line(value):
        return json.dumps(value, ensure_ascii=False)

    parts = [f' "id": {line(recording["id"])}']
    for which in runner.SETS:
        if which not in recording:
            continue
        if recording[which] == SAME:
            parts.append(f' "{which}": "{SAME}"')
            continue
        steps = []
        for step in recording[which]:
            fields = [f'"step": {step["step"]}']
            if "error" in step:
                fields.append(f'"error": {line(step["error"])}')
            for key in ("result", "changes"):
                if key in step:
                    rows = ",\n".join("    " + line(row) for row in step[key])
                    fields.append(f'"{key}": [\n{rows}]' if rows else f'"{key}": []')
            steps.append("  {" + ",\n   ".join(fields) + "}")
        parts.append(f' "{which}": [\n' + ",\n".join(steps) + "]")
    return "{\n" + ",\n".join(parts) + "\n}\n"


def read_recordings(folder: Path) -> tuple[dict, dict, dict]:
    """Recordings by case, the defaults and the manifest of a folder."""
    recordings = {}
    for path in sorted(folder.glob("*/*.json")):
        recording = json.loads(path.read_text(encoding="utf-8"))
        if path.stem in recordings:
            raise BadRecording(f"{folder}: {path.stem} is recorded twice")
        if recording.get("id") != path.stem:
            raise BadRecording(f"{path} holds case {recording.get('id')}")
        recordings[path.stem] = recording
    for name in ("defaults.json", "MANIFEST.json"):
        if not (folder / name).is_file():
            raise BadRecording(f"{folder} has no {name}")
    defaults = json.loads((folder / "defaults.json").read_text(encoding="utf-8"))
    manifest = json.loads((folder / "MANIFEST.json").read_text(encoding="utf-8"))
    return recordings, defaults, manifest


def steps_of(recording: dict, which: str) -> list[dict] | None:
    steps = recording.get(which)
    return recording["final"] if steps == SAME else steps
