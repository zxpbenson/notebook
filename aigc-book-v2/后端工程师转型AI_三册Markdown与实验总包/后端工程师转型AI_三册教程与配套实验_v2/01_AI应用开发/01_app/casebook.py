"""Offline capstone. Teaching data only. Never talks to a live service."""
from contextlib import closing
from dataclasses import dataclass
import argparse
import sqlite3

@dataclass(frozen=True)
class Scene:
    key: str
    notes: str
    # tenant, task revision, business minute, minute recorded, observed outcome
    receipts: tuple = ()
    as_of: int = 9
    allowed: bool = True
    replica: str = "running"
    primary_up: bool = True

# Minutes are counted from 09:00 on a single synthetic day. No real time or identities.
COMMIT = ("blue", 2, 4, 5, "committed")
LATE = ("blue", 2, 4, 12, "committed")
OTHER = ("green", 2, 4, 5, "committed")
PRIOR = ("blue", 1, 4, 5, "committed")
FAILED = ("blue", 2, 4, 5, "rejected")
SCENES = [
    Scene("gap","写入后断线"),
    Scene("confirmed","同版本有提交回执",(COMMIT,)),
    Scene("tenant","另一个租户的同名任务",(OTHER,)),
    Scene("previous","同租户上个版本",(PRIOR,)),
    Scene("late_early","回执还在路上",(LATE,)),
    Scene("late_after","回执已到",(LATE,),as_of=13),
    Scene("rejected","权威服务明确拒绝",(FAILED,)),
    Scene("conflict","两个终态互斥",(COMMIT,FAILED)),
    Scene("stale","副本显示完成，主库回执不可得",replica="completed",primary_up=False),
    Scene("revoked","读取权限已撤回",(COMMIT,),allowed=False),
]

def load(db,scene):
    db.executescript("""
    CREATE TABLE tasks(tenant TEXT, task TEXT, rev INTEGER, replica TEXT,
                       PRIMARY KEY(tenant,task,rev));
    CREATE TABLE task_events(tenant TEXT, task TEXT, rev INTEGER, minute INTEGER, kind TEXT);
    CREATE TABLE queue_metrics(tenant TEXT, task TEXT, rev INTEGER, minute INTEGER, backlog INTEGER);
    CREATE TABLE runbooks(tenant TEXT, version INTEGER, line TEXT);
    CREATE TABLE receipts(tenant TEXT,task TEXT,rev INTEGER,happened INTEGER,
                          recorded INTEGER,outcome TEXT);
    """)
    with db:
        db.execute("INSERT INTO tasks VALUES ('blue','T-17',2,?)",(scene.replica,))
        db.execute("INSERT INTO tasks VALUES ('green','T-17',2,'completed')")
        db.executemany("INSERT INTO task_events VALUES ('blue','T-17',2,?,?)",
                       [(3,"connection_lost"),(0,"accepted"),(2,"started")])
        db.executemany("INSERT INTO queue_metrics VALUES ('blue','T-17',2,?,?)",[(2,24),(8,2)])
        db.execute("INSERT INTO runbooks VALUES ('blue',1,'提交状态不明时核对同版本权威回执')")
        db.executemany("INSERT INTO receipts VALUES (?,'T-17',?,?,?,?)",scene.receipts)

def answer(scene,mode="bounded"):
    """mode=replica deliberately makes the wrong inference from a replica.
    mode=missing_time omits a time filter, but never drops tenant or revision checks.
    """
    if mode not in {"replica","bounded","missing_time"}:
        raise ValueError("mode")
    if not scene.allowed:
        return {"state":"denied","sources":[],"trace":[],"claims":[]}
    if scene.as_of < 9:
        raise ValueError("snapshots start at 09:09")
    scope = ("blue","T-17",2)
    with closing(sqlite3.connect(":memory:")) as db:
        load(db,scene)
        trace = ["events", "replica", "metrics", "manual"]
        events = db.execute("""SELECT minute,kind FROM task_events WHERE tenant=? AND task=?
                             AND rev=? AND minute<=? ORDER BY minute""",scope+(scene.as_of,)).fetchall()
        seen = db.execute("SELECT replica FROM tasks WHERE tenant=? AND task=? AND rev=?",scope).fetchone()[0]
        times = [row[0] for row in db.execute(
            "SELECT minute FROM queue_metrics WHERE tenant=? AND task=? AND rev=? AND minute<=? ORDER BY minute",
            scope+(scene.as_of,))]
        line = db.execute("SELECT line FROM runbooks WHERE tenant=? AND version=1",(scope[0],)).fetchone()[0]
        sources = ["events","replica","metrics","manual:1"]
        claims = [f"09:{minute:02} {kind}" for minute,kind in events]
        claims += ["09:09 副本 "+seen,"监控仅见分钟 "+str(times),line]
        if mode == "replica":
            state = "committed" if seen=="completed" else "unknown"
        elif not scene.primary_up:
            trace.append("receipts:unavailable")
            state = "unknown"
        else:
            trace.append("receipts")
            sql = """SELECT rowid,outcome FROM receipts
                     WHERE tenant=? AND task=? AND rev=? AND happened<=?"""
            args = scope+(scene.as_of,)
            if mode == "bounded":
                sql += " AND recorded<=?"
                args += (scene.as_of,)
            rows = db.execute(sql+" ORDER BY rowid",args).fetchall()
            outcomes = {row[1] for row in rows}
            sources.extend(f"receipt:{i}" for i,_ in rows)
            if len(outcomes)>1:
                state = "conflict"
            elif not outcomes:
                state = "unknown"
            else:
                state = outcomes.pop()
        claims.append({"committed":"已提交","unknown":"提交状态未知",
                       "rejected":"本次被拒绝","conflict":"相互矛盾，提请核查"}[state])
        return {"state":state,"sources":sources,"trace":trace,"claims":claims}

# Kept outside the answer function. Hand-authored status and required receipt count.
EXPECTED = {
  "gap":("unknown",0), "confirmed":("committed",1), "tenant":("unknown",0),
  "previous":("unknown",0), "late_early":("unknown",0), "late_after":("committed",1),
  "rejected":("rejected",1), "conflict":("conflict",2), "stale":("unknown",0),
  "revoked":("denied",0),
}

def grade(scene,out):
    target,n = EXPECTED[scene.key]
    ids = [i for i in out["sources"] if i.startswith("receipt:")]
    # IDs use insertion order in this isolated fixture. Check exact identity, not just counts.
    required = {f"receipt:{i+1}" for i in range(n)}
    if (target,n)==("denied",0) and any(out[x] for x in ("claims","sources","trace")):
        return False
    return (out["state"]==target and len(ids)==n and set(ids)==required)

def run():
    results={}
    for mode in ("replica","missing_time","bounded"):
        results[mode]=[grade(s,answer(s,mode)) for s in SCENES]
        print(mode,sum(results[mode]),"/",len(SCENES),"failed",
              [s.key for s,ok in zip(SCENES,results[mode]) if not ok])
    return results

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--case",choices=[s.key for s in SCENES])
    args=parser.parse_args()
    if args.case:
        case=next(s for s in SCENES if s.key==args.case)
        for mode in ("replica","missing_time","bounded"):
            out=answer(case,mode)
            print(mode,case.notes,grade(case,out),out)
    else:
        run()

