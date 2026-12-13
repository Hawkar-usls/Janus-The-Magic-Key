"""Local research validation, not truth/authorization verification."""
import hashlib,json,math,sys
from pathlib import Path
from datetime import datetime
from jsonschema import Draft202012Validator, FormatChecker
ROOT=Path(__file__).resolve().parents[1]
def strict_pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError("DUPLICATE_KEY")
        out[k]=v
    return out
def load(p):
    return json.loads(p.read_bytes(),object_pairs_hook=strict_pairs,parse_constant=lambda x: (_ for _ in ()).throw(ValueError("NONFINITE")))
def need(x,msg):
    if not x:raise ValueError(msg)
def pointer(doc,p):
    if p=="":return doc
    for x in p[1:].split("/"):
        k=x.replace("~1","/").replace("~0","~")
        doc=doc[int(k)] if isinstance(doc,list) else doc[k]
    return doc
def main():
    schema=load(ROOT/"schemas/epistemic_genome_r2.schema.json")
    record=load(ROOT/"examples/r1_real_epistemic_genome.json")
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema,format_checker=FormatChecker()).validate(record)
    claim=record["claim"]["id"]
    obs={x["id"] for x in record["evidence"]["observations"]}
    ce={x["id"] for x in record["evidence"]["counterexamples"]}
    assess={x["id"] for x in record["assessment"]}
    crit={x["id"] for x in record["future"]["criteria"]}
    preds={x["id"] for x in record["future"]["predictions"]}
    rel={x["id"] for x in record["relations"]}
    groups=[record["evidence"]["observations"],record["evidence"]["counterexamples"],record["assessment"],record["future"]["criteria"],record["future"]["predictions"],record["relations"]]
    ids=[claim]+[x["id"] for g in groups for x in g]
    need(len(ids)==len(set(ids)),"DUPLICATE_ID")
    need(set(record["claim"]["falsifiable_by"])<=crit,"CRITERIA")
    for x in record["assessment"]:
        need(x["claim_ref"]==claim and set(x["evidence_refs"])<=obs and set(x["criteria_refs"])<=crit,"ASSESSMENT_REFS")
        c=x["confidence"]
        need((c["value"] is None)==(c["scale"]=="unassigned"),"CONFIDENCE_SCALE")
        if c["value"] is not None:need(c["method"] and c["assessor"],"CONFIDENCE_METHOD")
        if c["calibration"]["status"]=="calibrated":need(c["calibration"]["reference"] is not None,"CALIBRATION_REF")
    for x in record["evidence"]["counterexamples"]:
        need(x["claim_ref"]==claim and set(x["evidence_refs"])<=obs and x["assessment_ref"] in assess,"COUNTEREXAMPLE_REFS")
    for x in record["relations"]:
        need(all(p["ref"] in set(ids) for p in x["participants"]),"RELATION_REF")
    for x in record["future"]["predictions"]:
        need(x["claim_ref"]==claim and x["criterion_ref"] in crit and set(x["evaluation_refs"])<=assess,"PREDICTION_REF")
        need(datetime.fromisoformat(x["issued_at"].replace("Z","+00:00"))<datetime.fromisoformat(x["deadline"].replace("Z","+00:00")),"PREDICTION_DEADLINE")
    for x in record["representation"]["transformations"]:
        if x["loss_status"]=="lossless_verified":need(x["verification_ref"],"LOSSLESS_RECEIPT")
    checks=0
    for x in record["evidence"]["observations"]:
        s=x["source"]; p=ROOT/"_registry"/s["path"];raw=p.read_bytes()
        need(hashlib.sha1(b"blob "+str(len(raw)).encode()+bytes([0])+raw).hexdigest()==s["blob"],"SOURCE_BLOB")
        val=pointer(load(p),s["pointer"])
        need(type(val) in (float,int) and math.isfinite(val) and val==x["quantity"]["value"],"SOURCE_VALUE")
        checks+=1
    print(json.dumps({"status":"PASS_LOCAL_CONTRACT","source_value_checks":checks,"local_ids":len(ids),"truth_verified":False,"authority_granted":False,"global_lineage_verified":False}))
if __name__=="__main__":main()
