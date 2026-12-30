"""A real CPU logistic regression step and a checkpoint experiment, synthetic data only."""
from dataclasses import asdict, dataclass
from math import exp, log1p
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import random
import os


@dataclass
class State:
    epoch: int = 0
    cursor: int = 0
    step: int = 0
    w: float = 0.0
    b: float = 0.0
    vw: float = 0.0
    vb: float = 0.0


# A scaled feature for document length, with synthetic "long request" labels.
DATA = [(-1.0, 0), (-0.8, 0), (-0.6, 0), (-0.4, 0), (-0.1, 1),
        (0.1, 0), (0.4, 1), (0.6, 1), (0.8, 1), (1.0, 1)]
CONFIG = {'data_version': 'length-v1', 'seed': 17, 'batch': 2,
          'lr': 0.15, 'momentum': 0.8, 'format': 1}


def loss(s):
    # softplus(z) - y*z, using a numerically stable decomposition.
    total = 0.0
    for x, y in DATA:
        z = s.w * x + s.b
        total += max(0.0, z) + log1p(exp(-abs(z))) - y*z
    return total / len(DATA)


def sigmoid(z):
    # Neither branch asks exp() to evaluate a large positive exponent.
    a = exp(-abs(z))
    return 1.0/(1.0+a) if z >= 0 else a/(1.0+a)


def advance(s, until):
    """In-place updates at optimizer boundaries. Return the consumed sample IDs."""
    seen = []
    while s.step < until:
        order = list(range(len(DATA)))
        random.Random(CONFIG['seed'] + s.epoch).shuffle(order)
        batch = order[s.cursor:s.cursor + CONFIG['batch']]
        gw = gb = 0.0
        for index in batch:
            x, y = DATA[index]
            p = sigmoid(s.w * x + s.b)
            gw += (p - y) * x
            gb += p - y
            seen.append((s.epoch, index))
        s.vw = CONFIG['momentum'] * s.vw + gw / len(batch)
        s.vb = CONFIG['momentum'] * s.vb + gb / len(batch)
        s.w -= CONFIG['lr'] * s.vw
        s.b -= CONFIG['lr'] * s.vb
        s.step += 1
        s.cursor += len(batch)
        if s.cursor == len(order):
            s.epoch += 1
            s.cursor = 0
    return seen


def save(s, target):
    """A single writer, same-directory rename. Not a distributed durability protocol."""
    part = target.with_suffix('.tmp')
    with part.open('w', encoding='utf-8') as f:
        json.dump({'config': CONFIG, 'state': asdict(s)}, f, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(part, target)


def load(target):
    doc = json.loads(target.read_text(encoding='utf-8'))
    if doc['config'] != CONFIG:
        raise ValueError('checkpoint configuration mismatch')
    return State(**doc['state'])


if __name__ == '__main__':
    baseline = State()
    init = loss(baseline)
    ids = advance(baseline, 40)
    with TemporaryDirectory() as d:
        target = Path(d) / 'step17.json'
        interrupted = State()
        begin_ids = advance(interrupted, 17)
        save(interrupted, target)
        resumed = load(target)
        print('checkpoint', resumed)
        end_ids = advance(resumed, 40)
        broken = load(target)
        broken.vw = broken.vb = 0.0
        advance(broken, 40)
        print(f'loss_init={init:.6f} loss_final={loss(baseline):.6f}')
        print('same_sequence=', ids == begin_ids + end_ids)
        print('same_state=', baseline == resumed)
        print(f'without_momentum_abs_delta_w={abs(broken.w - baseline.w):.6f}')
        assert ids == begin_ids + end_ids and baseline == resumed and broken != baseline
