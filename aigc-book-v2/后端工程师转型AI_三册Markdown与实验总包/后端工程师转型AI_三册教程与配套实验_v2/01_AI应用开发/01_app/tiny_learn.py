"""Learn whether two status bits differ. Synthetic truth table, Python 3.10+."""
from math import exp, log1p, tanh, isclose
from random import Random

# (previous status, current status), changed
ROWS = (((0, 0), 0), ((0, 1), 1), ((1, 0), 1), ((1, 1), 0))


def probability(z):
    # Separate branches avoid exp(large positive number).
    if z >= 0:
        return 1 / (1 + exp(-z))
    r = exp(z)
    return r / (1 + r)


def bce(z, y):
    # -y log(p) - (1-y) log(1-p), evaluated directly on the logit.
    return max(z, 0.0) - y * z + log1p(exp(-abs(z)))


def forward(params, x):
    a, b = x
    if len(params) == 3:  # linear score
        w1, w2, bias = params
        return w1 * a + w2 * b + bias, []
    # [u11, u12, c1, u21, u22, c2, v1, v2, bias]
    hidden = [tanh(params[i] * a + params[i + 1] * b + params[i + 2])
              for i in (0, 3)]
    return params[6] * hidden[0] + params[7] * hidden[1] + params[8], hidden


def loss_and_grad(params):
    total = 0.0
    grad = [0.0] * len(params)
    for x, y in ROWS:
        z, hidden = forward(params, x)
        total += bce(z, y)
        delta = probability(z) - y
        if not hidden:
            parts = [delta * x[0], delta * x[1], delta]
        else:
            parts = []
            for j, h in enumerate(hidden):
                upstream = delta * params[6 + j] * (1 - h * h)
                parts.extend([upstream * x[0], upstream * x[1], upstream])
            parts.extend([delta * hidden[0], delta * hidden[1], delta])
        for i, part in enumerate(parts):
            grad[i] += part
    n = len(ROWS)
    return total / n, [g / n for g in grad]


def check_gradient(params, eps=1e-5):
    _, grad = loss_and_grad(params)
    for i, g in enumerate(grad):
        left, right = params.copy(), params.copy()
        left[i] -= eps
        right[i] += eps
        estimate = (loss_and_grad(right)[0] - loss_and_grad(left)[0]) / (2 * eps)
        if not isclose(estimate, g, abs_tol=1e-7, rel_tol=1e-5):
            raise AssertionError((i, estimate, g))


def fit(name, params, steps=2000, rate=0.5):
    check_gradient(params)
    for step in range(steps + 1):
        loss, grad = loss_and_grad(params)
        if step in (0, 100, steps):
            scores = [probability(forward(params, x)[0]) for x, _ in ROWS]
            values = " ".join(f"{p:.4f}" for p in scores)
            print(f"{name:6} step={step:4} loss={loss:.4f}  p={values}")
        if step < steps:
            params = [w - rate * g for w, g in zip(params, grad, strict=True)]
    return params


if __name__ == "__main__":
    x, y, rate = 2, 1, 0.1
    delta = probability(0) - y
    w, bias = -rate * delta * x, -rate * delta
    z = w * x + bias
    print(f"single w={w:.2f} b={bias:.2f} p={probability(z):.4f} loss={bce(z, y):.4f}")
    rng = Random(2)
    fit("linear", [rng.uniform(-1, 1) for _ in range(3)])
    params = fit("hidden", [rng.uniform(-1, 1) for _ in range(9)])
    for x, _ in ROWS:
        score, h = forward(params, x)
        print(f"x={x} h=({h[0]:.3f}, {h[1]:.3f}) z={score:.3f}")
    fit("zeros", [0.0] * 9)
