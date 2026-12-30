"""Trace gradients, thresholds, integer rounding and a firmware test case."""
import math
import lab


def main():
    tr, va, te = map(lab.dataset,(lab.TRAIN_DEVICES,lab.VALIDATION_DEVICES,lab.TEST_DEVICES))
    model = lab.train(tr)
    centers, weights, bias = model
    # Repeat training via the same implementation, saving selected checkpoints.
    def report(step, params):
        if step in {0,1,10,100,600}:
            def entropy(rows):
                # log(1+exp(z)) - y*z, written stably.
                losses = []
                for f,y,*_ in rows:
                    a,b = lab.norm(f,params[0])
                    z = a*params[1][0] + b*params[1][1] + params[2]
                    losses.append(max(0,z)-y*z+math.log1p(math.exp(-abs(z))))
                return sum(losses)/len(rows)
            print(step, "params", [round(x,6) for x in (*params[1],params[2])],
                  "loss train/validation",round(entropy(tr),6),round(entropy(va),6))
    if lab.train(tr,report) != model:
        raise AssertionError("monitor changed training")
    pairs = [(lab.floating(model,f),y) for f,y,*_ in va]
    threshold = lab.choose(pairs,[i/100 for i in range(1,100)])
    for t in (.1,.2,.21,.22,.23,.5):
        tn,fp,fn,tp = lab.confusion(pairs,t)
        print("validation",t,(tn,fp,fn,tp),"cost",fp+4*fn)
    cfg, sw = lab.quantized(model,threshold)
    for i,(f,y,x,d) in enumerate(te):
        p = lab.floating(model,f)
        *_,u,v,acc,hit = lab.integer(cfg,f)
        if i == 74:
            total = sum(x)
            print("raw",x[:5],"sum",total,"dev",sum(abs(lab.N*a-total) for a in x),
                  "delta",sum(abs(b-a) for a,b in zip(x,x[1:])))
            a,b = lab.norm(f,centers)
            print("z: original, inputs rounded, all rounded, boundary",
                  [round(z,7) for z in (weights[0]*a+weights[1]*b+bias,
                   (weights[0]*u+weights[1]*v)/32+bias,
                   acc*sw/32,math.log(threshold/(1-threshold)))])
        if int(p>=threshold) != hit:
            print("flip",i,"device",d,"label",y,"p",round(p,6),"acc",acc,"hit",hit)


if __name__ == "__main__":
    main()
