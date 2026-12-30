"""Show the most disruptive round for one request and compare FIFO to one bypass."""
import argparse
import serve_lab as sl


def inspect(requests, chunk, capacity, target, bypass=False):
    trace = []
    result = sl.run(requests, chunk=chunk, capacity=capacity, bypass=bypass, trace=trace)
    done, rejected, _, peak, _ = result
    print('policy', 'adjacent' if bypass else 'fifo', 'peak', peak,
          'swaps', [t['swap'] for t in trace if t['swap']])
    for length in sorted({q.prompt for q in requests}):
        group = [j for j in done if j.request.prompt == length]
        good = sum(j.ttft <= 500 and j.peak_gap <= 60 for j in group)
        lost = sum(q.prompt == length for q in rejected)
        waits = [round(j.admitted-j.request.arrival, 6) for j in group]
        print('length', length, 'good', good, 'arrived', len(group)+lost,
              'rejected', lost, 'max_queue', max(waits, default=None))
    j = next((job for job in done if job.request.rid == target), None)
    if j is None:
        print('target', target, 'rejected or absent')
        return
    print('target', target, 'arrival', j.request.arrival, 'admitted', j.admitted,
          'first', j.times[0], 'last', j.times[-1], 'max_gap', round(j.peak_gap, 6))
    rows = [t for t in trace if target in t['decode']]
    if rows:
        worst = max(rows, key=lambda t: round(t['end']-t['start'], 6))
        print('longest decode round', worst)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chunk', type=int, default=4096)
    parser.add_argument('--period', type=int, default=120)
    parser.add_argument('--capacity', type=int, default=8192)
    parser.add_argument('--target', type=int, default=1)
    args = parser.parse_args()
    for policy in (False, True):
        inspect(sl.workload(period=args.period), args.chunk, args.capacity, args.target, policy)
