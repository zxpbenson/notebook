"""Encode blocks, run the C file reader and compare window- and event-level results."""
import argparse
import os
import struct
import subprocess
import lab
import stream

PACKET = struct.Struct("<I128h")


def run(exe, payload, code=0):
    path = lab.OUT / "replay.bin"
    path.write_bytes(payload)
    proc = subprocess.run([str(exe),str(path)],capture_output=True,text=True)
    if proc.returncode != code:
        raise AssertionError((proc.returncode,code,proc.stderr))
    return proc.stdout.splitlines()


def check(exe, cfg):
    blocks = list(stream.sample_blocks())
    payload = b"".join(PACKET.pack(seq,*x) for seq,x in blocks)
    first = payload[:PACKET.size]
    if run(exe,b"") or run(exe,first):
        raise AssertionError("a lone block must not produce a window")
    run(exe,first[:-1],2)
    run(exe,first*2,3)
    damaged = bytearray(payload[:PACKET.size*4])
    struct.pack_into("<h",damaged,PACKET.size+4,-32768)
    lines = run(exe,damaged)
    if lines[:2] != ["invalid 1","invalid 2"] or not lines[2].startswith("win 3 "):
        raise AssertionError(lines)
    print("edge cases: empty, lone, short, duplicate, rail invalidates 2 windows")
    lines = run(exe,payload)  # leave complete file for inspection
    actual = [tuple(map(int,s.split()[1:])) for s in lines if s.startswith("win ")]
    wanted = [(j,*lab.integer(cfg,lab.features(x+y))) for (i,x),(j,y)
              in zip(blocks,blocks[1:]) if j == i+1]
    gaps = [tuple(map(int,s.split()[1:])) for s in lines if s.startswith("gap ")]
    events = [int(s.split()[1]) for s in lines if s.startswith("event ")]
    times = [(i+1)/stream.HOPS_PER_SECOND for i in events]
    if actual != wanted or (len(actual),gaps,times) != stream.replay(cfg,3):
        raise AssertionError("C windows, gaps or event starts differ from Python")
    print(len(payload),"bytes",len(blocks),"blocks",len(actual),"exact windows",gaps)
    print("event block IDs",events,"seconds",times)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cc",default=os.getenv("CC","cc"))
    args = p.parse_args()
    model = lab.train(lab.dataset(lab.TRAIN_DEVICES))
    va = lab.dataset(lab.VALIDATION_DEVICES)
    threshold = lab.choose([(lab.floating(model,f),y) for f,y,*_ in va],
                           [i/100 for i in range(1,100)])
    cfg,_ = lab.quantized(model,threshold)
    lab.write_headers(cfg,lab.dataset(lab.TEST_DEVICES))
    exe = lab.OUT / ("reader.exe" if os.name=="nt" else "reader")
    subprocess.run([args.cc,"-std=c99","-Wall","-Wextra","-Werror","-O2",
                    "-I",str(lab.OUT),str(lab.HERE/"reader.c"),"-o",str(exe)],check=True)
    check(exe,cfg)


if __name__=="__main__":
    main()
