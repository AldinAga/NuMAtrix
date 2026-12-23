"""Temporary: find out why the numbering measurement is sometimes missing on Windows."""
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import benchmark, kit, rehearsal, test_kit  # noqa: E401, E402

home = rehearsal.new_home(Path(tempfile.mkdtemp()))
rehearsal.build_backup(home, "MAIN", rehearsal.fixture_script(True))
print(test_kit.kit_run(home, "pripremi")[0])
original = benchmark.concurrent_numbering


def watched(context, database, clients, *rest):
    started = time.time()
    try:
        row = original(context, database, clients, *rest)
        sys.stderr.write(f"{clients} ok {time.time() - started:.1f} {row}\n")
        return row
    except BaseException as error:
        sys.stderr.write(f"{clients} FAILED {type(error).__name__} {time.time() - started:.1f} {getattr(error, 'detail', '')[-600:]}\n")
        for path in sorted((home / "tmp").glob("klijent*.txt")):
            sys.stderr.write(f"   {path.name} {path.stat().st_size} {path.read_text('utf-8', errors='replace')[-200:]!r}\n")
        raise


with mock.patch.object(benchmark, "START_DELAY_S", 4), mock.patch.object(benchmark, "concurrent_numbering", watched), \
        mock.patch.object(benchmark, "SAMPLES", 3), mock.patch.object(benchmark, "CLIENTS", (20,) * 8):
    test_kit.kit_run(home, "pokreni", "--samo", "brzina", "--najduze", "5")
