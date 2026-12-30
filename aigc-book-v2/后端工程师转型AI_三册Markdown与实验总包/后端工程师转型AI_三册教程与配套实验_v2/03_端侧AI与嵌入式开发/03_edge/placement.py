"""Exhaustive placement of three serial operators. All costs are assumptions."""
from itertools import product

COST = ({"C":5., "N":1.},{"C":1.},{"C":5., "N":1.})
KIB = (64,4096,512,4)  # input, intermediates, output


def estimate(nodes=COST, sizes=KIB, rate=512., sync=.5):
    if len(sizes) != len(nodes)+1 or rate <= 0 or sync < 0 or min(sizes) < 0:
        raise ValueError("check edge sizes and link parameters")
    for plan in product(*nodes):
        chain = ("C",)+plan+("C",)
        moves = [kib for a,b,kib in zip(chain,chain[1:],sizes) if a != b]
        kernels = sum(row[p] for row,p in zip(nodes,plan))
        yield kernels+len(moves)*sync+sum(moves)/rate, "".join(plan), kernels, moves


if __name__ == "__main__":
    for case, nodes in (("unsupported middle op",COST),
                        ("supported middle op",(COST[0],{"C":1.,"N":.5},COST[2]))):
        print(case, "fastest first")
        for total,plan,kernels,moves in sorted(estimate(nodes)):
            print(plan,"compute ms",kernels,"changes KiB",moves,"total ms",round(total,3))
