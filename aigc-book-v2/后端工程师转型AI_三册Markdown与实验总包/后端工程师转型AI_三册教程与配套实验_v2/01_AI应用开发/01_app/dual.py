"""Two mean encoders, full-corpus contrastive loss, explicit gradients, no dependencies."""
import math
import random
from collections import Counter

# Space-separated tokens avoid introducing a segmentation library.
DOC = {
    "r": "退货 申请 期限",
    "p": "退款 入账 进度",
    "s": "物流 包裹 进度",
    "i": "发票 抬头 修改",
}
TRAIN = [
    ("能 退吗", "r"), ("几天 内 退吗", "r"), ("能 退货 吗", "r"),
    ("钱 到了 吗", "p"), ("钱 哪天 回来", "p"), ("款 到了 吗", "p"),
    ("货 到了 吗", "s"), ("快递 哪天 到", "s"), ("包裹 到了 吗", "s"),
    ("改 公司 名", "i"), ("改 发票 名", "i"), ("更改 抬头", "i"),
]
DEV = [("钱 到", "p"), ("货 哪天 到了", "s"), ("改 名", "i"),
       ("几天 退吗", "r"), ("余额 何时 返还", "p"), ("改 退款 进度", None)]
D = 5

def table(sentences, rng):
    vocab = sorted({word for s in sentences for word in s.split()})
    return {t:[rng.uniform(-.2,.2) for _ in range(D)] for t in vocab}

def init(seed=19):
    rng = random.Random(seed)
    return table([s for s,_ in TRAIN], rng), table(DOC.values(), rng)

def encode(vec, text):
    tokens = [t for t in text.split() if t in vec]
    if not tokens:
        return None
    return [sum(vec[t][j] for t in tokens)/len(tokens) for j in range(D)]

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def index(d):
    return {k:encode(d,s) for k,s in DOC.items()}

def ranked(q, idx, text):
    v = encode(q,text)
    if v is None:
        return []
    return sorted(((k, dot(v,x)) for k,x in idx.items()),key=lambda pair:(-pair[1],pair[0]))

def step(q,d,text,gold,lr):
    u, vs = encode(q,text), index(d)
    if u is None or gold not in vs:
        raise ValueError("missing training pair")
    logits = {k:dot(u,v) for k,v in vs.items()}
    m = max(logits.values())
    weights = {k:math.exp(s-m) for k,s in logits.items()}
    z = sum(weights.values())
    g = {k:weights[k]/z - int(k==gold) for k in vs}
    # All gradients below use the same pre-update u and vs.
    grad_u = [sum(g[k]*vs[k][j] for k in vs) for j in range(D)]
    def apply(tab,s,grad):
        tokens = [t for t in s.split() if t in tab]
        for t,n in Counter(tokens).items():
            for j in range(D):
                tab[t][j] -= lr*n*grad[j]/len(tokens)
    apply(q,text,grad_u)
    for k in vs:
        apply(d,DOC[k],[g[k]*x for x in u])
    return m+math.log(z)-logits[gold]

def fit(epochs=60, lr=.35):
    q,d = init()
    old = index(d)
    for _ in range(epochs):
        for text,gold in TRAIN:
            step(q,d,text,gold,lr)
    return q,d,old

def report(title,q,idx):
    hits = count = 0
    for text,gold in DEV:
        rows = ranked(q,idx,text)
        pred = rows[0][0] if rows else "-"
        if gold is not None:
            count += 1
            hits += int(pred==gold)
        print(text, "->", pred, "gold", gold, [(k,round(s,3)) for k,s in rows[:2]])
    print(title, hits, "/",count)

if __name__ == "__main__":
    base,base_d = init()
    report("before",base,index(base_d))
    q,d,old = fit()
    report("aligned",q,index(d))
    report("stale",q,old)

    # Deliberately flip every coordinate of both encoders. A mixed pair is incompatible.
    neg = lambda table: {k:[-x for x in v] for k,v in table.items()}
    report("both_flipped",neg(q),index(neg(d)))
    report("query_only_flipped",neg(q),index(d))
    print("average train loss", round(sum(step(q,d,t,k,0) for t,k in TRAIN)/len(TRAIN),6))
    # A semantic trap: averaging does not retain order.
    print("same representation:",encode(q,"货 到了")==encode(q,"到了 货"))
