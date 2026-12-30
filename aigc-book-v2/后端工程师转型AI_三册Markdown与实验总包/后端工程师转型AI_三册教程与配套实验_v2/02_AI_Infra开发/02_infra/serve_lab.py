"""Deterministic queue model, in simulated milliseconds. This does NOT run a GPU."""
from __future__ import annotations
import argparse
from dataclasses import dataclass, field
from math import ceil, isfinite
import csv
from pathlib import Path


@dataclass(frozen=True)
class Request:
    rid: int
    arrival: float
    prompt: int
    output: int


@dataclass
class Job:
    request: Request
    admitted: float = 0.0
    prefetched: int = 0
    times: list[float] = field(default_factory=list)

    @property
    def ttft(self):
        return round(self.times[0] - self.request.arrival, 6)

    @property
    def peak_gap(self):
        return round(max((b-a for a, b in zip(self.times, self.times[1:])), default=0.0), 6)

    @property
    def tpot(self):
        if len(self.times) < 2:
            return None
        return (self.times[-1] - self.times[0]) / (len(self.times) - 1)


def workload(n=40, period=120, long_every=5):
    """One long manual every 'long_every' arrivals, followed by short queries."""
    if n < 1 or period < 0 or long_every < 1:
        raise ValueError('bad workload')
    return [Request(i, i * period, 4096 if i % long_every == 0 else 256,
                    32 if i % long_every == 0 else 64) for i in range(n)]


def run(requests, chunk=256, slots=8, capacity=8192, *, bypass=False, trace=None):
    """Reserve prompt + known output cap at admission. FIFO unless a bounded adjacent swap is enabled."""
    if not requests or chunk < 1 or slots < 1 or capacity < 1:
        raise ValueError('bad input')
    if any(not isinstance(v, int) for v in (chunk, slots, capacity)):
        raise ValueError('budgets must be integers')
    if any(not all(isinstance(v, int) and v >= 1 for v in (q.prompt, q.output))
           or not isfinite(q.arrival) or q.arrival < 0 for q in requests):
        raise ValueError('bad request')
    queue = sorted(requests, key=lambda q: q.arrival)
    active, done, rejected = [], [], []
    skipped = set()
    if len({q.rid for q in queue}) != len(queue):
        raise ValueError("duplicate request ID")
    now = 0.0
    cursor = 0
    peak = 0
    steps = 0
    while cursor < len(queue) or active:
        if not active:
            now = max(now, queue[cursor].arrival)
        reserved = sum(j.request.prompt + j.request.output for j in active)
        swapped = None
        while cursor < len(queue) and queue[cursor].arrival <= now:
            q = queue[cursor]
            need = q.prompt + q.output
            if need > capacity:
                rejected.append(q)
                cursor += 1
                continue
            if len(active) == slots:
                break
            if reserved + need > capacity:
                # Only the immediate successor may pass. Never skip an unseen arrival.
                if not bypass or q.rid in skipped or cursor + 1 >= len(queue):
                    break
                other = queue[cursor+1]
                cost = other.prompt + other.output
                if other.arrival > now or other.prompt >= q.prompt or reserved + cost > capacity:
                    break
                skipped.add(q.rid)
                swapped = (q.rid, other.rid)
                queue[cursor], queue[cursor+1] = other, q
                q, need = other, cost
            active.append(Job(q, admitted=now))
            reserved += need
            cursor += 1
        if not active:
            continue
        peak = max(peak, reserved)
        emit = [j for j in active if j.times]
        num_decode = len(emit)
        prefills = []
        start = now
        prefill = 0
        for j in active:
            if j.times:
                continue
            take = min(j.request.prompt - j.prefetched, chunk - prefill)
            j.prefetched += take
            prefill += take
            if trace is not None:
                prefills.append((j.request.rid, take))
            if j.prefetched == j.request.prompt:
                emit.append(j)  # prefill produces the first token
            if prefill == chunk:
                break
        # A chosen cost model in milliseconds, not a hardware prediction.
        now = round(now + 5 + 0.08 * prefill + 0.4 * num_decode, 6)
        steps += 1
        if trace is not None:
            trace.append(dict(step=steps, start=start, end=now, reserved=reserved,
                              decode=[j.request.rid for j in emit[:num_decode]],
                              prefill=prefills, swap=swapped))
        for j in emit:
            j.times.append(now)
            if len(j.times) == j.request.output:
                active.remove(j)
                done.append(j)
    elapsed_ms = now - queue[0].arrival
    return done, rejected, elapsed_ms, peak, steps


def p95(values):
    return sorted(values)[ceil(0.95 * len(values)) - 1] if values else None


def report(result, ttft_limit=500, gap_limit=60):
    done, rejected, elapsed, peak, steps = result
    n = len(done) + len(rejected)
    good = sum(j.ttft <= ttft_limit and j.peak_gap <= gap_limit for j in done)
    return dict(arrived=n, done=len(done), rejected=len(rejected), peak=peak,
                steps=steps, elapsed_ms=elapsed,
                p95_ttft=p95([j.ttft for j in done]),
                p95_gap=p95([j.peak_gap for j in done]),
                good=good, pass_rate=good/n,
                goodput=1000 * good / elapsed if elapsed else 0.0,
                out_tps=1000 * sum(len(j.times) for j in done) / elapsed if elapsed else 0.0)


def export(result, path):
    done, rejected, *_ = result
    with path.open('x', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'arrival_ms', 'prompt', 'output_cap', 'status',
                    'ttft_ms', 'peak_gap_ms', 'tpot_ms', 'last_ms'])
        for j in sorted(done, key=lambda j: j.request.rid):
            q = j.request
            w.writerow([q.rid, q.arrival, q.prompt, q.output, 'done',
                        j.ttft, j.peak_gap, j.tpot, j.times[-1]])
        for q in rejected:
            w.writerow([q.rid, q.arrival, q.prompt, q.output, 'rejected', '', '', '', ''])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chunk', type=int, default=256)
    parser.add_argument('--capacity', type=int, default=8192)
    parser.add_argument('--slots', type=int, default=8)
    parser.add_argument('--period', type=int, default=120)
    parser.add_argument('--every', type=int, default=5)
    parser.add_argument('--count', type=int, default=40)
    parser.add_argument('--csv', type=Path, help='Create a NEW CSV')
    args = parser.parse_args()
    result = run(workload(args.count, args.period, args.every),
                 args.chunk, args.slots, args.capacity)
    print('SIMULATION ONLY, milliseconds and tokens')
    print(' '.join(f'{k}={v:.3f}' if isinstance(v, float) else f'{k}={v}'
                   for k, v in report(result).items()))
    if args.csv:
        export(result, args.csv)
