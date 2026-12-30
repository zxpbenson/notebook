"""A deterministic counterexample for the opening incident, not a measured trace.
The signal is deliberately selected near a decision boundary. Reads are instantaneous.
"""
import math
import lab
import timing

H = lab.HOP


def raw(k):
    return [round(640*math.sin(math.tau*50*n/lab.FS)
                  +219*math.sin(math.tau*190*n/lab.FS))
            for n in range(k*H,(k+1)*H)]


def replay(cfg, late, policy):
    if policy not in ("unsafe","drop","copy"):
        raise ValueError("unknown policy")
    notices, rows = [], []
    count, prev, active = 0, None, False
    read_time = 0
    for k in range(20):
        ready = (k+1)*125
        read_time = max(read_time,ready+(180 if k in late else 0))
        _,overwritten,ok = timing.dma(read_time-ready)
        if not ok and policy=="drop":
            prev, count = None, 0
            continue
        block = raw(k)
        if not ok and policy=="unsafe":
            block[:overwritten] = raw(k+2)[:overwritten]
        # "copy" models a separate acquisition task saving a snapshot at block completion.
        if prev is not None:
            rec = lab.integer(cfg,lab.features(prev+block))
            rows.append((k,rec[0],rec[1],rec[4],rec[5]))
            count = count+1 if bool(rec[-1]) != active else 0
            if count==3:
                count = 0
                active = not active
                if active:
                    notices.append(k)
        prev = block
    return rows, notices


def main():
    model = lab.train(lab.dataset(lab.TRAIN_DEVICES))
    val = lab.dataset(lab.VALIDATION_DEVICES)
    t = lab.choose([(lab.floating(model,f),y) for f,y,*_ in val],[i/100 for i in range(1,100)])
    cfg,_ = lab.quantized(model,t)
    bursts = {4,5,6,12,13,14}
    for late,mode in ((set(),"unsafe"),({4},"unsafe"),(bursts,"unsafe"),
                      (bursts,"drop"),(bursts,"copy")):
        rows,notices = replay(cfg,late,mode)
        print("late",sorted(late),mode,len(rows),"windows; notices by last block",notices)
        if mode=="unsafe":
            print("last block, mad, diff, acc, hit",rows[2:8])


if __name__=="__main__":
    main()
