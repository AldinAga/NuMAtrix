"""Who can change the audit trail, what a hash chain shows, and what the chain costs.

    PGBIN=/path/to/postgresql18/bin python audit_check.py
"""
import hashlib
import json
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

import psycopg

import pg

PORT = 54411
SCHEMA = """
CREATE ROLE erp_owner NOLOGIN; CREATE ROLE erp_app LOGIN; CREATE ROLE erp_sealer LOGIN;
CREATE SCHEMA erp AUTHORIZATION erp_owner; SET ROLE erp_owner;
CREATE TABLE erp.document(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, total numeric(18,2), posted boolean NOT NULL DEFAULT false);
CREATE TABLE erp.audit(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, tx xid8 NOT NULL DEFAULT pg_current_xact_id(), at timestamptz NOT NULL DEFAULT clock_timestamp(),
  who text NOT NULL, action text NOT NULL, document bigint, old_value text, new_value text);
CREATE TABLE erp.seal(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, from_tx xid8, to_tx xid8, rows_count bigint, digest text NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TABLE erp.chain_head(one int PRIMARY KEY, digest text); INSERT INTO erp.chain_head VALUES (1, '');
CREATE FUNCTION erp.keep_posted() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN IF OLD.posted THEN RAISE EXCEPTION 'posted document cannot be changed'; END IF; RETURN COALESCE(NEW, OLD); END $$;
CREATE TRIGGER keep_posted BEFORE UPDATE OR DELETE ON erp.document FOR EACH ROW EXECUTE FUNCTION erp.keep_posted();
GRANT USAGE ON SCHEMA erp TO erp_app, erp_sealer;
GRANT SELECT, INSERT, UPDATE, DELETE ON erp.document TO erp_app;
GRANT INSERT (who, action, document, old_value, new_value) ON erp.audit TO erp_app;
CREATE FUNCTION erp.posting_has_audit() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
BEGIN
  IF NEW.posted AND NOT EXISTS (SELECT 1 FROM erp.audit a WHERE a.document = NEW.id AND a.tx = pg_current_xact_id()) THEN
    RAISE EXCEPTION 'posting without an audit row'; END IF;
  RETURN NULL; END $$;
CREATE CONSTRAINT TRIGGER posting_has_audit AFTER INSERT OR UPDATE ON erp.document DEFERRABLE INITIALLY DEFERRED
  FOR EACH ROW EXECUTE FUNCTION erp.posting_has_audit();
CREATE INDEX ON erp.audit(document); CREATE INDEX ON erp.audit(tx);
GRANT SELECT, UPDATE ON erp.chain_head TO erp_app;
GRANT SELECT ON erp.audit TO erp_sealer; GRANT SELECT, INSERT ON erp.seal TO erp_sealer;
"""
ROW = "jsonb_build_array(id, tx::text, extract(epoch from at)::text, who, action, document, old_value, new_value)::text"


def add(con, who, action, document, old, new):
    con.execute("INSERT INTO erp.audit(who, action, document, old_value, new_value) VALUES (%s,%s,%s,%s,%s)",
                (who, action, document, old, new))


def digest_of(con, number, start, end, previous):
    """Seal number, borders, previous seal, and the rows of the transactions start <= tx < end in a fixed order."""
    rows = [text for (text,) in con.execute(
        f"SELECT {ROW} FROM erp.audit WHERE tx >= %s::xid8 AND tx < %s::xid8 ORDER BY tx, id", (start, end))]
    text = json.dumps([number, start, end, previous, len(rows), rows])
    return hashlib.sha256(text.encode()).hexdigest(), len(rows)


def seal(con, careful=True):
    """Careful: stop before the oldest transaction that is still open. Careless: take everything visible.

    An empty block is sealed too, so silence is never mistaken for a quiet period."""
    number, start, previous = con.execute("SELECT id, to_tx::text, digest FROM erp.seal ORDER BY id DESC LIMIT 1").fetchone() or (0, "0", "")
    edge = "pg_snapshot_xmin" if careful else "pg_snapshot_xmax"
    end = con.execute(f"SELECT {edge}(pg_current_snapshot())::text").fetchone()[0]
    digest, n = digest_of(con, number + 1, start, end, previous)
    con.execute("INSERT INTO erp.seal(id, from_tx, to_tx, rows_count, digest) OVERRIDING SYSTEM VALUE VALUES (%s,%s::xid8,%s::xid8,%s,%s)",
                (number + 1, start, end, n, digest))
    return number + 1, (start, end, n, digest)


