"""Bounded, source-bound paired OpenRouter probe. No training or admission."""
import hashlib,json,os,time,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RUNS=(51805293981,51805650734)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def fetch(url,headers=None,data=None):
 req=urllib.request.Request(url,headers=headers or {},data=data)
 with urllib.request.urlopen(req,timeout=25) as res:return json.load(res)
def main():
 spec=json.loads((ROOT/"research/openrouter/magic_key_structured_outputs_probe_r1.json").read_text())
 out=ROOT/"research/openrouter/runtime";out.mkdir(parents=True,exist_ok=True)
 key=os.environ.get("OPENROUTER_API_KEY","");model=os.environ.get("OPENROUTER_MODEL","")
 receipts=[]
 for rid in RUNS:
  source=fetch(f"https://api.github.com/repos/Hawkar-usls/Janus-Demiurge/actions/runs/{rid}",{"Accept":"application/vnd.github+json"})
  if source["id"]!=rid or source["conclusion"]!="failure":raise ValueError("SOURCE_MISMATCH")
  fact={k:source[k] for k in ("id","run_attempt","head_sha","path","conclusion","created_at")}
  src_sha=digest(fact)
  shared={"source_id":str(rid),"source_sha256":src_sha,"source":fact}
  for arm in ("EXACT_BASELINE","MINIMAL_RELATION_CONSTRAINTS"):
   prompt=canonical(shared) if arm=="EXACT_BASELINE" else canonical({"identity":{"id":str(rid),"sha256":src_sha},"observed_run":fact,"relations":["identity.sha256 binds observed_run","conclusion is a workflow outcome, not model capability"]})
   rec={"source_id":str(rid),"source_sha256":src_sha,"arm":arm,"prompt_sha256":hashlib.sha256(prompt.encode()).hexdigest(),"status":"HOLD","reason":"NO_VERIFIED_OPENROUTER_FREE_MODEL_OR_SECRET","independent_exam":False,"promotion_authority":False}
   if key and model and model.endswith(":free"):
    payload={"model":model,"provider":{"require_parameters":True},"messages":[spec["request_template"]["messages"][0],{"role":"user","content":prompt}],"response_format":spec["request_template"]["response_format"],"stream":False,"max_tokens":350}
    started=time.monotonic()
    try:
     ans=fetch("https://openrouter.ai/api/v1/chat/completions",{"Authorization":"Bearer "+key,"Content-Type":"application/json"},canonical(payload).encode())
     rec["latency_ms"]=round((time.monotonic()-started)*1000)
     rec["usage"]=ans.get("usage",{})
     content=ans["choices"][0]["message"]["content"];value=json.loads(content)
     schema=spec["request_template"]["response_format"]["json_schema"]["schema"]
     valid=set(value)==set(schema["required"]) and all(isinstance(value[k],str) for k in schema["required"]) and all(value[k] in v["enum"] for k,v in schema["properties"].items() if "enum" in v)
     rec.update({"status":"OBSERVED" if valid else "HOLD","reason":"STRUCTURED_OUTPUT_VALID" if valid else "SCHEMA_MISMATCH","schema_valid":valid,"identity_preserved":value.get("source_id")==str(rid) and value.get("source_sha256")==src_sha,"output_sha256":digest(value)})
    except (urllib.error.HTTPError,urllib.error.URLError,ValueError,KeyError,IndexError) as e:rec["reason"]="PROVIDER_OR_SCHEMA_ERROR_"+type(e).__name__
   receipts.append(rec)
 for arm in ("EXACT_BASELINE","MINIMAL_RELATION_CONSTRAINTS"):
  rows=[x for x in receipts if x["arm"]==arm]
  (out/(arm.lower()+".json")).write_text(json.dumps({"schema":"janus.magic_key.paired_receipt.r1","arm":arm,"observations":rows,"sha256":digest(rows),"promotion_authority":False},indent=2)+"\n")
 summary={"schema":"janus.magic_key.paired_decision.r1","observations":len(receipts),"valid_pairs":sum(all(z["status"]=="OBSERVED" and z.get("identity_preserved") for z in receipts if z["source_id"]==str(r)) for r in RUNS),"decision":"HOLD","reason":"INDEPENDENT_SEMANTIC_EQUIVALENCE_AND_HELDOUT_EXAM_NOT_PROVEN","no_training":True,"no_promotion":True,"receipt_sha256s":{arm:digest([x for x in receipts if x["arm"]==arm]) for arm in ("EXACT_BASELINE","MINIMAL_RELATION_CONSTRAINTS")}}
 (out/"decision.json").write_text(json.dumps(summary,indent=2)+"\n");print(json.dumps(summary))
if __name__=="__main__":main()
