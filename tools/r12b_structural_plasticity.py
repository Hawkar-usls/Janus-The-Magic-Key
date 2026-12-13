"""Research-only structural plasticity experiment using original native backbone and CNN."""
import collections
import hashlib
import importlib.util
import json
import random
import statistics
import sys
import time
from pathlib import Path
import torch
import torch.nn.functional as F

ROOT=Path(__file__).resolve().parents[1]
P=json.loads((ROOT/"experiments/R12B_STRUCTURAL_PLASTICITY_PROTOCOL.json").read_text())
NATIVE=ROOT/"_native"
sys.path.insert(0,str(NATIVE))
sys.path.insert(0,str(NATIVE/"tools"))
from janus_model.train_registry import load_checkpoint, maat_guarded_step
from janus_model.model import ByteTokenizer
from json_structural_intelligence_r12 import Candidate, fields, parse, encode, kind, resolve, tensor, metrics, TYPES

def require(c,s):
    if not c: raise ValueError(s)

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes([0])+raw).hexdigest()

def sha(raw): return hashlib.sha256(raw).hexdigest()

def bounded(s,n):
    ids=ByteTokenizer.encode(s)
    if len(ids)<=n:return ids
    # Explicit omission marker; preserve first and last bytes of this channel.
    return ids[:(n-1)//2]+[ByteTokenizer.EOS]+ids[-(n//2):]

def adaptive(row):
    ctx=json.loads(row["context"])
    parts=ctx["parent"].split("/")[1:]
    # Keep the structural endpoints and depth independently of sibling volume.
    # Every channel is separately delimited by EOS; padding is BOS.
    channels=[
       ("D:"+str(ctx["depth"])+";N:"+str(len(parts)),12),
       ("R:"+parts[0] if parts else "R:",12),
       ("P:"+"/".join(parts[-2:]),22),
       ("S:"+encode(sorted(ctx["siblings"])),19),
       ("K:"+row["key"],26)]
    ids=[]
    for s,n in channels:
        v=bounded(s,n-1)
        ids.extend([ByteTokenizer.BOS]*(n-1-len(v))+v+[ByteTokenizer.EOS])
    return [ByteTokenizer.BOS]*(96-len(ids))+ids

def legacy(row): return tensor(row,"structure")

def main():
    torch.set_num_threads(1)
    raw=(NATIVE/P["parent"]["path"]).read_bytes()
    require(blob(raw)==P["parent"]["blob"] and len(raw)==P["parent"]["bytes"],"PARENT_PIN")
    ps=sha(raw)
    for path,key in [(P["original"]["adapter"],"adapter_blob"),("janus_model/model.py","model_blob"),("janus_model/train_registry.py","train_registry_blob")]:
        require(blob((NATIVE/path).read_bytes())==P["original"][key],"CODE_PIN")
    ds={k:[] for k in ("train","dev","held")}
    seen=set(); info=[]
    for rec in P["registry"]["sources"]:
        raw=(ROOT/"_registry"/rec["path"]).read_bytes()
        require(blob(raw)==rec["blob"] and len(raw)==rec["size"],"DATA_PIN")
        doc=parse(raw); canon=sha(encode(doc).encode())
        require(canon not in seen,"DUPLICATE_DOCUMENT");seen.add(canon)
        rows=fields(doc)
        for r in rows:
            require(kind(resolve(doc,r["pointer"]))==r["type"],"POINTER_TYPE")
            r["document"]=rec["path"]
        ds[rec["split"]].extend(rows)
        info.append({"path":rec["path"],"split":rec["split"],"fields":len(rows),"sha256":sha(raw)})
    require(all(ds.values()),"EMPTY_SPLIT")
    train=ds["train"]
    prior=collections.Counter(r["type"] for r in train)
    key=collections.defaultdict(collections.Counter)
    paths=collections.defaultdict(collections.Counter)
    for r in train:
        key[r["key"]][r["type"]]+=1
        paths[r["path_pattern"]][r["type"]]+=1
    for rr in ds.values():
        for r in rr:r["key_seen"]=r["key"] in key
    def rule(rr,mode):
        pp=[]
        for r in rr:
            counts=key.get(r["key"],prior)
            if mode=="path":counts=paths.get(r["path_pattern"],counts)
            t=torch.tensor([counts[i]+.5 for i in range(6)])
            pp.append(t/t.sum())
        return metrics(torch.stack(pp),rr)
    out=ROOT/"research_output";out.mkdir(exist_ok=True)
    rows=[]; total=0
    for seed in P["seeds"]:
        for name,representation in [("legacy_suffix",legacy),("adaptive_channels",adaptive)]:
            torch.manual_seed(seed)
            base,_=load_checkpoint(NATIVE/P["parent"]["path"],expected_sha256=ps)
            require(base.config.context_length>=96,"CTX")
            m=Candidate(base,True)
            before={k:v.detach().clone() for k,v in base.state_dict().items()}
            params=[v for v in m.parameters() if v.requires_grad]
            opt=torch.optim.AdamW(params,lr=.0003)
            tensors={k:torch.tensor([representation(r) for r in rr]) for k,rr in ds.items()}
            targets=torch.tensor([r["type"] for r in train])
            def evaluate(group):
                m.eval()
                with torch.no_grad():
                    prob=torch.cat([torch.softmax(m(t),dim=-1) for t in tensors[group].split(8)])
                return metrics(prob,ds[group])
            initial=evaluate("dev")
            start=time.process_time()
            rng=random.Random(seed)
            for step in range(1,P["steps"]+1):
                ix=rng.choices(range(len(train)),k=P["batch"])
                m.train(); z=m(tensors["train"][ix])
                loss=F.cross_entropy(z,targets[ix])
                maat_guarded_step(m,opt,z,loss,step)
                total+=1
            cpu=time.process_time()-start
            require(all(torch.equal(v,base.state_dict()[k]) for k,v in before.items()),"FROZEN_BACKBONE")
            dev=evaluate("dev")
            # Held data are scored only after training; no updates follow.
            held=evaluate("held")
            dest=out/f"{seed}-{name}.pt"
            torch.save({"schema":"janus.magic_key.structural_research.v1","parent_sha256":ps,
                        "adapter":m.model.adapter.state_dict(),"head":m.head.state_dict(),
                        "optimizer":opt.state_dict(),"seed":seed,"steps":P["steps"],"representation":name,
                        "research_only":True},dest)
            record={"seed":seed,"arm":name,"initial_dev":initial,"dev":dev,"held":held,
                     "cpu_seconds":cpu,"parameters":sum(v.numel() for v in params),
                     "checkpoint_sha256":sha(dest.read_bytes()),"backbone_unchanged":True}
            rows.append(record)
            print("MK_R12B_ARM "+json.dumps({"seed":seed,"arm":name,"held_balanced_accuracy":held["balanced_accuracy"],"held_nll":held["nll"]}),flush=True)
    result={"status":"RESEARCH_ONLY","parent_sha256":ps,"documents":info,
            "class_counts":{k:{TYPES[i]:sum(r["type"]==i for r in rr) for i in range(6)} for k,rr in ds.items()},
            "missing_train_classes":[TYPES[i] for i in range(6) if not prior[i]],
            "counts":{k:len(rr) for k,rr in ds.items()},
            "baseline":{k:{mode:rule(ds[k],mode) for mode in ("key","path")} for k in ("dev","held")},
            "rows":rows,"updates":total,"production_admission":False,"gs_delta":0,
            "means":{arm:{metric:statistics.mean(r["held"][metric] for r in rows if r["arm"]==arm)
                for metric in ("balanced_accuracy","accuracy","nll","macro_nll")} for arm in P["arms"]}}
    (out/"result.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("MK_R12B_RESULT "+json.dumps({k:v for k,v in result.items() if k not in ("rows","documents","baseline")},allow_nan=False),flush=True)
    print("MK_R12B_BASELINES "+json.dumps({k:{m:{x:v[x] for x in ("accuracy","balanced_accuracy","nll","macro_nll")} for m,v in group.items()} for k,group in result["baseline"].items()}),flush=True)

if __name__=="__main__":main()
