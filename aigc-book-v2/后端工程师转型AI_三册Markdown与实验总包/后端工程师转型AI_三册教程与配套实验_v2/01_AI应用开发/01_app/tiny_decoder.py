"""One decoder block with hand-picked weights. No training or external model."""
from math import exp, log, sqrt

VOCAB = ("t8", "归档日", "昨天", "未知", "上周", "<end>")
E = [[2, 0, 0, 0], [0, 1, 0, 0], [0, 0, 2, 0],
     [0, -1, 0, 2], [1, 1, 1, 1], [-1, 0, 1, 0]]
POSITIONS = [[0, 0, 0, 0], [0, 1, 0, 0]]
# Row vectors multiply on the right. The first two columns are head A.
a, b = sqrt(2) / 2, log(3) / 2
WQ = [[0, 0, 0, 0], [a, 0, a, 0], [0, 0, 0, 0], [0, 0, 0, 0]]
WK = [[0, 0, b, 0], [b, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]]
WV = [[.5, 0, .5, 0], [0, .5, 0, .5], [0, 0, 0, 0], [0, 0, 0, .5]]
WO = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
W1 = [[-1, 1], [0, 0], [1, -1], [0, 0]]
W2 = [[0, 0, 0, 1], [0, 0, 1, 0]]
OUT = [[0, 0, 1, 0, 0, 0], [0, 0, 1, 0, 0, 0],
       [0, 0, 0, 1, 0, 0], [0, 0, 0, 1, 0, 0]]


def dot(x, y):
    return sum(a * b for a, b in zip(x, y, strict=True))


def project(x, matrix):
    return [dot(x, col) for col in zip(*matrix, strict=True)]


def add(x, y):
    return [a + b for a, b in zip(x, y, strict=True)]


def norm(x):
    scale = sqrt(dot(x, x) / len(x) + 1e-8)
    return [v / scale for v in x]


def softmax(logits):
    top = max(logits)
    weights = [exp(v - top) for v in logits]
    total = sum(weights)
    return [w / total for w in weights]


def block(tokens, causal=True):
    if not 1 <= len(tokens) <= len(POSITIONS):
        raise ValueError("This demonstration has one or two input positions.")
    xs = [add(E[VOCAB.index(t)], POSITIONS[i]) for i, t in enumerate(tokens)]
    h = [norm(x) for x in xs]
    q, k, v = [[project(row, matrix) for row in h] for matrix in (WQ, WK, WV)]
    rows = []
    for i, x in enumerate(xs):
        joined, heads = [], []
        end = i + 1 if causal else len(xs)
        for start in (0, 2):
            sl = slice(start, start + 2)
            scores = [dot(q[i][sl], key[sl]) / sqrt(2) for key in k[:end]]
            weights = softmax(scores)
            heads.append(weights)
            joined.extend(project(weights, [val[sl] for val in v[:end]]))
        u = add(x, project(joined, WO))
        hidden = [max(0, r) for r in project(norm(u), W1)]
        out = add(u, project(hidden, W2))
        logits = project(norm(out), OUT)
        rows.append(dict(head_a=heads[0], head_b=heads[1], joined=joined,
                         u=u, hidden=hidden, out=out, logits=logits, p=softmax(logits)))
    return rows


if __name__ == "__main__":
    prompt = ["t8", "归档日"]
    trace = block(prompt)
    print("vocab", *VOCAB)
    for key, values in trace[-1].items():
        print(key, " ".join(f"{v:.4f}" for v in values))
    for mask in (True, False):
        first = block(prompt, causal=mask)[0]["p"]
        other = block(["t8", "未知"], causal=mask)[0]["p"]
        print(f"causal={mask} first_row_max_change={max(abs(x-y) for x,y in zip(first, other)):.4f}")
    print("T=0.5", " ".join(f"{p:.4f}" for p in softmax([4, 2, 0])))
