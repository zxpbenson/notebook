"""Two distinct SQLite stores simulate a remote draft service and a local journal."""
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import json
from app import EVENT, draft, verify

def setup(folder):
    files = [Path(folder)/x for x in ("local.db", "remote.db")]
    local, remote = [sqlite3.connect(x) for x in files]
    local.execute("CREATE TABLE IF NOT EXISTS intents(k TEXT PRIMARY KEY, body TEXT, state TEXT, receipt INTEGER)")
    remote.execute("CREATE TABLE IF NOT EXISTS drafts(id INTEGER PRIMARY KEY, k TEXT UNIQUE, body TEXT)")
    return local, remote

def record(local, key, body):
    with local:
        local.execute("INSERT OR IGNORE INTO intents VALUES(?,?,'pending',NULL)", (key, body))
        if local.execute("SELECT body FROM intents WHERE k=?", (key,)).fetchone()[0] != body:
            raise ValueError("same key, different payload")

def reconcile(local, remote, key, lose_ack=False):
    body, state, receipt = local.execute(
        "SELECT body,state,receipt FROM intents WHERE k=?", (key,)).fetchone()
    if state == "done":
        return receipt
    # The remote service checks an authoritative key, even on concurrent retries.
    with remote:
        remote.execute("INSERT OR IGNORE INTO drafts(k,body) VALUES(?,?)", (key, body))
        receipt, old = remote.execute("SELECT id,body FROM drafts WHERE k=?", (key,)).fetchone()
        if old != body:
            raise ValueError("remote conflict")
    if lose_ack:
        raise TimeoutError("ack lost after commit")
    with local:
        local.execute("UPDATE intents SET state='done', receipt=? WHERE k=?", (receipt, key))
    return receipt

def demo():
    obj = draft(EVENT, "north", "history")
    if not verify(obj, EVENT, "north", "history"):
        raise ValueError("unverified draft")
    key = "north/evt-104/save-draft/v1"
    body = json.dumps(obj, ensure_ascii=False, sort_keys=True)
    with TemporaryDirectory() as folder:
        local, remote = setup(folder)
        try:
            record(local, key, body)
            reconcile(local, remote, key, lose_ack=True)
        except TimeoutError:
            print("after timeout:", local.execute("SELECT state FROM intents").fetchone()[0],
                  "remote rows:", remote.execute("SELECT count(*) FROM drafts").fetchone()[0])
        finally:
            local.close()
            remote.close()
        local, remote = setup(folder)
        try:
            # Same-key retry is permitted only under this remote idempotency contract.
            receipt = reconcile(local, remote, key)
            again = reconcile(local, remote, key)
            count = remote.execute("SELECT count(*) FROM drafts").fetchone()[0]
            print("after recovery:", receipt, again, "remote rows:", count)
            return receipt, again, count
        finally:
            local.close()
            remote.close()

if __name__ == "__main__":
    demo()
