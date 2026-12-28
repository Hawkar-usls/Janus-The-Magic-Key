#!/usr/bin/env python3
"""Read-only R2 temporal retrieval mechanism test on existing real repository documents."""
import hashlib, json, pathlib, time
ROOT=pathlib.Path(__file__).resolve().parents[1]
FILES=["README.md","ORGAN_MANIFEST.json","ROADMAP.json","experiments/R1_ADAPTIVE_REPRESENTATION_PROTOCOL.json"]
QUERIES=[("organ","Structural Intelligence Organ"),("status","HERITAGE_BOOTSTRAP"),("gateway","KEY_ONLY"),("roadmap","REPRESENTATION INTELLIGENCE"),("holdout","chronological 60/20/20")]
def digest(b): return hashlib.sha256(b).hexdigest()
def order(s,mode):
    if mode=="forward": return s
    if mode=="reverse": return s[::-1]
    middle=(len(s)-1)//2
    return sorted(s,key=lambda i:(abs(i-middle),i))
def main():
    sources={p:(ROOT/p).read_bytes() for p in FILES}
    index={digest(v):v for v in sources.values()}
    # All answers are fixed before execution; this is NOT a blinded or neural exam.
    answer_sources={q:next((p for p,b in sources.items() if answer.encode() in b),None) for q,answer in QUERIES}
    assert all(answer_sources.values()),answer_sources
    events=[]
    start=time.monotonic()
    for tick in range(11):
        while time.monotonic()-start<tick: time.sleep(min(.02,max(0,tick-(time.monotonic()-start))))
        for direction in ("forward","reverse","center_out"):
            for representation in ("raw","digest_only","digest_lookup"):
                for cue in ("none","typed","random"):
                    hits=0; lookups=0
                    for q,answer in QUERIES:
                        candidates=list(sources)
                        if cue=="typed":
                            candidates=[answer_sources[q]] # oracle-like selector: upper bound, NOT independently learned
                        elif cue=="random":
                            candidates=[FILES[int(digest(q.encode())[:8],16)%len(FILES)]]
                        for i in order(list(range(len(candidates))),direction):
                            p=candidates[i]; b=sources[p]
                            view=b if representation=="raw" else digest(b).encode()
                            if representation=="digest_lookup":
                                view=index[view.decode()];lookups+=1
                            if answer.encode() in view:
                                hits+=1;break
                    events.append(dict(tick=tick,direction=direction,representation=representation,cue=cue,hits=hits,total=len(QUERIES),lookups=lookups))
    receipt=dict(schema="JANUS/MAGIC_KEY/R2_TEMPORAL_MECHANISM_RECEIPT/v1",status="MECHANISM_ONLY_NOT_INDEPENDENT_EXAM",source_sha256={p:digest(b) for p,b in sources.items()},elapsed_seconds=round(time.monotonic()-start,6),events=events,limitations=["Known answers, not sealed holdout","Typed cue uses oracle source mapping; cannot claim learned improvement","Deterministic literal search, not AURA 5D or Native Model","Repeated source reading, no independent stateful model memory","No SHA-256 inversion"],ocean_admitted=False,native_training=False,survive_maat_unchanged=True)
    out=ROOT/"r2-temporal-receipt.json"
    out.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(dict(status=receipt["status"],events=len(events),elapsed_seconds=receipt["elapsed_seconds"],summary={r:sorted({e["hits"] for e in events if e["representation"]==r}) for r in ("raw","digest_only","digest_lookup")}),indent=2))
if __name__=="__main__":main()
