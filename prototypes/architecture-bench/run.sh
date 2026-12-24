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
# A step's results are added only when it has finished, and a finished step is skipped when the same run is started again.
step() { # checks|results, then the arguments of Bench
  local kind=$1 mark; shift
  mark="$out/.done/$run $*"
  [ -f "$mark" ] && return
  rm -rf "$out/.part"; mkdir -p "$out/.part" "$out/.done"
  if [ "$kind" = checks ]; then
    "$BENCH_ROOT/bin/Bench" "$@" --run "$run" --out "$out/.part" > "$out/.part/log"
    sed "s/^/$run: /" "$out/.part/log" >> "$out/checks.txt"
  else
    "$BENCH_ROOT/bin/Bench" "$@" --run "$run" --out "$out/.part"
  fi
  for f in summary raw; do
    [ -f "$out/.part/$f.csv" ] || continue
    [ -f "$out/$f.csv" ] || head -1 "$out/.part/$f.csv" > "$out/$f.csv"
    tail -n +2 "$out/.part/$f.csv" >> "$out/$f.csv"
  done
  touch "$mark"
}
bench() { step results "$@"; }
log() { step checks "$@"; }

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
  log date-index --engine $e --scale 10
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
"$BENCH_ROOT/bin/Bench" compare --out "$out" | tee "$out/compare.txt"
