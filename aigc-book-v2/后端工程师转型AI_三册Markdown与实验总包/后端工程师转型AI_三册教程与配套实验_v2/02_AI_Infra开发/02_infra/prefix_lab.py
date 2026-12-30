"""Merge exact softmax summaries and demonstrate a rectangular causal mask."""
from math import exp, isfinite
from attention_lab import full, project, attend


def summary(scores, values):
    if not scores or len(scores) != len(values) or not values[0]:
        raise ValueError('nonempty block with one value per score required')
    if not all(isfinite(s) for s in scores):
        raise ValueError('skip masked positions before forming finite blocks')
    m = max(scores)
    a = [exp(s-m) for s in scores]
    u = tuple(sum(w*x for w, x in zip(a, col, strict=True))
              for col in zip(*values, strict=True))
    return m, sum(a), u


def merge(left, right):
    m1, z1, u1 = left
    m2, z2, u2 = right
    m = max(m1, m2)
    a, b = exp(m1-m), exp(m2-m)
    return m, a*z1+b*z2, tuple(a*x+b*y for x, y in zip(u1, u2, strict=True))


def append(prefix, new, *, use_offset=True):
    """Keys of prefix and suffix in one list. Queries only for the new rows."""
    if not new:
        return []
    qkv = [project(x) for x in prefix + new]
    _, k, v = zip(*qkv)
    out = []
    for i, (q, _, _) in enumerate(qkv[len(prefix):]):
        stop = i+1+(len(prefix) if use_offset else 0)
        out.append(attend(q, k[:stop], v[:stop]))
    return out


if __name__ == '__main__':
    from math import log
    left = summary([0., 0.], [(2.,), (4.,)])
    right = summary([log(2)], [(9.,)])
    m, z, u = merge(left, right)
    print('merged', m, z, u, 'answer', u[0]/z)
    xs = [(1., 0.), (0., 1.), (1., 1.), (-1., 2.)]
    for flag in (True, False):
        result = append(xs[:2], xs[2:], use_offset=flag)
        print('use_offset', flag, result, 'matches', result == full(xs)[2:])
