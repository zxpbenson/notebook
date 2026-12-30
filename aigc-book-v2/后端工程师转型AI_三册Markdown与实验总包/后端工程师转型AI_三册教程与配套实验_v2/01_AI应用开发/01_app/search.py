"""Tiny search sandbox. Simplified BM25 and RRF, no index server required."""
import math
from collections import Counter
from app import DOCS, EVENT, ASSETS, grams

# Additional competing passages, plus one misleading but authorized historical note.
EXTRA = [
    ("n1", "north", "FX", "QUEUE_BACKLOG", True, "队列积压在旧工单中称为积压提醒，详见手册。"),
    ("n2", "north", "FX", "QUEUE_BACKLOG", True, "积压提示关联的工单归档日期见工单系统。"),
    ("n3", "north", "FX", "QUEUE_BACKLOG", True, "本术语表解释提示字段，并不定义处置方法。"),
]
def visible(tenant, event):
    family = ASSETS.get((tenant, event["queue_id"]))
    if not family or event["data_quality"] != "ok" or event["schema_version"] != 1:
        return {}
    return {i: text for i,t,f,code,on,text in DOCS + EXTRA
            if (t,f,code,on) == (tenant,family,event["code"],True)}

def rank(corpus, query, k1=1.2, b=0.75):
    if not corpus:
        return []
    rows = {i:Counter(grams(t)) for i,t in corpus.items()}
    n = len(rows)
    avg_len = sum(row.total() for row in rows.values())/n
    scores = Counter()
    for t in sorted(set(grams(query))):
        df = sum(t in row for row in rows.values())
        idf = math.log(1+(n-df+0.5)/(df+0.5))
        for i,row in rows.items():
            tf = row[t]
            if tf:
                norm = 1-b+b*row.total()/avg_len
                scores[i] += idf * tf * (1+k1)/(tf + k1*norm)
    return sorted(scores, key=lambda i: (-scores[i],i))

def rrf(lists, constant=60):
    scores = Counter()
    for ids in lists:
        for pos,i in enumerate(dict.fromkeys(ids), 1):
            scores[i] += 1/(constant+pos)
    return sorted(scores, key=lambda i: (-scores[i],i))

if __name__ == "__main__":
    corpus = visible("north", EVENT)
    q = "队列积压是什么"
    first = rank(corpus, q)
    second = rank(corpus, q + " 复核指标记录")
    print("raw:", first, "expanded:", second, "fusion:", rrf([first,second]))
    print("hypothetical parallel lists:", rrf([["n1","m2","n2"],["m2","n3","n1"]]))
    assert set(corpus)=={"m2","n1","n2","n3"}
    assert visible("south", EVENT)=={}
    assert not rank(corpus, "xyz")
    assert rrf([["n1","m2","n2"],["m2","n3","n1"]])[0]=="m2"

