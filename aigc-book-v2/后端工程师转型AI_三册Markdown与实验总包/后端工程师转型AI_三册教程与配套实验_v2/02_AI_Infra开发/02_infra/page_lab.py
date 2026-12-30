"""A single-thread teaching pool. Each integer stands in for a complete KV row.
One isolation domain. No persistent prefix index or asynchronous device accesses.
"""
from collections import Counter


class Pool:
    def __init__(self, count, width):
        if not all(isinstance(v, int) and v > 0 for v in (count, width)):
            raise ValueError('positive integer dimensions required')
        self.width = width
        self.pages = [[] for _ in range(count)]
        self.refs = [0]*count
        self.tables = {}
        self.free = list(range(count-1, -1, -1))

    def start(self, name, source=None):
        if name in self.tables:
            raise ValueError('duplicate sequence')
        blocks = self.tables[source].copy() if source is not None else []
        self.tables[name] = blocks
        for j in blocks:
            self.refs[j] += 1

    def acquire(self):
        if not self.free:
            raise MemoryError('no free block')
        j = self.free.pop()
        self.refs[j] = 1
        return j

    def append(self, name, token):
        blocks = self.tables[name]
        if not blocks or len(self.pages[blocks[-1]]) == self.width:
            blocks.append(self.acquire())
        elif self.refs[blocks[-1]] > 1:
            old = blocks[-1]
            new = self.acquire()  # fail before mutating ownership
            self.pages[new] = self.pages[old].copy()
            blocks[-1] = new
            self.refs[old] -= 1
        self.pages[blocks[-1]].append(token)

    def read(self, name, offset):
        if offset < 0:
            raise IndexError('nonnegative offset required')
        block, slot = divmod(offset, self.width)
        return self.pages[self.tables[name][block]][slot]

    def finish(self, name):
        for j in self.tables.pop(name, []):
            self.refs[j] -= 1
            if self.refs[j] == 0:
                self.pages[j].clear()
                self.free.append(j)

    def audit(self):
        counts = Counter(j for blocks in self.tables.values() for j in blocks)
        assert len(set(self.free)) == len(self.free)
        assert set(self.free) == {j for j, ref in enumerate(self.refs) if ref == 0}
        for j, page in enumerate(self.pages):
            assert self.refs[j] == counts[j]
            assert (0 < len(page) <= self.width) if counts[j] else not page
        for blocks in self.tables.values():
            assert all(len(self.pages[j]) == self.width for j in blocks[:-1])


if __name__ == '__main__':
    p = Pool(3, 4)
    p.start('A')
    for i in range(6):
        p.append('A', i)
    p.start('B', 'A')
    p.audit()
    print('fork', p.tables, p.refs)
    p.append('B', 9)
    p.append('A', 7)
    p.audit()
    print('diverge', p.tables, p.refs, p.read('A', 6), p.read('B', 6))
    for name in ('A', 'B'):
        p.finish(name)
        p.audit()
        print('done', name, p.refs, 'free', len(p.free))
