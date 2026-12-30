"""Tiny ring AllReduce SUM over local Python processes. No distributed library.
Each rank holds 'world' scalar chunks. Messages are deliberately small.
"""
import argparse
import multiprocessing as mp


def recv(conn):
    if not conn.poll(15):
        raise TimeoutError('peer did not send a chunk in time')
    return conn.recv()


def worker(rank, row, incoming, outgoing, result):
    d = len(row)
    log = []
    try:
        for phase, first in (('reduce', rank-1), ('gather', rank)):
            for hop in range(d-1):
                send_idx = (first-hop) % d
                sent = row[send_idx]
                outgoing.send((phase, hop, send_idx, sent))
                peer_phase, peer_hop, j, value = recv(incoming)
                if (peer_phase, peer_hop, j) != (phase, hop, (send_idx-1) % d):
                    raise RuntimeError('unexpected message')
                if phase == 'reduce':
                    row[j] += value
                else:
                    row[j] = value
                log.append((phase, hop, send_idx, sent, j, row[j]))
        result.send((row, log))
    finally:
        for conn in (incoming, outgoing, result):
            conn.close()


def run(world=3):
    if not 2 <= world <= 8:
        raise ValueError('choose 2..8 local processes')
    ctx = mp.get_context('spawn')
    # links[r] connects rank r to rank (r+1) % world.
    links = [ctx.Pipe(duplex=False) for _ in range(world)]
    results = [ctx.Pipe(duplex=False) for _ in range(world)]
    workers = []
    try:
        for r in range(world):
            row = [(j+1)*10**r for j in range(world)]
            args = r, row, links[r-1][0], links[r][1], results[r][1]
            proc = ctx.Process(target=worker, args=args)
            proc.start()
            workers.append(proc)
        for reader, writer in links:
            reader.close()
            writer.close()
        for _, writer in results:
            writer.close()
        output = [recv(reader) for reader, _ in results]
        for proc in workers:
            proc.join(15)
            if proc.exitcode != 0:
                raise RuntimeError('worker failed or timed out')
        return output
    finally:
        for proc in workers:
            if proc.is_alive():
                proc.terminate()
            proc.join()
            proc.close()
        for reader, writer in links + results:
            reader.close()
            writer.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--world', type=int, choices=range(2, 9), default=3)
    d = parser.parse_args().world
    output = run(d)
    expected = [(j+1)*sum(10**r for r in range(d)) for j in range(d)]
    for i in range(2*(d-1)):
        print(' | '.join(f'r{r}: {rows[i]}' for r, (_, rows) in enumerate(output)))
    for rank, (row, _) in enumerate(output):
        assert row == expected
        print('rank', rank, 'sum', row)
