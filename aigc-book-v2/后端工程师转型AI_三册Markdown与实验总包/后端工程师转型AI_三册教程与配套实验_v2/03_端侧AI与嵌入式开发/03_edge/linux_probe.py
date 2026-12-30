"""Optional Linux CPU experiment. Times include Python-C dispatch, not acquisition."""
from ctypes import CDLL, POINTER, c_size_t, c_int, c_int16, c_int32
import math
import os
from time import perf_counter_ns
import subprocess
import sys
import lab


def main():
    if not sys.platform.startswith("linux"):
        sys.exit("This optional probe targets a native Linux CPU")
    m = lab.train(lab.dataset(lab.TRAIN_DEVICES))
    val = lab.dataset(lab.VALIDATION_DEVICES)
    th = lab.choose([(lab.floating(m,f),y) for f,y,*_ in val],
                    [i/100 for i in range(1,100)])
    cfg,_ = lab.quantized(m,th)
    data = lab.dataset(lab.TEST_DEVICES)
    lab.write_headers(cfg,data)
    lib = lab.OUT / "libvib.so"
    subprocess.run([os.environ.get("CC","cc"),"-std=c99","-Wall","-Wextra","-Werror",
                    "-O3","-shared","-fPIC","-I",str(lab.OUT),str(lab.HERE/"entry.c"),
                    "-o",str(lib)],check=True)
    fn = CDLL(str(lib)).vib_predict
    fn.argtypes = (POINTER(c_int16),c_size_t,POINTER(c_int32),c_size_t)
    fn.restype = c_int
    raw = [(c_int16*lab.N)(*x) for _,_,x,_ in data]
    out = (c_int32*6)()
    for x,(f,*_) in zip(raw,data):
        if fn(x,lab.N,out,6) or tuple(out) != lab.integer(cfg,f):
            raise AssertionError("ABI or implementation mismatch")
    if fn(raw[0],lab.N,out,5) != -1:
        raise AssertionError("missing length check")
    print("Linux ctypes exact match",len(data))
    # Keep lookup/iteration common to both paths. Only the second converts 256 samples.
    inputs = list(zip(raw,[x for _,_,x,_ in data]))
    Array = c_int16*lab.N
    for convert in (False,True):
        timings = []
        for _ in range(50):
            for prepared,values in inputs:
                t0 = perf_counter_ns()
                x = Array(*values) if convert else prepared
                rc = fn(x,lab.N,out,6)
                timings.append(perf_counter_ns()-t0)
                if rc != 0:
                    raise AssertionError(rc)
        timings.sort()
        mode = "new buffer" if convert else "prebuilt"
        print(mode,"warm calls, including ctypes and timer overhead",len(timings))
        for p in (.5,.95,.99):
            print(f"p{round(p*100)} {timings[math.ceil(p*len(timings))-1]} ns")


if __name__ == "__main__":
    main()
