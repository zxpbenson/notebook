"""Reference DFT and a band-based detector. No hardware, no external libraries."""
import math
import lab

N, FS = lab.N, lab.FS
BOX = [1.] * N
HANN = [.5 - .5 * math.cos(math.tau*n/N) for n in range(N)]
BAND = range(40, 56)  # 160, 164, ..., 220 Hz


def basis(k):
    if not 0 <= k <= N//2:
        raise ValueError("bin outside the one-sided spectrum")
    return ([math.cos(math.tau*k*n/N) for n in range(N)],
            [-math.sin(math.tau*k*n/N) for n in range(N)])


TABLE = [basis(k) for k in range(N//2+1)]


def power(xw, k):
    """Squared magnitude of the unnormalized DFT, one bin."""
    if len(xw) != N or not 0 <= k <= N//2:
        raise ValueError("invalid window or bin")
    c, s = TABLE[k]
    re = sum(x*y for x,y in zip(xw,c))
    im = sum(x*y for x,y in zip(xw,s))
    return re*re + im*im


def amplitudes(x, w):
    if len(x) != N or len(w) != N or sum(w) == 0:
        raise ValueError("wrong window or zero coherent gain")
    xw = [a*b for a,b in zip(x,w)]
    return [(1 if k in (0,N//2) else 2)*math.sqrt(power(xw,k))/sum(w)
            for k in range(N//2+1)]


def band_rms(x):
    """One-sided, window-power-normalized root mean square over BAND."""
    if len(x) != N:
        raise ValueError("invalid length")
    mean = sum(x)/N
    xw = [(v-mean)*w for v,w in zip(x,HANN)]
    return math.sqrt(2 * sum(power(xw,k) for k in BAND)/(N * sum(w*w for w in HANN)))


def tone(f, amplitude=1000):
    return [amplitude*math.sin(math.tau*f*n/FS) for n in range(N)]


def main():
    for f in (192, 190, 700, 324):
        for name,w in (("box",BOX),("hann",HANN)):
            x = tone(f)
            spec = amplitudes(x,w)
            k = max(range(len(spec)), key=spec.__getitem__)
            print(f, name, "peak Hz",k*FS/N, "bins 176,188,192 Hz",
                  [round(spec[i],3) for i in (44,47,48)],
                  "band RMS",round(band_rms(x),3))
    print("max alias residual",max(abs(a+b) for a,b in zip(tone(700),tone(324))))
    # Frequency band fixed from generator design, threshold determined on validation only.
    def scores(devices):
        return [(band_rms(x),y) for _,y,x,_ in lab.dataset(devices)]
    val = scores(lab.VALIDATION_DEVICES)
    threshold = lab.choose(val,range(0,1001,5))
    print("RMS threshold",threshold,"validation",lab.confusion(val,threshold))
    # Fresh synthetic devices, outside the main experiment.
    fresh = lab.dataset(range(20,24))
    model = lab.train(lab.dataset(lab.TRAIN_DEVICES))
    val_lr = [(lab.floating(model,f),y) for f,y,*_ in lab.dataset(lab.VALIDATION_DEVICES)]
    lr_th = lab.choose(val_lr,[i/100 for i in range(1,100)])
    print("devices 20-23, LR",lab.confusion([(lab.floating(model,f),y)
          for f,y,*_ in fresh],lr_th),"band",lab.confusion([(band_rms(x),y)
          for _,y,x,_ in fresh],threshold))
    for hz in (192,240):
        x = [round(a+b) for a,b in zip(tone(48,640),tone(hz,450))]
        print("probe",hz,"LR",round(lab.floating(model,lab.features(x)),4),
              "band",round(band_rms(x),3))


if __name__ == "__main__":
    main()
