"""Crash-point experiment, immutable local shards in a temporary directory.
Single coordinator, two logical owners. Does not model storage durability.
"""
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import train_lab as train

FIELDS = (('w', 'vw'), ('b', 'vb'))
PROGRESS = ('epoch', 'cursor', 'step')


def write_new(path, data):
    raw = json.dumps(data, allow_nan=False, sort_keys=True).encode('utf-8')
    with path.open('xb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    return sha256(raw).hexdigest()


def publish(root, state, generation, fail_after=None):
    folder = root / str(generation)
    folder.mkdir()
    snapshot = asdict(state)
    manifest = {'generation': generation, 'config': train.CONFIG,
                'progress': {k: snapshot[k] for k in PROGRESS}, 'digests': []}
    for rank, fields in enumerate(FIELDS):
        shard = {'generation': generation, 'step': state.step, 'rank': rank,
                 'parts': {k: snapshot[k] for k in fields}}
        digest = write_new(folder / f'{rank}.json', shard)
        manifest['digests'].append(digest)
        if rank == fail_after:
            return
    # The manifest rename is our single-writer commit point.
    write_new(folder / 'pending', manifest)
    os.replace(folder / 'pending', folder / 'commit.json')


def restore(root):
    # Only our private, numbered test folders are candidates. No user input.
    for folder in sorted(root.iterdir(), key=lambda p: int(p.name), reverse=True):
        try:
            m = json.loads((folder / 'commit.json').read_bytes())
            gen = int(folder.name)
            if (m['generation'] != gen or len(m['digests']) != len(FIELDS)
                    or set(m['progress']) != set(PROGRESS) or m['config'] != train.CONFIG):
                raise ValueError('incompatible manifest')
            state = dict(m['progress'])
            for rank, fields in enumerate(FIELDS):
                payload = (folder / f'{rank}.json').read_bytes()
                if sha256(payload).hexdigest() != m['digests'][rank]:
                    raise ValueError('checksum mismatch')
                s = json.loads(payload)
                if (s['generation'], s['step'], s['rank'], set(s['parts'])) != (
                        gen, state['step'], rank, set(fields)):
                    raise ValueError('shard identity mismatch')
                state.update(s['parts'])
            return train.State(**state)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    raise ValueError('no complete generation')


def trial(mode):
    if mode not in ('clean', 'missing', 'uncommitted', 'corrupt'):
        raise ValueError('unknown failure')
    baseline = train.State()
    expected = train.advance(baseline, 40)
    with TemporaryDirectory() as d:
        root = Path(d)
        s = train.State()
        consumed = train.advance(s, 15)
        publish(root, s, 1)
        consumed += train.advance(s, 17)
        publish(root, s, 2, {'missing': 0, 'uncommitted': 1}.get(mode))
        if mode == 'corrupt':
            # A well-formed but stale shard is just as unacceptable as broken JSON.
            (root/'2'/'1.json').write_bytes((root/'1'/'1.json').read_bytes())
        recovered = restore(root)
        start = recovered.step
        committed_ids = consumed[:start * train.CONFIG['batch']]
        replay = train.advance(recovered, 40)
        return start, replay[:2], committed_ids + replay == expected, recovered == baseline


if __name__ == '__main__':
    for fault in ('clean', 'missing', 'uncommitted', 'corrupt'):
        print(fault, trial(fault))
