"""Discrete timing model. All delays are assigned, not measured. Units: ms."""
from math import ceil

BLOCK = 125
HOP = 128


def dma(delay, slots=2):
    """First block released at 125 ms. One new sample committed per sample period."""
    if slots < 2 or delay < 0:
        raise ValueError("invalid ring size or delay")
    deadline = (slots-1)*BLOCK
    overwritten = min(HOP, max(0,(delay-deadline)*HOP//BLOCK))
    # A copy starting exactly at the handoff is already forbidden.
    return deadline, int(overwritten), delay < deadline


def response():
    r = 26
    steps = [r]
    while r <= BLOCK:
        nxt = 26 + ceil(r/10) + ceil(r/25)*3
        steps.append(nxt)
        if r == nxt:
            break
        r = nxt
    return steps


def inference(capacity=1):
    """Immutable windows 0..5 ready from t=250. Oldest waiting window evicted first."""
    if capacity < 1:
        raise ValueError("at least one waiting slot required")
    pending, done, dropped = [], [], []
    end = 0
    peak = 0

    def dispatch():
        nonlocal end
        k, arrival = pending.pop(0)
        start = max(arrival,end)
        end = start+22+(300 if k == 0 else 0)
        done.append((k,arrival,start,end))

    for k in range(6):
        t = (k+2)*BLOCK
        while pending and end <= t:
            dispatch()
        if len(pending) == capacity:
            dropped.append(pending.pop(0)[0])
        pending.append((k,t))
        if end <= t:
            dispatch()
        peak = max(peak,len(pending))
    while pending:
        dispatch()
    return done,dropped,peak


if __name__=="__main__":
    print("response estimates",response())
    for slots in (2,3,4):
        for delay in (22,125,180,300):
            print("slots,delay,deadline/overwritten/start allowed",slots,delay,dma(delay,slots))
    for capacity in (1,2):
        done,dropped,peak = inference(capacity)
        print("waiting slots",capacity,"done (id,arrival,start,end)",done)
        print("dropped",dropped,"peak waiting",peak)