def verify(con, outside):
    """`outside` = seals kept in another place, as {number: (from, to, rows, digest)}."""
    problems, number, start, previous, seen = [], 0, "0", "", {}
    for this, first, last, rows, digest in con.execute("SELECT id, from_tx::text, to_tx::text, rows_count, digest FROM erp.seal ORDER BY id").fetchall():
        seen[this] = (first, last, rows, digest)
        if this != number + 1 or first != start:
            problems.append(f"seal {this} does not continue the previous one")
        if digest_of(con, this, first, last, previous) != (digest, rows):
            problems.append(f"seal {this} does not match its rows")
        number, start, previous = this, last, digest
    problems += [f"seal {n} differs from the copy kept outside" for n, d in outside.items() if seen.get(n) != d]
    return problems


def attempt(con, sql):
    try:
        con.execute(sql)
        return "ALLOWED"
    except psycopg.Error as error:
        return "refused: " + str(error).splitlines()[0]


def rewrite_seals(con):
    previous = ""
    for number, first, last in con.execute("SELECT id, from_tx::text, to_tx::text FROM erp.seal ORDER BY id").fetchall():
        previous, n = digest_of(con, number, first, last, previous)
        con.execute("UPDATE erp.seal SET digest=%s, rows_count=%s WHERE id=%s", (previous, n, number))


