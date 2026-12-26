"""What is lost when the main database server disappears, by kind of protection.

    PGBIN=/path/to/postgresql18/bin python loss_window.py

A writer commits one numbered row at a time; the last number that the server confirmed is the truth.
"The server disappears" = immediate stop, and its data folder is never read again.
"""
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

import psycopg

import pg

MAIN, SECOND = 54421, 54422


class Writer(threading.Thread):
    def __init__(self, port):
        super().__init__(daemon=True)
        self.port, self.confirmed, self.running = port, {}, True

    def run(self):
        try:
            con, n = pg.connect(self.port), 0
            while self.running:
                n += 1
                con.execute("INSERT INTO sale(id) VALUES (%s)", (n,))
                self.confirmed[n] = time.monotonic()
                time.sleep(0.005)
        except psycopg.Error:
            pass


def lost(writer, port, died):
    con = pg.connect(port)
    there = {n for (n,) in con.execute("SELECT id FROM sale")}
    con.close()
    missing = [n for n in writer.confirmed if n not in there]
    window = died - writer.confirmed[min(missing)] if missing else 0
    return f"{len(missing)} of {len(writer.confirmed)} confirmed rows lost, the oldest confirmed {window:.1f} s before the failure"


class Site:
    def __init__(self, base, name, settings=()):
        self.base = Path(base, name)
        self.base.mkdir()
        (self.base / "wal").mkdir()
        for folder in (self.base, self.base / "wal"):
            shutil.chown(folder, pg.SYSTEM_USER)
        self.main, self.second = self.base / "main", self.base / "second"
        archive = f"archive_command='test ! -f {self.base}/wal/%f && cp %p {self.base}/wal/%f.part && mv {self.base}/wal/%f.part {self.base}/wal/%f'"
        pg.init(self.main, ["archive_mode=on", archive, *settings])
        pg.start(self.main, MAIN)
        self.con = pg.connect(MAIN)
        self.con.execute("CREATE TABLE sale(id int PRIMARY KEY, at timestamptz DEFAULT clock_timestamp())")

    def base_backup(self, target, *extra):
        pg.run(pg.BIN / "pg_basebackup", "-h", "127.0.0.1", "-p", MAIN, "-U", "admin", "-D", target, "-c", "fast", "--no-sync", *extra)

    def standby(self):
        self.base_backup(self.second, "-R", "-X", "stream")
        pg.start(self.second, SECOND)
        pg.wait_for(lambda: self.con.execute("SELECT count(*) FROM pg_stat_replication WHERE state='streaming'").fetchone()[0])

    def recover(self, *lines):
        """Start the second folder as a restored copy fed from the archive."""
        pg.configure(self.second, [f"restore_command='cp {self.base}/wal/%f %p'", *lines])
        (self.second / "recovery.signal").touch()
        shutil.chown(self.second / "recovery.signal", pg.SYSTEM_USER)
        try:
            pg.start(self.second, SECOND)
            pg.wait_for(lambda: not pg.connect(SECOND).execute("SELECT pg_is_in_recovery()").fetchone()[0])
            return True
        except (RuntimeError, TimeoutError, psycopg.Error):
            return False

    def close(self):
        pg.stop(self.second)
        pg.stop(self.main)


def write_then_die(site, seconds, before_death=None):
    writer = Writer(MAIN)
    writer.start()
    time.sleep(seconds)
    if before_death:
        before_death()
    pg.stop(site.main)
    died = time.monotonic()
    writer.join(5)
    return writer, died


def archive_only(base):
    site = Site(base, "archive", ["archive_timeout=5"])
    site.base_backup(site.second)
    writer, died = write_then_die(site, 13)
    begin = time.monotonic()
    ok = site.recover("recovery_target_timeline='latest'")
    print(f"1. nightly copy + log archive at least every 5 s: {lost(writer, SECOND, died) if ok else 'DID NOT START'}; restored in {time.monotonic() - begin:.1f} s")
    site.close()


def async_standby(base):
    site = Site(base, "async")
    site.standby()
    writer, died = write_then_die(site, 4)
    pg.run(pg.BIN / "pg_ctl", "-D", site.second, "promote")
    print(f"2. second server, asynchronous, link works: {lost(writer, SECOND, died)}")
    # The old server comes back while the new one is already working.
    pg.start(site.main, MAIN)
    for port in (MAIN, SECOND):
        pg.connect(port).execute("INSERT INTO sale(id) VALUES (1000000)")
    print("   old server started again without a safeguard: both servers accepted sale 1000000")
    site.close()

    site = Site(base, "async_cut")
    site.standby()
    writer, died = write_then_die(site, 2, lambda: (pg.stop(site.second, "fast"), time.sleep(3)))
    pg.start(site.second, SECOND)
    pg.run(pg.BIN / "pg_ctl", "-D", site.second, "promote")
    print(f"3. second server, asynchronous, link lost 3 s earlier: {lost(writer, SECOND, died)}")
    site.close()


