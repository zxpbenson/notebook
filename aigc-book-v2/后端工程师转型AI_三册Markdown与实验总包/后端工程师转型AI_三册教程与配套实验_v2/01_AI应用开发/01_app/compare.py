"""Enumerate paired changes. One exact check under a stated symmetry assumption."""
from math import comb
from casebook import SCENES, answer, grade

def pairs(a,b):
    if not a or len(a)!=len(b):
        raise ValueError("need equally sized nonempty trials")
    if not all(type(v) is bool for v in (*a,*b)):
        raise ValueError("expected booleans")
    wins=sum(y and not x for x,y in zip(a,b))
    losses=sum(x and not y for x,y in zip(a,b))
    n=wins+losses
    # Two-sided, conditional on n discordant independent pairs; do not infer
    # production quality from the correlated hand-authored cases in this book.
    p=min(1.0, 2*sum(comb(n,i) for i in range(min(wins,losses)+1))/(2**n))
    return wins,losses,(wins-losses)/len(a),p

def results(mode):
    return [grade(s,answer(s,mode)) for s in SCENES]

if __name__=="__main__":
    for baseline in ("replica","missing_time"):
        print(baseline,"to bounded",pairs(results(baseline),results("bounded")))
    # Same starting and ending accuracies, different disagreements.
    old = [True]*12+[False]*8
    for new in [[True]*16+[False]*4, [True]*8+[False]*4+[True]*8]:
        print(sum(old), "->",sum(new), "wins/losses/delta/p",pairs(old,new))

