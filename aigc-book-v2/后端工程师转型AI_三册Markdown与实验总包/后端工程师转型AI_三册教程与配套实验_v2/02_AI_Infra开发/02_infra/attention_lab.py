"""Causal self-attention for one head, no learned weights. Run with CPython >=3.10."""
from math import exp, sqrt, isclose


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def project(x):
    # Three fixed matrices implement Wq=I, Wk=diag(1,-1), Wv=swap.
    a, b = x
    return (a, b), (a, -b), (b, a)


def attend(q, keys, values):
    """Attend to the list of allowed positions; subtract max for stable softmax."""
    scores = [dot(q, k)/sqrt(len(q)) for k in keys]
    offset = max(scores)
    weights = [exp(s - offset) for s in scores]
    norm = sum(weights)
    return tuple(dot(weights, column)/norm for column in zip(*values, strict=True))


def online(q, keys, values):
    """Read one key/value at a time. Never materialize the score vector."""
    m, denom = float('-inf'), 0.0
    numer = [0.0] * len(values[0])
    for k, v in zip(keys, values, strict=True):
        s = dot(q, k)/sqrt(len(q))
        m_new = max(m, s)
        old, new = exp(m-m_new), exp(s-m_new)
        denom = old*denom + new
        numer = [old*u + new*x for u, x in zip(numer, v, strict=True)]
        m = m_new
    return tuple(u/denom for u in numer)


def full(prefix):
    queries, keys, values = zip(*(project(x) for x in prefix))
    return [attend(q, keys[:i+1], values[:i+1]) for i, q in enumerate(queries)]


def compare(xs):
    if not xs:
        raise ValueError('at least one input required')
    keys, values = [], []
    err = err_online = 0.0
    last = []
    for i, x in enumerate(xs):
        q, k, v = project(x)
        keys.append(k)
        values.append(v)
        ref = full(xs[:i+1])[-1]
        inc = attend(q, keys, values)
        stream = online(q, keys, values)
        err = max(err, *(abs(a-b) for a, b in zip(ref, inc, strict=True)))
        err_online = max(err_online, *(abs(a-b) for a, b in zip(ref, stream, strict=True)))
        last.append(inc)
    n = len(xs)
    return last, err, err_online, n*(n+1)*(n+2)//6, n*(n+1)//2


if __name__ == '__main__':
    outs, err, err_online, full_pairs, kv_pairs = compare(
        [(1., 0.), (0., 1.), (1., 1.), (-1., 2.)])
    print('outputs=', [tuple(round(x, 6) for x in row) for row in outs])
    print(f'full_pairs={full_pairs} kv_pairs={kv_pairs} max_err={err:.2g} online_err={err_online:.2g}')
    assert isclose(err, 0.0, abs_tol=1e-12)
    assert isclose(err_online, 0.0, abs_tol=1e-12)
