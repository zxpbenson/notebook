"""Crash boundaries in a teaching outbox. Two independent local SQLite files.
Models a single sender and a single device. No radio or power-loss tests.
"""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile

DEVICE = "F-17"
EVENT = "evt-104"
BODY = "VIB_HIGH at 08:15 UTC"


def setup(db, remote):
    with db:
        db.execute("CREATE TABLE state(active INTEGER NOT NULL)")
        db.execute("INSERT INTO state VALUES(0)")
        db.execute("CREATE TABLE outbox(id TEXT PRIMARY KEY, body TEXT NOT NULL, ack INTEGER)")
    with remote:
        remote.execute("""CREATE TABLE received(device TEXT, id TEXT, body TEXT,
                          PRIMARY KEY(device, id))""")


def issue(db, fault):
    with db:
        db.execute("INSERT INTO outbox VALUES(?,?,0)", (EVENT,BODY))
        if fault:
            raise InterruptedError("before local commit")
        db.execute("UPDATE state SET active=1")


def deliver(remote, key, body):
    with remote:
        remote.execute("""INSERT INTO received VALUES(?,?,?)
                          ON CONFLICT(device,id) DO NOTHING""",(DEVICE,key,body))
        old = remote.execute("SELECT body FROM received WHERE device=? AND id=?",
                             (DEVICE,key)).fetchone()
        if old != (body,):
            raise ValueError("event ID reused with conflicting payload")


def send(db, remote, lose_ack=False):
    rows = db.execute("SELECT id,body FROM outbox WHERE ack=0").fetchall()
    for key, body in rows:
        deliver(remote,key,body)
        if lose_ack:
            raise InterruptedError("after server commit")
        with db:
            db.execute("UPDATE outbox SET ack=1 WHERE id=?", (key,))
    return len(rows)


def observe(db, remote):
    return (db.execute("SELECT active FROM state").fetchone()[0],
            db.execute("SELECT count(*) FROM outbox WHERE ack=0").fetchone()[0],
            remote.execute("SELECT count(*) FROM received").fetchone()[0])


def simulate():
    traces = []
    with tempfile.TemporaryDirectory() as d:
        file = Path(d)/"device.db"
        with closing(sqlite3.connect(Path(d)/"cloud.db")) as remote:
            with closing(sqlite3.connect(file)) as db:
                setup(db,remote)
                try:
                    issue(db,True)
                except InterruptedError:
                    traces.append(observe(db,remote))
                # Upstream is assumed to replay the trigger if not committed.
                issue(db,False)
                traces.append(observe(db,remote))
                try:
                    send(db,remote,True)
                except InterruptedError:
                    traces.append(observe(db,remote))
            with closing(sqlite3.connect(file)) as db:
                if send(db,remote) != 1 or send(db,remote) != 0:
                    raise AssertionError("wrong retry count")
                traces.append(observe(db,remote))
                try:
                    deliver(remote,EVENT,"different body")
                except ValueError:
                    pass
                else:
                    raise AssertionError("conflicting ID accepted")
    return traces


if __name__ == "__main__":
    for label,values in zip(("rollback","local","lost_ack","restart_retry"),simulate()):
        print(label,"active, pending, server rows",values)
    print("same ID with different payload rejected")
