"""Record what ACIS does with the reference documents and compare recordings.

python parity/parity.py build --ddl ../MAIN.sql --bench bench.fdb
python parity/parity.py build --copy COPY.fdb --bench bench.fdb
python parity/parity.py verify --bench bench.fdb
See parity/README.md.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import bench, compare, coverage, store  # noqa: E402

# Only a bench built from this export may be recorded in the public repository.
EXPORT = f"ddl sha256 {bench.EXPORT_SHA256}"
COVERAGE = store.HERE / "COVERAGE.md"


def build(args) -> int:
    if args.ddl:
        done = bench.build_from_ddl(args.ddl, args.bench, args.isql, args.sha256)
    else:
        done = bench.build_from_copy(args.copy, args.bench, args.gbak)
    print(json.dumps(done))
    return 0


def _record(args, seed=None):
    fixture, cases = store.load_fixture(), store.load_cases()
    if getattr(args, "settings", None):
        fixture = {**fixture, "settings": json.loads(args.settings.read_text(encoding="utf-8"))}
    if args.only:
        cases = {number: case for number, case in cases.items() if number.startswith(tuple(args.only))}
    if not cases:
        raise SystemExit("no such case")
    recordings, failures, defaults = store.run_cases(args.bench, cases, fixture, seed)
    for name, reason in failures.items():
        print(f"FAILED {name}: {reason}")
    return cases, fixture, recordings, failures, defaults


def record(args) -> int:
    if (args.only or args.settings) and args.out.resolve() == store.RECORDED:
        raise SystemExit("a part of the cases, or the company's settings, need another --out")
    engine, source = bench.describe(args.bench)
    if args.settings or source != EXPORT:
        refuse_repository(args.out)  # what the company's own copy shows stays outside the public repository
    store.check_folder(args.out)
    cases, fixture, recordings, failures, defaults = _record(args)
    if failures:
        return 1
    store.write_recordings(args.out, recordings, defaults, cases, fixture, engine, source)
    print(f"{len(recordings)} cases recorded in {args.out}")
    return 0


def verify(args) -> int:
    """Record twice in different orders; both must equal the recordings in the repository."""
    committed, defaults, _ = store.read_recordings(store.RECORDED)
    bad = 0
    for run, seed in enumerate((None, args.seed), 1):
        cases, _, recordings, failures, new_defaults = _record(args, seed)
        expected = {number: committed.get(number) for number in cases}
        changed = [number for number in cases if recordings.get(number) != expected[number]]
        for number in changed:
            print(f"run {run}: {number} differs from the recording")
        same_defaults = all(table in full and full[table] == columns for which in store.runner.SETS
                            for full in [compare.defaults_of(defaults, which)]
                            for table, columns in compare.defaults_of(new_defaults, which).items()) and all(
                                defaults["text"].get(table) == columns
                                for table, columns in new_defaults["text"].items())
        if not same_defaults:
            print(f"run {run}: column defaults differ from the recording")
        print(f"run {run}: {len(cases) - len(changed)} of {len(cases)} cases identical")
        bad += len(changed) + len(failures) + (not same_defaults)
    return int(bool(bad))


def compare_command(args) -> int:
    scope = compare.load_scope()
    register = compare.load_register(args.register, scope)
    if args.report:
        refuse_repository(args.report)
    sides, manifests = [], []
    for folder in (args.left, args.right):
        recordings, defaults, manifest = store.read_recordings(folder)
        sides.append((recordings, defaults))
        manifests.append(manifest.get("fingerprints", {}))
    stale = sorted(n for n in set(manifests[0]) & set(manifests[1]) if manifests[0][n] != manifests[1][n])
    unknown = sorted(n for n in set(sides[0][0]) & set(sides[1][0]) if any(n not in m for m in manifests))
    if unknown:
        raise compare.BadRecording(f"MANIFEST.json has no fingerprint for: {', '.join(unknown[:10])}")
    if stale:
        raise compare.BadRecording(f"recorded from different versions of the case: {', '.join(stale[:10])}")
    if args.only:
        sides = [({n: r for n, r in rows.items() if n.startswith(tuple(args.only))}, d) for rows, d in sides]
    if not sides[0][0]:
        raise SystemExit(f"no recordings in {args.left}")
    found = compare.compare(*sides, None if args.everything else scope)
    explained, still_open, unused = compare.explain(found, register)
    skipped = [] if args.everything else compare.skipped_tables(*sides, scope)
    if args.report:
        content = {"open": still_open, "explained": explained, "unused": unused, "outside_scope": skipped}
        args.report.write_text(json.dumps(content, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for d in still_open[:args.show]:
        place = " ".join(str(p) for p in (d["table"], d["row"], d["column"]) if p)
        print(f"{d['case']} {d['set']} step {d['step']}: {place}: {d['left']} -> {d['right']}")
    if len(still_open) > args.show:
        print(f"... and {len(still_open) - args.show} more")
    print(f"{len(still_open)} open differences in {len(Counter(d['case'] for d in still_open))} cases, "
          f"{len(explained)} explained, {len(sides[0][0])} cases compared")
    if skipped:
        print("tables outside scope.json also differ: " + ", ".join(skipped))
    if unused:
        print("register entries without a difference: " + ", ".join(unused))
    return int(bool(still_open))


def coverage_command(args) -> int:
    text = coverage.render(store.load_cases(), store.read_recordings(store.RECORDED)[0])
    if args.check:
        current = COVERAGE.read_text(encoding="utf-8") if COVERAGE.is_file() else ""
        if current != text:
            print("COVERAGE.md is stale; run: python parity/parity.py coverage")
            return 1
        return 0
    COVERAGE.write_text(text, encoding="utf-8", newline="\n")
    return 0


def settings(args) -> int:
    refuse_repository(args.out)
    values = bench.read_settings(args.copy)
    args.out.write_text(json.dumps(values, indent=1) + "\n", encoding="utf-8")
    print(f"{len(values['parameters'])} parameters written to {args.out}")
    return 0


def refuse_repository(path: Path) -> None:
    """The company's settings stay out of the public repository."""
    if path.resolve().is_relative_to(store.HERE.parent):
        raise SystemExit(f"{path} is inside the repository; what comes from the company must stay outside it")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(required=True)

    def command(name, function, text):
        sub = commands.add_parser(name, help=text)
        sub.set_defaults(run=function)
        return sub

    sub = command("build", build, "make an empty bench with the ACIS structure")
    origin = sub.add_mutually_exclusive_group(required=True)
    origin.add_argument("--ddl", type=Path, help="exported MAIN metadata")
    origin.add_argument("--copy", help="read-only copy restored by the isolated-copy kit")
    sub.add_argument("--bench", required=True)
    sub.add_argument("--isql", default="isql-fb")
    sub.add_argument("--sha256", default=bench.EXPORT_SHA256, help="hash of another script that you have read")
    sub.add_argument("--gbak", default="gbak")

    sub = command("settings", settings, "read the parameters of the real copy into a file outside the repository")
    sub.add_argument("--copy", required=True)
    sub.add_argument("--out", type=Path, required=True)

    for name, function, text in (("record", record, "record the cases"),
                                 ("verify", verify, "record twice and compare with the repository")):
        sub = command(name, function, text)
        sub.add_argument("--bench", required=True)
        sub.add_argument("--only", nargs="+", help="case numbers or their beginnings")
        if name == "record":
            sub.add_argument("--settings", type=Path, help="file written by the settings command")
            sub.add_argument("--out", type=Path, default=store.RECORDED)
        else:
            sub.add_argument("--seed", type=int, default=1)

    sub = command("compare", compare_command, "list the differences between two folders of recordings")
    sub.add_argument("left", type=Path)
    sub.add_argument("right", type=Path)
    sub.add_argument("--register", type=Path, default=compare.DIFFERENCES)
    sub.add_argument("--everything", action="store_true", help="also tables and columns outside scope.json")
    sub.add_argument("--only", nargs="+")
    sub.add_argument("--report", type=Path)
    sub.add_argument("--show", type=int, default=40)

    sub = command("coverage", coverage_command, "write COVERAGE.md")
    sub.add_argument("--check", action="store_true")

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (bench.Refused, store.UnsafeFolder, compare.BadRegister, compare.BadRecording) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
