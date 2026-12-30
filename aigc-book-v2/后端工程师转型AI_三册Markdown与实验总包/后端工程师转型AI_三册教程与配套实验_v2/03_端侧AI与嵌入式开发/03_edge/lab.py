"""Synthetic vibration classification, Python training and C99 differential test."""
from __future__ import annotations
import argparse
from pathlib import Path
import math
import os
import random
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE / "generated"
N, FS, HOP = 256, 1024, 128
SEED = 104
TRAIN_DEVICES, VALIDATION_DEVICES, TEST_DEVICES = range(12), range(12,16), range(16,20)


def window(device, trial):
    """Independent windows. Label is the synthetic regime, not a diagnosed fault."""
    profile = random.Random(SEED * 1000 + device)
    gain, rpm_hz = profile.uniform(.85, 1.15), profile.uniform(44, 56)
    rng = random.Random(SEED * 1_000_000 + device * 1000 + trial)
    y = trial % 2
    amplitude = gain * rng.uniform(320, 1050)
    high = gain * (rng.uniform(180, 670) if y else rng.uniform(35, 270))
    high_hz, offset, noise = rng.uniform(168, 212), rng.uniform(-250, 250), rng.uniform(15, 85)
    p, q = rng.random()*math.tau, rng.random()*math.tau
    raw = [round(offset + amplitude*math.sin(math.tau*rpm_hz*i/FS+p)
                 + high*math.sin(math.tau*high_hz*i/FS+q)
                 + rng.gauss(0, noise)) for i in range(N)]
    return raw, y


def features(x):
    if len(x) != N or max(x) >= 32767 or min(x) <= -32768 or max(x) == min(x):
        raise ValueError("invalid window")
    total = sum(x)
    mad = sum(abs(N*v - total) for v in x) // (N*N)
    diff = sum(abs(b-a) for a, b in zip(x, x[1:])) // (N-1)
    return mad, diff


def dataset(devices):
    return [(features(x), y, x, d) for d in devices for x, y in
            (window(d, trial) for trial in range(80))]


def round_away(v):
    return -math.floor(.5-v) if v < 0 else math.floor(.5+v)


def norm(f, centers):
    return tuple((u-c)/256 for u, c in zip(f, centers))


def sigmoid(z):
    return 1/(1+math.exp(-z)) if z >= 0 else math.exp(z)/(1+math.exp(z))


def train(data, monitor=None):
    centers = [round_away(sum(f[j] for f, *_ in data)/len(data)) for j in (0, 1)]
    items = [(*norm(f, centers), y) for f, y, *_ in data]
    w0 = w1 = bias = 0.
    if monitor:
        monitor(0, (tuple(centers), (w0,w1), bias))
    for step in range(1,601):
        g0 = g1 = gb = 0.
        for a, b, y in items:
            err = sigmoid(a*w0 + b*w1 + bias) - y
            g0 += err*a
            g1 += err*b
            gb += err
        w0 -= .8*g0/len(items)
        w1 -= .8*g1/len(items)
        bias -= .8*gb/len(items)
        if monitor:
            monitor(step, (tuple(centers), (w0,w1), bias))
    return centers, (w0, w1), bias


def floating(model, f):
    centers, weights, bias = model
    return sigmoid(bias + sum(x*w for x, w in zip(norm(f, centers), weights)))


def confusion(pairs, threshold):
    cells = [0]*4
    for score, y in pairs:
        cells[y*2 + int(score >= threshold)] += 1
    return tuple(cells)  # TN FP FN TP


def choose(pairs, candidates):
    def cost(t):
        _, fp, fn, _ = confusion(pairs, t)
        return fp + 4*fn, fp, t
    return min(candidates, key=cost)


def quantized(model, threshold):
    centers, weights, bias = model
    sw = max(map(abs, weights))/127
    if not sw:
        raise ValueError("all weights are zero")
    w0, w1 = (round_away(w/sw) for w in weights)
    qb = round_away(bias*32/sw)
    tq = math.ceil(math.log(threshold/(1-threshold))*32/sw)
    if abs(qb)+2*127*127 >= 2**31 or abs(tq) >= 2**31:
        raise ValueError("int32 accumulator or threshold overflow")
    return dict(C0=centers[0], C1=centers[1], W0=w0, W1=w1, QB=qb, THRESHOLD_Q=tq), sw


def integer(config, f):
    def q(x):
        return max(-127, min(127, round_away(x/8)))
    a, b = q(f[0]-config["C0"]), q(f[1]-config["C1"])
    acc = config["QB"] + a*config["W0"] + b*config["W1"]
    return (*f, a, b, acc, int(acc >= config["THRESHOLD_Q"]))


