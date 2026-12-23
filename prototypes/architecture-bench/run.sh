#!/usr/bin/env bash
# One complete run: ./run.sh RUN_NAME [OUT_DIR]. Only one engine is up at a time, except in the feed test.
# ENGINES sets the order; reverse it in the second run so that time of day does not favour one engine.
# Every run reloads the databases, so two runs start from the same state. Takes about half an hour on 4 cores.
set -euo pipefail
cd "$(dirname "$0")"
export BENCH_ROOT=${BENCH_ROOT:-/opt/bench}
run=$1 out=${2:-$BENCH_ROOT/results}
mkdir -p "$out"
engines=${ENGINES:-fb3 fb5 pg18}
./engines.sh install
set -a; . "$BENCH_ROOT/env"; set +a
dotnet build -c Release -o "$BENCH_ROOT/bin" Bench >/dev/null
bench() { "$BENCH_ROOT/bin/Bench" "$@" --run "$run" --out "$out"; }
log() { "$BENCH_ROOT/bin/Bench" "$@" --run "$run" --out "$out" | sed "s/^/$run: /" >> "$out/checks.txt"; }

for scale in 1 10; do [ -d "$BENCH_ROOT/exchange/s$scale" ] || "$BENCH_ROOT/bin/Bench" generate --scale $scale > "$out/rows-s$scale.csv"; done
for e in fb3 fb5 pg18; do ./engines.sh stop $e; done
bench calibrate
for e in $engines; do
  ./engines.sh start $e
  bench load --engine $e --scale 1
  bench reads --engine $e --scale 1
  bench stock --engine $e
  bench documents --engine $e --scale 1
  bench items --engine $e
  bench numbering --engine $e
  bench load --engine $e --scale 10
  bench reads --engine $e --scale 10 --n 30
  bench documents --engine $e --scale 10
  bench mixed --engine $e --scale 10
  bench arch --engine $e
  log lost-reply --engine $e
  log check --engine $e --scale 1
  log plans --engine $e --scale 10
  log check --engine $e --scale 10
  bench cold --engine $e --scale 10
  ./engines.sh stop $e
done
for e in fb3 fb5 pg18; do ./engines.sh start $e; done
log money
log feed
for e in fb3 fb5 pg18; do ./engines.sh stop $e; done
log compare
