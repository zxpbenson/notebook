"""Two worker connections, one durable task. Logical seconds, deterministic interleaving."""
import sqlite3
from contextlib import closing
from tempfile import TemporaryDirectory
from pathlib import Path

def claim(db,now,ttl):
    if type(ttl) is not int or ttl<=0:
        raise ValueError("ttl")
    with db:
        changed = db.execute("""UPDATE tasks SET phase='running', epoch=epoch+1, until_s=?
                      WHERE id=1 AND (phase='queued' OR (phase='running' AND until_s<=?))""",
                      (now+ttl,now)).rowcount
        if not changed:
            return None
        return db.execute("SELECT epoch FROM tasks WHERE id=1").fetchone()[0]

def finish(db,token,now,summary,guarded=True):
    # The unguarded branch is an intentional counterexample for this local table.
    with db:
        if not guarded:
            return db.execute("UPDATE tasks SET phase='done', summary=? WHERE id=1",
                              (summary,)).rowcount
        return db.execute("""UPDATE tasks SET phase='done',summary=?
                             WHERE id=1 AND phase='running' AND epoch=? AND until_s>?""",
                          (summary,token,now)).rowcount

def trial(guarded=True,cancel=False):
    with TemporaryDirectory() as folder:
        path = Path(folder)/"task.db"
        with closing(sqlite3.connect(path)) as a, closing(sqlite3.connect(path)) as b:
            with a:
                a.execute("""CREATE TABLE tasks(id INTEGER PRIMARY KEY, phase TEXT, epoch INTEGER,
                             until_s INTEGER, summary TEXT)""")
                a.execute("INSERT INTO tasks VALUES(1,'queued',0,NULL,NULL)")
            first = claim(a,0,5)
            early = claim(b,4,5)
            second = claim(b,5,5)
            if cancel:
                with b:
                    b.execute("UPDATE tasks SET phase='cancelled' WHERE id=1 AND phase='running'")
            fresh=finish(b,second,6,"B",guarded)
            late=finish(a,first,7,"A",guarded)
            result=a.execute("SELECT phase,epoch,summary FROM tasks WHERE id=1").fetchone()
            return (first,early,second),(fresh,late),result

if __name__=="__main__":
    print("unguarded",trial(False))
    print("guarded",trial())
    print("cancelled",trial(cancel=True))