def event_demo():
    # Scores above threshold are represented by 1. None = a missing/invalid window.
    trace = [0,1,1,None,1,1,1,1,0,0,1,0,0,0,1,1,1]
    active, counter, notices = False, 0, []
    for index, hit in enumerate(trace):
        if hit is None:
            counter = 0
            continue  # preserve active state, report bad data separately
        counter = counter+1 if bool(hit) != active else 0
        if counter == 3:
            active = not active
            counter = 0
            if active:
                notices.append(index)
    if notices != [6,16]:
        raise AssertionError(notices)
    print("event start indices (scripted, zero-based)", notices)


def write_headers(config, data):
    OUT.mkdir(exist_ok=True)
    defines = "".join(f"#define {k} ({v})\n" for k,v in config.items())
    (OUT/"model_data.h").write_text(defines, encoding="ascii")
    rows, expected = [], []
    for f, _, raw, _ in data[:6]:
        rows.append("{" + ",".join(map(str,raw)) + "}")
        expected.append("{" + ",".join(map(str,integer(config,f))) + "}")
    c = """#ifndef VIB_GOLDEN_H
#define VIB_GOLDEN_H
#include "edge_model.h"
static const int16_t samples[][WINDOW_SIZE] = {
""" + ",\n".join(rows) + """
};
static const int32_t expected_rows[][6] = {
""" + ",\n".join(expected) + """
};
static int check_golden(void)
{
    for (int i = 0; i < 6; ++i) {
        struct result r;
        const int32_t *e = expected_rows[i];
        if (predict(samples[i], WINDOW_SIZE, &r) != 0 ||
            r.mad != e[0] || r.diff != e[1] || r.q0 != e[2] ||
            r.q1 != e[3] || r.acc != e[4] || r.hit != e[5]) return i+1;
    }
    return 0;
}
#endif
"""
    (OUT/"golden.h").write_text(c, encoding="ascii")


def check_c(cc, data, expected):
    exe = OUT/("check.exe" if os.name == "nt" else "check")
    subprocess.run([cc,"-std=c99","-Wall","-Wextra","-Werror","-O2","-I",str(HERE),"-I",str(OUT),
                    str(HERE/"check.c"),"-o",str(exe)], check=True)
    stdinput = "".join(" ".join(map(str,raw))+"\n" for _,_,raw,_ in data)
    result = subprocess.run([str(exe)],input=stdinput,text=True,capture_output=True,check=True)
    rows = [tuple(map(int,line.split())) for line in result.stdout.splitlines()]
    if len(rows) != len(expected):
        raise AssertionError((len(rows),len(expected)))
    for i, (actual,wanted) in enumerate(zip(rows,expected)):
        if actual != wanted:
            raise AssertionError(f"case={i} C={actual} Python={wanted}")
    print(f"C99 exact match {len(rows)}/{len(expected)} + edge cases + 6 firmware vectors")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--python-only", action="store_true")
    p.add_argument("--cc", default=os.getenv("CC","cc"), help="one executable name or path")
    args = p.parse_args()
    tr, va, te = dataset(TRAIN_DEVICES),dataset(VALIDATION_DEVICES),dataset(TEST_DEVICES)
    model = train(tr)
    base = choose([(f[0],y) for f,y,*_ in va],range(0,1001,5))
    diff_base = choose([(f[1],y) for f,y,*_ in va],range(0,1001,5))
    threshold = choose([(floating(model,f),y) for f,y,*_ in va],[i/100 for i in range(1,100)])
    config, sw = quantized(model,threshold)
    write_headers(config,te)
    floats = [(floating(model,f),y) for f,y,*_ in te]
    rows = [integer(config,f) for f,*_ in te]
    print("train/validation/test",len(tr),len(va),len(te))
    print("model", model, "weight_scale", sw)
    print("MAD threshold",base,"DIFF threshold",diff_base,"score threshold",threshold)
    print(config)
    print("counts in order TN FP FN TP")
    print("MAD    ",confusion([(f[0],y) for f,y,*_ in te],base))
    print("DIFF   ",confusion([(f[1],y) for f,y,*_ in te],diff_base))
    print("float  ",confusion(floats,threshold))
    print("integer",confusion([(r[5],y) for r,(_,y) in zip(rows,floats)],1))
    mismatch = [i for i,(r,(s,_)) in enumerate(zip(rows,floats)) if r[5] != int(s>=threshold)]
    print("flip count",len(mismatch),"first indices",mismatch[:5])
    for i in [0]+mismatch[:1]:
        print("row",i,"features, q, acc, hit",rows[i],"float, label",floats[i])
    event_demo()
    if args.python_only:
        print("C99 comparison skipped by request")
    elif not shutil.which(args.cc):
        sys.exit("No compiler found. Use --cc gcc, --cc clang or --python-only")
    else:
        check_c(args.cc,te,rows)


if __name__ == "__main__":
    main()
