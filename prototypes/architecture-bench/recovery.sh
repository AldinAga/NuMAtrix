#!/usr/bin/env bash
# Backup, restore and return-to-a-moment on every engine: ./recovery.sh [SCALE] [OUT_DIR]
# A restored copy must have the same fingerprint (row counts and sums) and the same number of indexes as the source.
set -euo pipefail
cd "$(dirname "$0")"
R=${BENCH_ROOT:-/opt/bench}
scale=${1:-10} out=${2:-$R/results}
set -a; . "$R/env"; set +a
work=$R/recovery; rm -rf "$work"; mkdir -p "$work"; chown bench "$work"
exec > >(tee "$out/recovery.txt") 2>&1

seconds() { local s; s=$(date +%s.%N); "${@:2}" >/dev/null 2>"$work/err" || { cat "$work/err"; exit 1; }; printf '%s: %.1f s\n' "$1" "$(echo "$(date +%s.%N) - $s" | bc)"; }
fb() { local e=$1; shift; FIREBIRD=$R/$e LD_LIBRARY_PATH=$R/$e/lib ISC_USER=SYSDBA ISC_PASSWORD=$BENCH_PASSWORD "$R/$e/bin/$1" "${@:2}"; }
pg() { PGPASSWORD=$BENCH_PASSWORD PGHOST=localhost PGPORT=${PGPORT:-5418} PGUSER=bench "$R/pg18/bin/$1" "${@:2}"; }
same() { # engine source copy
  local a b
  a=$("$R/bin/Bench" fingerprint --engine "$1" --db "$2"); b=$("$R/bin/Bench" fingerprint --engine "$1" --db "$3")
  [ "$a" = "$b" ] || { echo "$1 fingerprint: DIFFERENT"; diff <(echo "$a") <(echo "$b"); exit 1; }
  echo "$1 fingerprint: identical ($(echo "$a" | wc -l) tables)"
}

for e in fb3 fb5; do
  echo "== $e s$scale"
  port=$([ $e = fb3 ] && echo 3051 || echo 3055) data=$R/data/${e}_s$scale.fdb copy=$R/data/${e}_restored.fdb
  par=$([ $e = fb5 ] && echo "-par 2" || true)
  ./engines.sh start $e; rm -f "$copy"
  # -se runs gbak inside the server. Without it the restore makes a network call for every row.
  # shellcheck disable=SC2086
  seconds "$e gbak backup" fb $e gbak -b $par -se "localhost/$port:service_mgr" "$data" "$work/$e.fbk"
  # shellcheck disable=SC2086
  seconds "$e gbak restore" fb $e gbak -c $par -se "localhost/$port:service_mgr" "$work/$e.fbk" "$copy"
  echo "$e sizes MB: database $(($(stat -c %s "$data") / 1048576)), backup $(($(stat -c %s "$work/$e.fbk") / 1048576))"
  same $e s$scale restored
  for d in "$data" "$copy"; do echo "set heading off; select count(*) from rdb\$indices where rdb\$system_flag = 0;" | fb $e isql -q "localhost/$port:$d" | xargs echo "$e indexes:"; done

  # Incremental backup: a level 0 copy, one good change, a level 1 copy, then a mistake.
  sql() { echo "$1" | fb $e isql -q "localhost/$port:$2"; }
  sql "recreate table marker (id integer); commit;" "$copy"
  seconds "$e nbackup level 0" fb $e nbackup -B 0 "localhost/$port:$copy" "$work/$e.nbk0"
  sql "insert into marker values (1); commit;" "$copy"
  seconds "$e nbackup level 1" fb $e nbackup -B 1 "localhost/$port:$copy" "$work/$e.nbk1"
  sql "set heading off; select count(*) from n_counter;" "$copy" | xargs echo "$e counters before the mistake:"
  sql "insert into marker values (2); commit; delete from n_counter; commit;" "$copy"
  seconds "$e nbackup restore" fb $e nbackup -R "$work/$e.back.fdb" "$work/$e.nbk0" "$work/$e.nbk1"
  mv "$work/$e.back.fdb" "$R/data/${e}_back.fdb"
  sql "set heading off; select 'markers ' || (select count(*) from marker) || ', counters ' || (select count(*) from n_counter) from rdb\$database;" "$R/data/${e}_back.fdb" | xargs echo "$e after return to level 1:"
  ./engines.sh stop $e; rm "$copy" "$R/data/${e}_back.fdb"
