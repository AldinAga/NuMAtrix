#!/usr/bin/env bash
# Backup, restore and return-to-a-moment on every engine: ./recovery.sh [SCALE] [OUT_DIR]
# A restored copy, and the database after the return, must hold the same value in every row of ten tables, and the same indexes.
set -euo pipefail
cd "$(dirname "$0")"
R=${BENCH_ROOT:-/opt/bench}
scale=${1:-10} out=${2:-$R/results}
set -a; . "$R/env"; set +a
work=$R/recovery; rm -rf "$work"; mkdir -p "$work"; chown bench "$work"
exec > >(tee "$out/recovery.txt") 2>&1

seconds() { local s; s=$(date +%s.%N); "${@:2}" >/dev/null 2>"$work/err" || { cat "$work/err"; exit 1; }; printf '%s: %.1f s\n' "$1" "$(echo "$(date +%s.%N) - $s" | bc)"; }
fb() { local e=$1; shift; FIREBIRD=$R/$e LD_LIBRARY_PATH=$R/$e/lib ISC_USER=SYSDBA ISC_PASSWORD=$BENCH_PASSWORD "$R/$e/bin/$1" "${@:2}"; }
pg() { PGPASSWORD=$BENCH_PASSWORD PGHOST=localhost PGPORT=5418 PGUSER=bench "$R/pg18/bin/$1" "${@:2}"; }
print() { "$R/bin/Bench" fingerprint --engine "$1" --db "$2"; }
same() { # label expected actual
  [ -n "$2" ] && [ "$2" = "$3" ] || { echo "$1: DIFFERENT"; diff <(echo "$2") <(echo "$3"); exit 1; }
  echo "$1: identical ($(echo "$2" | wc -l) lines)"
}
fb_indexes() { # engine database: name, table, uniqueness, direction, columns, and whether it is active
  echo "set heading off; select trim(i.rdb\$index_name) || ' ' || trim(i.rdb\$relation_name) || ' ' || coalesce(i.rdb\$unique_flag, 0) || ' ' || coalesce(i.rdb\$index_type, 0) || ' ' || coalesce(i.rdb\$index_inactive, 0) || ' ' || (select cast(list(trim(s.rdb\$field_name)) as varchar(200)) from rdb\$index_segments s where s.rdb\$index_name = i.rdb\$index_name) from rdb\$indices i where i.rdb\$system_flag = 0;" | fb "$1" isql -q "$2" | grep . | sort
}
pg_indexes() { pg psql -Atc "select indexdef, indisvalid from pg_indexes join pg_index on indexrelid = (schemaname || '.' || indexname)::regclass where schemaname = 'public' and tablename <> 'marker' order by 1" "$1"; }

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
  original=$(print $e s$scale)
  same "$e restored copy, tables" "$original" "$(print $e restored)"
  same "$e restored copy, indexes" "$(fb_indexes $e "localhost/$port:$data")" "$(fb_indexes $e "localhost/$port:$copy")"

  # Incremental backup: a level 0 copy, one good change, a level 1 copy, then a mistake.
  sql() { echo "$1" | fb $e isql -q "localhost/$port:$2"; }
  sql "recreate table marker (id integer); commit;" "$copy"
  seconds "$e nbackup level 0" fb $e nbackup -B 0 "localhost/$port:$copy" "$work/$e.nbk0"
  sql "insert into marker values (1); commit;" "$copy"
  seconds "$e nbackup level 1" fb $e nbackup -B 1 "localhost/$port:$copy" "$work/$e.nbk1"
  sql "set heading off; select count(*) from n_counter;" "$copy" | xargs echo "$e counters before the mistake:"
  sql "insert into marker values (2); commit; delete from n_counter; commit;" "$copy"
  sql "set heading off; select count(*) from n_counter;" "$copy" | xargs echo "$e counters after the mistake:"
  seconds "$e nbackup restore" fb $e nbackup -R "$work/$e.back.fdb" "$work/$e.nbk0" "$work/$e.nbk1"
  mv "$work/$e.back.fdb" "$R/data/${e}_back.fdb"
  sql "set heading off; select 'markers ' || (select count(*) from marker) || ', counters ' || (select count(*) from n_counter) from rdb\$database;" "$R/data/${e}_back.fdb" | xargs echo "$e after return to level 1:"
  same "$e after return, tables" "$original" "$(print $e back)"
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
original=$(print pg18 s$scale)
same "pg18 restored copy, tables" "$original" "$(print pg18 restored)"
same "pg18 restored copy, indexes" "$(pg_indexes s$scale)" "$(pg_indexes restored)"
pg dropdb restored

# Return to a moment: base copy, two good changes, the moment, then a mistake.
pg psql -qc "drop table if exists marker; create table marker (id integer)" "s$scale"
seconds "pg18 base backup, whole server" runuser -u bench -- env PGPASSWORD="$BENCH_PASSWORD" "$R/pg18/bin/pg_basebackup" -h localhost -p 5418 -U bench -D "$work/base" -c fast
pg psql -qc "insert into marker values (1)" "s$scale"; sleep 1
pg psql -qc "insert into marker values (2)" "s$scale"; sleep 1
moment=$(pg psql -Atc "select now()" "s$scale"); sleep 1
before=$(pg psql -Atc "select count(*) from n_counter" "s$scale")
pg psql -qc "delete from n_counter; insert into marker values (3); select pg_switch_wal()" "s$scale" >/dev/null; sleep 2
echo "pg18 counters after the mistake: $(pg psql -Atc "select count(*) from n_counter" "s$scale")"
./engines.sh stop pg18
cat >> "$work/base/postgresql.conf" <<CONF
archive_mode = off
restore_command = 'cp $work/wal/%f %p'
recovery_target_time = '$moment'
recovery_target_action = 'promote'
CONF
runuser -u bench -- touch "$work/base/recovery.signal"
replay() {
  runuser -u bench -- "$R/pg18/bin/pg_ctl" -D "$work/base" -l "$work/base/replay.log" -w -t 300 start
  until [ "$(pg psql -Atc 'select pg_is_in_recovery()' postgres)" = f ]; do sleep 0.1; done
}
seconds "pg18 replay to the chosen moment" replay
echo "pg18 after return to the moment before the mistake: markers $(pg psql -Atc 'select count(*) from marker' "s$scale"), counters $(pg psql -Atc 'select count(*) from n_counter' "s$scale") (before the mistake: $before)"
same "pg18 after return, tables" "$original" "$(print pg18 s$scale)"
runuser -u bench -- "$R/pg18/bin/pg_ctl" -D "$work/base" -w stop >/dev/null
trap - EXIT
cp "$work/postgresql.conf" "$conf"
rm -rf "$work"
echo "note: this test empties n_counter in pg18 s$scale; reload that database before the next measurement"
