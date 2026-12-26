#!/usr/bin/env bash
# Installs, starts and stops the three engines used by the benchmark, all on localhost.
#   ./engines.sh install | start NAME | stop NAME | restart-cold NAME      NAME: fb3 fb5 pg18
# Linux x64 with glibc; needs libtommath1, libtomcrypt1, libncurses6 and root for restart-cold.
set -euo pipefail
ROOT=${BENCH_ROOT:-/opt/bench}
FB3=Firebird-3.0.14.33856-0.amd64
FB5=Firebird-5.0.4.1812-0-linux-x64
FB3_SHA=d6fedba1108a46cea2b5f753674046fff0e43c6af27ba01657511635cbc9670f
FB5_SHA=ab6a15a0258f38b022be496bb5e038c14e8628ce9acd0f9a06288a3baedd917b
declare -A PORT=([fb3]=3051 [fb5]=3055 [pg18]=5418)
CACHE_MB=2048
mkdir -p "$ROOT"/{dl,data,exchange,log}

fetch() { # url file sha
  [ -f "$ROOT/dl/$2" ] || curl -sSfL -o "$ROOT/dl/$2" "$1/$2"
  echo "$3  $ROOT/dl/$2" | sha256sum -c --quiet
}

install_fb() { # name package tag sha
  local dir="$ROOT/$1"
  [ -d "$dir" ] && return
  fetch "https://github.com/FirebirdSQL/firebird/releases/download/$3" "$2.tar.gz" "$4"
  tar xzf "$ROOT/dl/$2.tar.gz" -C "$ROOT/dl" "$2/buildroot.tar.gz"
  mkdir -p "$dir.tmp"
  tar xzf "$ROOT/dl/$2/buildroot.tar.gz" -C "$dir.tmp" ./opt/firebird 2>/dev/null || tar xzf "$ROOT/dl/$2/buildroot.tar.gz" -C "$dir.tmp" opt/firebird
  mv "$dir.tmp/opt/firebird" "$dir" && rm -r "$dir.tmp"
  # Firebird 3 is linked against older sonames; the distribution ships libtommath.so.1 and libncurses.so.6.
  if [ "$1" = fb3 ]; then
    local lib=/usr/lib/x86_64-linux-gnu
    ln -s "$lib/libtommath.so.1" "$dir/lib/libtommath.so.0"
    for name in ncurses tinfo; do ln -s "$lib/lib$name.so.6" "$dir/lib/lib$name.so.5"; done
  fi
  cat >> "$dir/firebird.conf" <<CONF
RemoteServicePort = ${PORT[$1]}
RemoteBindAddress = localhost
ServerMode = Super
DefaultDbCachePages = $((CACHE_MB * 64))
FileSystemCacheThreshold = 1M
TempCacheLimit = 256M
ExternalFileAccess = Restrict $ROOT/exchange
WireCrypt = Enabled
AuthServer = Srp256, Srp
UserManager = Srp
CONF
  [ "$1" = fb5 ] && printf 'ParallelWorkers = 2\nMaxParallelWorkers = 4\n' >> "$dir/firebird.conf"
  echo "create user SYSDBA password '$BENCH_PASSWORD' using plugin Srp; commit;" |
    FIREBIRD=$dir LD_LIBRARY_PATH=$dir/lib "$dir/bin/isql" -q -user SYSDBA "$dir/security${1#fb}.fdb"
}

install_pg() {
  if [ ! -d "$ROOT/pg18" ]; then
    curl -sSfL https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.9.0-0.tar.bz2 | tar xj -C "$ROOT/dl" bin/micromamba
    "$ROOT/dl/bin/micromamba" create -y -q -r "$ROOT/mamba" -p "$ROOT/pg18" -c conda-forge --override-channels postgresql=18.7
  fi
  [ -d "$ROOT/data/pg18" ] && return
  id bench >/dev/null 2>&1 || useradd -m bench
  install -d -o bench "$ROOT/data/pg18"
  ( umask 077; printf %s "$BENCH_PASSWORD" > "$ROOT/pw" ) && chown bench "$ROOT/pw"
  runuser -u bench -- "$ROOT/pg18/bin/initdb" -D "$ROOT/data/pg18" -E UTF8 --locale=C.UTF-8 -U bench -A scram-sha-256 --pwfile="$ROOT/pw" >/dev/null
  rm "$ROOT/pw"
  cat >> "$ROOT/data/pg18/postgresql.conf" <<CONF
listen_addresses = 'localhost'
port = ${PORT[pg18]}
unix_socket_directories = ''
shared_buffers = ${CACHE_MB}MB
effective_cache_size = 8GB
work_mem = 64MB
maintenance_work_mem = 512MB
max_wal_size = 8GB
random_page_cost = 1.1
jit = off
CONF
}

start() {
  case $1 in
    fb*) FIREBIRD=$ROOT/$1 LD_LIBRARY_PATH=$ROOT/$1/lib setsid "$ROOT/$1/bin/firebird" >"$ROOT/log/$1.log" 2>&1 & echo $! > "$ROOT/$1.pid" ;;
    pg18) runuser -u bench -- "$ROOT/pg18/bin/pg_ctl" -D "$ROOT/data/pg18" -l "$ROOT/data/pg18/server.log" -w start >/dev/null ;;
  esac
  for _ in $(seq 100); do (echo >/dev/tcp/127.0.0.1/"${PORT[$1]}") 2>/dev/null && return; sleep 0.1; done
  echo "$1 did not start" >&2; exit 1
}

stop() {
  case $1 in
    fb*) [ -f "$ROOT/$1.pid" ] || return 0
         # After a reboot the number may belong to another program.
         [ "$(readlink "/proc/$(cat "$ROOT/$1.pid")/exe")" = "$ROOT/$1/bin/firebird" ] || { rm "$ROOT/$1.pid"; return 0; }
         kill "$(cat "$ROOT/$1.pid")" 2>/dev/null || true
         while kill -0 "$(cat "$ROOT/$1.pid")" 2>/dev/null; do sleep 0.1; done; rm "$ROOT/$1.pid" ;;
    pg18) runuser -u bench -- "$ROOT/pg18/bin/pg_ctl" -D "$ROOT/data/pg18" -m fast -w stop >/dev/null 2>&1 || true ;;
  esac
}

[ -f "$ROOT/env" ] || ( umask 077; echo "BENCH_PASSWORD=$(head -c12 /dev/urandom | base32 | tr -d =)" > "$ROOT/env" )
. "$ROOT/env"
case $1 in
  install) install_fb fb3 $FB3 v3.0.14 $FB3_SHA; install_fb fb5 $FB5 v5.0.4 $FB5_SHA; install_pg ;;
  start) start "$2" ;;
  stop) stop "$2" ;;
  restart-cold) stop "$2"; sync; echo 3 > /proc/sys/vm/drop_caches; start "$2" ;;
esac