done

echo "== pg18 s$scale"
conf=$R/data/pg18/postgresql.conf
mkdir -p "$work/wal" && chown bench "$work/wal"
cp "$conf" "$work/postgresql.conf"
# Whatever happens below, the server must not keep archiving into a folder that is deleted afterwards.
trap 'cp "$work/postgresql.conf" "$conf"; ./engines.sh stop pg18; runuser -u bench -- "$R/pg18/bin/pg_ctl" -D "$work/base" -w stop >/dev/null 2>&1 || true' EXIT
printf "archive_mode = on\narchive_command = 'cp %%p %s/%%f'\n" "$work/wal" >> "$conf"
./engines.sh start pg18
pg dropdb --if-exists restored
seconds "pg18 pg_dump backup" pg pg_dump -Fc -f "$work/pg18.dump" "s$scale"
pg createdb restored
seconds "pg18 pg_restore" pg pg_restore -j 2 -d restored "$work/pg18.dump"
echo "pg18 sizes MB: database $(pg psql -Atc "select pg_database_size('s$scale') / 1048576" postgres), backup $(($(stat -c %s "$work/pg18.dump") / 1048576))"
same pg18 s$scale restored
for d in s$scale restored; do echo "pg18 indexes: $(pg psql -Atc "select count(*) from pg_indexes where schemaname = 'public'" $d)"; done
pg dropdb restored

# Return to a moment: base copy, two good changes, the moment, then a mistake.
pg psql -qc "drop table if exists marker; create table marker (id integer)" "s$scale"
seconds "pg18 base backup, whole server" runuser -u bench -- env PGPASSWORD="$BENCH_PASSWORD" "$R/pg18/bin/pg_basebackup" -h localhost -p 5418 -U bench -D "$work/base" -c fast
pg psql -qc "insert into marker values (1)" "s$scale"; sleep 1
pg psql -qc "insert into marker values (2)" "s$scale"; sleep 1
moment=$(pg psql -Atc "select now()" "s$scale"); sleep 1
before=$(pg psql -Atc "select count(*) from n_counter" "s$scale")
pg psql -qc "delete from n_counter; insert into marker values (3); select pg_switch_wal()" "s$scale" >/dev/null; sleep 2
./engines.sh stop pg18
cat >> "$work/base/postgresql.conf" <<CONF
port = 5419
archive_mode = off
restore_command = 'cp $work/wal/%f %p'
recovery_target_time = '$moment'
recovery_target_action = 'promote'
CONF
runuser -u bench -- touch "$work/base/recovery.signal"
replay() {
  runuser -u bench -- "$R/pg18/bin/pg_ctl" -D "$work/base" -l "$work/base/replay.log" -w -t 300 start
  until [ "$(PGPORT=5419 pg psql -Atc 'select pg_is_in_recovery()' postgres)" = f ]; do sleep 0.1; done
}
seconds "pg18 replay to the chosen moment" replay
echo "pg18 after return to the moment before the mistake: markers $(PGPORT=5419 pg psql -Atc 'select count(*) from marker' "s$scale"), counters $(PGPORT=5419 pg psql -Atc 'select count(*) from n_counter' "s$scale") (before the mistake: $before)"
runuser -u bench -- "$R/pg18/bin/pg_ctl" -D "$work/base" -w stop >/dev/null
trap - EXIT
cp "$work/postgresql.conf" "$conf"
rm -rf "$work"
echo "note: this test empties n_counter in pg18 s$scale; reload that database before the next measurement"
