"""One causal attention head and KV storage. No model sampling or device profiling."""
import math


def project(x):
    # Toy identity projections for K and Q. V is a scalar linear projection.
    return x, 10*x[0] + 20*x[1]


def attend(query, cache):
    if not cache:
        raise ValueError("empty context")
    scores = [(query[0]*k[0]+query[1]*k[1])/math.sqrt(2) for k,_ in cache]
    top = max(scores)
    exps = [math.exp(s-top) for s in scores]
    denom = sum(exps)
    weights = [e/denom for e in exps]
    return weights, sum(a*v for a,(_,v) in zip(weights,cache))


def kv_bytes(tokens, heads=8, layers=24, width=128, element=2, sequences=1):
    if min(tokens,heads,layers,width,element,sequences) < 1:
        raise ValueError("use positive dimensions")
    return 2*layers*heads*width*tokens*element*sequences


def main():
    xs = [(1,0),(0,1),(1,1),(2,0)]
    cached = []
    projected = 0
    for i,x in enumerate(xs):
        rebuilt = [project(t) for t in xs[:i+1]]
        projected += len(rebuilt)
        cached.append(project(x))
        weights,out = attend(x,cached)
        if (weights,out) != attend(x,rebuilt):
            raise AssertionError("attention outputs disagree")
        print(i+1,[round(w,4) for w in weights],round(out,4))
    print("KV projections recompute/cached",projected,len(cached))
    print("last output with 2-token window",round(attend(xs[-1],cached[-2:])[1],4))
    for heads in (8,24):
        for n in (2048,4096):
            print("heads",heads,"tokens",n,"KV MiB",kv_bytes(n,heads)/2**20)


if __name__=="__main__":
    main()
