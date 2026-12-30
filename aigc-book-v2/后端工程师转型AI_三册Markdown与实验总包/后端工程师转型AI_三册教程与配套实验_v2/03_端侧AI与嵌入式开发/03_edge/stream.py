"""A continuous minute of synthetic data. No hardware or external packages."""
import math
import random
import lab

REFERENCE = [(8., 12.), (20., 23.), (37., 42.), (52., 52.125)]
MISSING = {68, 296}  # two dropped half-windows at 8.5 s and 37 s
HOPS_PER_SECOND = lab.FS // lab.HOP


def sample_blocks():
    rng = random.Random(117)
    for seq in range(60 * HOPS_PER_SECOND):
        block = []
        for i in range(seq*lab.HOP, (seq+1)*lab.HOP):
            seconds = i/lab.FS
            positive = any(a <= seconds < b for a,b in REFERENCE)
            high = 550 if positive else 55
            if 28 <= seconds < 29:  # uninteresting disturbance, counted as a false alert
                high = 490
            block.append(round(640*math.sin(math.tau*50*seconds)
                               + high*math.sin(math.tau*190*seconds)
                               + rng.gauss(0,20)))
        if seq not in MISSING:
            yield seq,block


def replay(config, consecutive):
    previous = None
    last = None
    active = False
    count = 0
    valid = 0
    starts = []
    gaps = []
    for seq, block in sample_blocks():
        if last is not None and seq != last+1:
            gaps.append((last+1,seq-1))
            previous = None
            count = 0
        last = seq
        if previous is not None:
            f = lab.features(previous+block)
            valid += 1
            hit = bool(lab.integer(config,f)[-1])
            count = count+1 if hit != active else 0
            if count == consecutive:
                active = not active
                count = 0
                if active:
                    starts.append((seq+1)/HOPS_PER_SECOND)  # time at block end
        previous = block
    return valid, gaps, starts


def score(starts):
    # Match the first notification inside each disjoint reference interval.
    matches = {}
    extra = []
    for t in starts:
        idx = next((k for k,(a,b) in enumerate(REFERENCE) if a <= t < b),None)
        if idx is None or idx in matches:
            extra.append(t)
        else:
            matches[idx] = t-REFERENCE[idx][0]
    missed = [a for i,(a,_) in enumerate(REFERENCE) if i not in matches]
    return matches, extra, missed


def main():
    m = lab.train(lab.dataset(lab.TRAIN_DEVICES))
    val = lab.dataset(lab.VALIDATION_DEVICES)
    threshold = lab.choose([(lab.floating(m,f),y) for f,y,*_ in val],
                           [i/100 for i in range(1,100)])
    cfg,_ = lab.quantized(m,threshold)
    for k in (1,3):
        valid,gaps,starts = replay(cfg,k)
        if valid != 475 or gaps != [(68,68),(296,296)]:
            raise AssertionError((valid,gaps))
        print("consecutive", k, "valid windows", valid, "gaps", gaps)
        print("starts",starts)
        delays,extra,missed = score(starts)
        expected = {1:[8.125, 20.125, 28.125, 37.375, 52.125], 3:[8.375, 20.375, 28.375, 37.625]}
        if starts != expected[k] or len(delays) != 3 or missed != [52.0]:
            raise AssertionError((starts,delays,missed))
        print("matched delays",delays,"extra starts",extra,"missed onsets",missed)


if __name__ == "__main__":
    main()