def sync_standby(base):
    site = Site(base, "sync")
    site.standby()
    site.con.execute("ALTER SYSTEM SET synchronous_standby_names='*'")
    site.con.execute("SELECT pg_reload_conf()")
    time.sleep(0.5)
    state = site.con.execute("SELECT sync_state FROM pg_stat_replication").fetchone()[0]
    writer, died = write_then_die(site, 4)
    pg.run(pg.BIN / "pg_ctl", "-D", site.second, "promote")
    print(f"4. second server, synchronous (server reported '{state}'): {lost(writer, SECOND, died)}")
    site.close()

    site = Site(base, "sync_alone")
    site.standby()
    site.con.execute("ALTER SYSTEM SET synchronous_standby_names='*'")
    site.con.execute("SELECT pg_reload_conf()")
    time.sleep(0.5)
    pg.stop(site.second, "fast")
    con = pg.connect(MAIN)
    threading.Timer(5, con.cancel).start()
    begin = time.monotonic()
    notices = []
    con.add_notice_handler(lambda n: notices.append(n.message_primary))
    con.execute("INSERT INTO sale(id) VALUES (1)")
    print(f"5. synchronous, the SECOND server fails: one save waited {time.monotonic() - begin:.1f} s, until we cancelled the wait ({notices[0] if notices else 'no message'})")
    site.close()


def mistakes_and_damage(base):
    site = Site(base, "pitr", ["archive_timeout=60"])
    good = site.base / "good"
    site.con.execute("CREATE TABLE earlier AS SELECT g AS id, repeat('x', 100) AS text FROM generate_series(1, 5000) g")
    file = site.con.execute("SELECT pg_relation_filepath('earlier')").fetchone()[0]
    site.base_backup(good)
    for n in range(1, 1001):
        site.con.execute("INSERT INTO sale(id) VALUES (%s)", (n,))
    moment = site.con.execute("SELECT clock_timestamp()::text").fetchone()[0]
    time.sleep(0.2)
    site.con.execute("DELETE FROM sale")
    site.con.execute("SELECT pg_switch_wal()")
    logs = []
    for n in range(2001, 2004):  # three more archived log files
        site.con.execute("INSERT INTO sale(id) VALUES (%s)", (n,))
        logs.append(site.con.execute("SELECT pg_walfile_name(pg_current_wal_lsn())").fetchone()[0])
        site.con.execute("SELECT pg_switch_wal()")
    site.con.execute("SELECT pg_create_restore_point('daily-mark')")
    logs.append(site.con.execute("SELECT pg_walfile_name(pg_current_wal_lsn())").fetchone()[0])
    site.con.execute("SELECT pg_switch_wal()")
    pg.wait_for(lambda: (site.base / "wal" / logs[-1]).exists())
    pg.stop(site.main)

    def again(*lines):
        pg.stop(site.second)
        shutil.rmtree(site.second, ignore_errors=True)
        pg.run("cp", "-a", good, site.second)
        return site.recover(*lines)

    def rows():
        return pg.connect(SECOND).execute("SELECT count(*) FILTER (WHERE id<=1000), count(*) FILTER (WHERE id>2000) FROM sale").fetchone()

    again(f"recovery_target_time='{moment}'", "recovery_target_action='promote'")
    print(f"6. everything deleted by mistake, return to the moment before: {rows()[0]} of 1000 rows are back")
    mark = ("recovery_target_name='daily-mark'", "recovery_target_action='promote'")
    again(*mark)
    print(f"   archive complete, recovery told to reach the mark 'daily-mark': server started, {rows()[1]} of 3 later rows present")
    again()
    print(f"7. archive complete: {rows()[1]} of 3 later rows present")
    (site.base / "wal" / logs[1]).rename(site.base / "wal" / "hidden")
    ok = again()
    print(f"8. ONE log file missing from the archive: server {'STARTED normally' if ok else 'refused to start'}, {rows()[1] if ok else '-'} of 3 later rows present")
    ok = again(*mark)
    reason = [l.split("FATAL:")[1].strip() for l in Path(f"{site.second}.log").read_text().splitlines() if "FATAL:" in l and "target" in l]
    print(f"9. the same file missing, recovery told to reach the mark: server {'started' if ok else 'refused to start'} ({reason[-1] if reason else 'no reason found'})")
    names = sorted(p.name for p in (site.base / "wal").iterdir() if len(p.name) == 24)
    gaps = [b for a, b in zip(names, names[1:]) if int(b[16:], 16) != int(a[16:], 16) + 1]
    print(f"   a look at the names of the archived files: {'GAP FOUND before ' + gaps[0][-4:] if gaps else 'no gap'}")

    pg.stop(site.second)
    print("10. check of the copy, untouched:", pg.run(pg.BIN / "pg_verifybackup", good, check=False).stdout.strip())
    victim = good / file
    raw = bytearray(victim.read_bytes())
    raw[len(raw) // 2] ^= 1
    victim.write_bytes(raw)
    result = pg.run(pg.BIN / "pg_verifybackup", good, check=False)
    print(f"11. one bit changed in the copy: pg_verifybackup {'reports it' if result.returncode else 'DOES NOT NOTICE'}; "
          f"server {'STARTS anyway' if again() else 'refuses to start'}")
    try:
        pg.connect(SECOND).execute("SELECT count(text) FROM earlier").fetchone()
        print("    reading the damaged table: NO ERROR")
    except psycopg.Error as error:
        print("    reading the damaged table:", str(error).splitlines()[0])
    site.close()


def main():
    base = tempfile.mkdtemp(prefix="loss")
    shutil.chown(base, pg.SYSTEM_USER)
    try:
        print(pg.run(pg.BIN / "postgres", "--version").stdout.strip())
        for part in (archive_only, async_standby, sync_standby, mistakes_and_damage):
            part(base)
    finally:
        for port_folder in Path(base).glob("*/*/postmaster.pid"):
            pg.stop(port_folder.parent)
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