def throughput(mode, workers=8, seconds=3):
    """Each transaction saves a document and one audit row. In the chain modes the row is also linked to the
    previous one, which needs a lock: taken before the rest of the posting (early) or as the last step (late)."""
    counts = [0] * workers
    end = time.monotonic() + seconds

    def link(con, doc):
        head = con.execute("SELECT digest FROM erp.chain_head WHERE one=1 FOR UPDATE").fetchone()[0]
        con.execute("UPDATE erp.chain_head SET digest=%s", (hashlib.sha256(f"{head}{doc}".encode()).hexdigest(),))

    def work(i):
        con = pg.connect(PORT, "erp_app")
        while time.monotonic() < end:
            with con.transaction():
                doc = con.execute("INSERT INTO erp.document(total) VALUES (1) RETURNING id").fetchone()[0]
                if mode == "early":
                    link(con, doc)
                if mode != "none":
                    add(con, "u", "create", doc, None, "1.00")
                con.execute("SELECT pg_sleep(0.005)")  # the rest of a posting: stock, ledger, checks
                if mode == "late":
                    link(con, doc)
            counts[i] += 1
        con.close()
    threads = [threading.Thread(target=work, args=(i,)) for i in range(workers)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    return sum(counts) / seconds


def main():
    base = Path(tempfile.mkdtemp(prefix="audit"))
    shutil.chown(base, pg.SYSTEM_USER)
    data = base / "db"
    try:
        pg.init(data)
        pg.start(data, PORT)
        admin = pg.connect(PORT)
        print(admin.execute("SELECT version()").fetchone()[0].split(" on ")[0])
        admin.execute(SCHEMA)
        admin.execute("RESET ROLE")
        app, sealer = pg.connect(PORT, "erp_app"), pg.connect(PORT, "erp_sealer")

        print("\nA. The account of the application")
        app.execute("INSERT INTO erp.document(total) VALUES (100), (200)")
        with app.transaction():
            app.execute("UPDATE erp.document SET posted = true WHERE id = 1")
            add(app, "ana", "post", 1, "draft", "posted")
        for i in range(6):
            add(app, "ana", "change", 1, str(i), str(i + 1))
        for label, sql in {
            "change an audit row": "UPDATE erp.audit SET who='x'", "delete an audit row": "DELETE FROM erp.audit",
            "empty the audit table": "TRUNCATE erp.audit", "read the audit table": "SELECT * FROM erp.audit",
            "change a posted document": "UPDATE erp.document SET total=1 WHERE id=1",
            "delete a posted document": "DELETE FROM erp.document WHERE id=1",
            "switch off the protection": "ALTER TABLE erp.document DISABLE TRIGGER keep_posted",
            "post a document without an audit row": "UPDATE erp.document SET posted=true WHERE id=2",
            "backdate an audit row": "INSERT INTO erp.audit(who, action, at) VALUES ('x','y','2020-01-01')",
            "choose the transaction number of an audit row": "INSERT INTO erp.audit(who, action, tx) VALUES ('x','y','999999999')",
            "write another person's name into a new audit row": "INSERT INTO erp.audit(who, action) VALUES ('director','approve')",
            "change a draft": "UPDATE erp.document SET total=1 WHERE id=2",
        }.items():
            print(f"  {label}: {attempt(app, sql)}")

        print("\nB. The database administrator, who can switch everything off")
        outside = dict([seal(sealer)])
        for i in range(4):
            add(app, "ana", "change", 1, str(i), str(i + 1))
        outside.update([seal(sealer)])
        print("  untouched:", verify(admin, outside) or "no problem found")

        def tamper(label, *steps):
            admin.execute("CREATE TABLE erp.a2 AS TABLE erp.audit; CREATE TABLE erp.s2 AS TABLE erp.seal")
            for step in steps:
                step() if callable(step) else admin.execute(step)
            print(f"  {label}: seals only in the database: {verify(admin, {}) or 'NOT NOTICED'}; "
                  f"with a copy outside: {verify(admin, outside) or 'NOT NOTICED'}")
            admin.execute("DELETE FROM erp.audit; DELETE FROM erp.seal;"
                          "INSERT INTO erp.audit OVERRIDING SYSTEM VALUE TABLE erp.a2; INSERT INTO erp.seal OVERRIDING SYSTEM VALUE TABLE erp.s2;"
                          "DROP TABLE erp.a2; DROP TABLE erp.s2")
        tamper("one row changed", "UPDATE erp.audit SET who='someone' WHERE id=3")
        tamper("text moved from one field to the next", "UPDATE erp.audit SET old_value=old_value||'|'||new_value, new_value='' WHERE id=3")
        tamper("one row deleted", "DELETE FROM erp.audit WHERE id=3")
        tamper("last block and its seal deleted", "DELETE FROM erp.audit WHERE tx >= (SELECT from_tx FROM erp.seal WHERE id=2)", "DELETE FROM erp.seal WHERE id=2")
        tamper("row changed and all seals recalculated", "UPDATE erp.audit SET who='someone' WHERE id=3", lambda: rewrite_seals(admin))
        tamper("border of a seal moved and an invented row put into the gap",
               "UPDATE erp.seal SET from_tx=(to_tx::text::bigint - 1)::text::xid8 WHERE id=2",
               "INSERT INTO erp.audit(tx, who, action) SELECT (to_tx::text::bigint)::text::xid8, 'boss', 'approve' FROM erp.seal WHERE id=1")
        add(app, "ana", "change", 1, "8", "9")
        tamper("newest row, not sealed yet, deleted", "DELETE FROM erp.audit WHERE id=(SELECT max(id) FROM erp.audit)")

        print("\nC. A row that is written early and committed late (a trap for the sealer)")
        for careful in (False, True):
            slow = pg.connect(PORT, "erp_app")
            slow.autocommit = False
            add(slow, "slow", "change", 1, "a", "b")
            add(app, "fast", "change", 1, "c", "d")
            copy = dict([seal(sealer, careful)])
            slow.commit()
            slow.close()
            copy.update([seal(sealer, careful)])
            sealed = admin.execute("SELECT sum(rows_count) FROM erp.seal").fetchone()[0]
            total = admin.execute("SELECT count(*) FROM erp.audit").fetchone()[0]
            print(f"  {'careful' if careful else 'careless'} sealer: {verify(admin, copy) or 'no problem found'}; {sealed} of {total} rows sealed")
            if not careful:
                admin.execute("DELETE FROM erp.seal")
        slow = pg.connect(PORT, "erp_app")
        slow.autocommit = False
        add(slow, "slow", "change", 1, "a", "b")
        for i in range(3):
            add(app, "ana", "change", 1, str(i), "x")
            seal(sealer)
        behind = admin.execute("SELECT count(*) FROM erp.audit WHERE tx >= (SELECT max(to_tx::text::bigint)::text::xid8 FROM erp.seal)").fetchone()[0]
        print(f"  one forgotten open transaction: after 3 more seals {behind} finished rows are still unsealed")
        slow.rollback()

        print("\nD. Postings per second, 8 at once, each holding its transaction about 5 ms longer")
        for mode, label in (("none", "no audit"), ("row", "audit row in the same transaction"),
                            ("early", "linked to the previous row, lock taken early"), ("late", "linked to the previous row as the last step")):
            runs = [throughput(mode) for _ in range(3)]
            print(f"  {label}: {sorted(runs)[1]:.0f} (runs: {', '.join(f'{r:.0f}' for r in runs)})")
    finally:
        pg.stop(data)
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
