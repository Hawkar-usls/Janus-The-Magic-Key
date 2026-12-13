"""R1 bounded real metadata representation experiment; pure Python, no external APIs."""
import datetime as dt
import hashlib
import json
import math
import random
import statistics
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ARMS=("raw_json_byte_histogram","typed_field_hash","hybrid")
SEEDS=(241,242,243)
D=64
H=12
EPOCHS=18

def stamp(x):
    return dt.datetime.fromisoformat(x.replace("Z","+00:00"))

def target(r):
    return max(0.0,(stamp(r["updated_at"])-stamp(r["run_started_at"])).total_seconds())

def features(r,arm):
    f=[0.0]*D
    def raw(offset,size):
        for b in json.dumps({k:r[k] for k in ("name","event")},sort_keys=True,separators=(",",":")).encode():
            f[offset+b%size]+=1
        z=sum(f[offset:offset+size])
        if z:
            for j in range(offset,offset+size): f[j]/=z
    def typed(offset,size):
        for k in ("name","event"):
            token=(k+"="+r[k]).encode()
            j=int.from_bytes(hashlib.sha256(token).digest()[:4],"big")%size
            f[offset+j]+=0.5
    if arm==ARMS[0]:raw(0,D)
    elif arm==ARMS[1]:typed(0,D)
    else:raw(0,D//2);typed(D//2,D//2)
    return f

def train(rows,arm,seed):
    rng=random.Random(seed)
    w=[[rng.uniform(-.2,.2) for _ in range(D)] for _ in range(H)]
    b=[0.0]*H
    v=[rng.uniform(-.2,.2) for _ in range(H)]
    mu=statistics.mean(math.log1p(target(r)) for r in rows)
    c=0.0
    data=[(features(r,arm),math.log1p(target(r))-mu) for r in rows]
    def forward(x):
        h=[math.tanh(sum(a*z for a,z in zip(row,x))+q) for row,q in zip(w,b)]
        return h,sum(a*z for a,z in zip(v,h))+c
    steps=0
    for _ in range(EPOCHS):
        rng.shuffle(data)
        for x,y in data:
            h,p=forward(x);g=max(-4,min(4,p-y));old=v[:];lr=.018
            for j in range(H):
                v[j]-=lr*g*h[j]
                grad=g*old[j]*(1-h[j]**2)
                b[j]-=lr*grad
                for k,z in enumerate(x):w[j][k]-=lr*grad*z
            c-=lr*g;steps+=1
    def predict(r):
        p=forward(features(r,arm))[1]+mu
        return max(0,math.expm1(max(0,min(15,p))))
    return predict,steps

def mae(pred,rows):
    return statistics.mean(abs(p-target(r)) for p,r in zip(pred,rows))

def main():
    path=ROOT/"data/r1_workflow_observations.json"
    raw=path.read_bytes()
    obj=json.loads(raw)
    rows=sorted(obj["observations"],key=lambda r:(r["created_at"],r["id"]))
    assert len(rows)==len({r["id"] for r in rows})
    rows=[r for r in rows if r["status"]=="completed" and r["run_started_at"] and r["updated_at"] and stamp(r["updated_at"])>=stamp(r["run_started_at"])]
    n=len(rows); a=int(n*.6);b=int(n*.8)
    trainrows=[r for r in rows[:a] if stamp(r["updated_at"])<stamp(rows[a]["created_at"])]
    dev=[r for r in rows[a:b] if stamp(r["updated_at"])<stamp(rows[b]["created_at"])]
    held=rows[b:]
    assert min(map(len,(trainrows,dev,held)))>=20
    assert max(stamp(r["updated_at"]) for r in trainrows)<min(stamp(r["created_at"]) for r in dev)
    assert max(stamp(r["updated_at"]) for r in dev)<min(stamp(r["created_at"]) for r in held)
    results=[]
    for seed in SEEDS:
        t=time.process_time();models={};steps=0
        for arm in ARMS:
            models[arm],s=train(trainrows,arm,seed);steps+=s
        dp={arm:[models[arm](r) for r in dev] for arm in ARMS}
        ds={arm:mae(p,dev) for arm,p in dp.items()}
        global_arm=min(ARMS,key=lambda a:(ds[a],a))
        policy={}
        for name in sorted({r["name"] for r in dev}):
            ix=[i for i,r in enumerate(dev) if r["name"]==name]
            if len(ix)>=5:
                policy[name]=min(ARMS,key=lambda a:(statistics.mean(abs(dp[a][i]-target(dev[i])) for i in ix),a))
        # Selection is frozen before computing any heldout prediction or score.
        chosen=[policy.get(r["name"],global_arm) for r in held]
        adaptive=[models[a](r) for a,r in zip(chosen,held)]
        hp={arm:[models[arm](r) for r in held] for arm in ARMS}
        med=statistics.median(target(r) for r in trainrows)
        results.append({"seed":seed,"updates":steps,"global_arm":global_arm,"policy":policy,
           "selected_counts":{a:chosen.count(a) for a in ARMS},"dev_mae_seconds":ds,
           "held_mae_seconds":{**{a:mae(p,held) for a,p in hp.items()},
              "adaptive":mae(adaptive,held),"global_selected":mae(hp[global_arm],held),"median_control":mae([med]*len(held),held)},
           "all_training_selection_evaluation_cpu_seconds":time.process_time()-t})
    result={"status":"RESEARCH_ONLY","snapshot_sha256":hashlib.sha256(raw).hexdigest(),"counts":{"train":len(trainrows),"dev":len(dev),"held":len(held),"purged":n-len(trainrows)-len(dev)-len(held)},"parameters_per_agent":H*D+H+H+1,"rows":results,
    "means":{k:statistics.mean(r["held_mae_seconds"][k] for r in results) for k in results[0]["held_mae_seconds"]},
    "updates":sum(r["updates"] for r in results),"production_admission":False,"gs_delta":0}
    print("MAGIC_KEY_R1_RESULT "+json.dumps(result,sort_keys=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
