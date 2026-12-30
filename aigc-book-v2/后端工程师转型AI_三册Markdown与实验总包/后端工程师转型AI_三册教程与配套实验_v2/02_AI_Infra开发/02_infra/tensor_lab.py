"""Reference matrix math, coordinate gradient checks and tile accounting on CPU.
All matrices are nonempty lists of equal-length rows. No framework or GPU needed.
"""
from copy import deepcopy
from math import isfinite


def shape(a):
    if not a or not a[0] or any(len(row) != len(a[0]) for row in a):
        raise ValueError('expected a nonempty rectangular matrix')
    return len(a), len(a[0])


def transpose(a):
    return [list(row) for row in zip(*a, strict=True)]


def mm(x, w):
    if shape(x)[1] != shape(w)[0]:
        raise ValueError('inner dimensions must agree')
    cols = transpose(w)
    return [[sum(a*b for a, b in zip(row, col, strict=True))
             for col in cols] for row in x]


def case():
    x = [[1., 2.], [2., 0.]]
    w = [[1., 2.], [-1., 1.]]
    b = [[0., 0.]]
    y = [[0., 2.], [1., 5.]]
    return x, w, b, y


def forward(x, w, b, y):
    out = mm(x, w)
    n, h = shape(out)
    if shape(b) != (1, h) or shape(y) != (n, h):
        raise ValueError('check bias and target shapes')
    err = []
    for i, row in enumerate(out):
        for j in range(h):
            row[j] += b[0][j]
        err.append([row[j] - y[i][j] for j in range(h)])
    loss = sum(e*e for row in err for e in row) / (2*n)
    return out, err, loss


def backward(x, w, b, y):
    _, err, _ = forward(x, w, b, y)
    g = [[v/len(x) for v in row] for row in err]
    return mm(g, transpose(w)), mm(transpose(x), g), [[sum(col) for col in transpose(g)]]


def check(data, eps=1e-5):
    """Perturb x, w, b, never the labels. Return max absolute coordinate error."""
    if not isfinite(eps) or eps <= 0:
        raise ValueError('positive finite step required')
    local = deepcopy(data)
    grad = backward(*local)
    errors = []
    for a, da in zip(local[:3], grad, strict=True):
        for i, row in enumerate(a):
            for j, old in enumerate(row):
                row[j] = old + eps
                plus = forward(*local)[2]
                row[j] = old - eps
                minus = forward(*local)[2]
                row[j] = old
                diff = abs((plus-minus)/(2*eps) - da[i][j])
                if not isfinite(diff):
                    raise ArithmeticError('nonfinite gradient difference')
                errors.append(diff)
    return max(errors)


def tiled(x, w, t):
    """Return XW and valid input elements fetched per tile, ignoring caches."""
    m, k = shape(x)
    k2, n = shape(w)
    if k != k2 or not isinstance(t, int) or t < 1:
        raise ValueError('check inner dimensions and tile width')
    out = [[0]*n for _ in range(m)]
    reads = 0
    for i in range(0, m, t):
        for j in range(0, n, t):
            rows, cols = min(t, m-i), min(t, n-j)
            acc = [[0]*cols for _ in range(rows)]
            for p in range(0, k, t):
                width = min(t, k-p)
                left = [row[p:p+width] for row in x[i:i+rows]]
                right = [row[j:j+cols] for row in w[p:p+width]]
                reads += (rows+cols) * width
                for a in range(rows):
                    for b in range(cols):
                        for c in range(width):
                            acc[a][b] += left[a][c] * right[c][b]
            for a in range(rows):
                out[i+a][j:j+cols] = acc[a]
    return out, reads


def sectors(stride, offset=0):
    """One warp, a single aligned float32 load per lane, offsets in elements."""
    return len({(offset+stride*lane)*4//32 for lane in range(32)})


if __name__ == '__main__':
    data = case()
    print('out, error, loss =', forward(*data))
    print('dX, dW, db =', backward(*data))
    for step in (1e-5, 1e-12):
        print('step', step, 'max_diff', format(check(data, step), '.4g'))
    for size in (8, 5):
        a = [[i*size+j for j in range(size)] for i in range(size)]
        for t in (1, 2, 4, 8):
            out, reads = tiled(a, transpose(a), t)
            assert out == mm(a, transpose(a))
            print('size', size, 'tile', t, 'reads', reads)
    print('sectors', sectors(1), sectors(1, 1), sectors(8))
