#!/usr/bin/env python3
"""Classical reversible-context sanity check on real immutable repository JSON, not a neural exam."""
import hashlib,json,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
files=["ORGAN_MANIFEST.json","ROADMAP.json","experiments/R1_ADAPTIVE_REPRESENTATION_PROTOCOL.json"]
def h(b):return hashlib.sha256(b).hexdigest()
rows=[]
for name in files:
    original=(root/name).read_bytes()
    json.loads(original)
    # Two reversible, equally sized representations, both preserve all information.
    variants=[original,original[::-1]]
    for variant_id,encoded in enumerate(variants):
        for cue in ("correct","shuffled","none"):
            # A deliberately fixed decoder, not a learned selector.
            chosen=variant_id if cue=="correct" else (1-variant_id if cue=="shuffled" else 0)
            recovered=encoded if chosen==0 else encoded[::-1]
            valid=False
            try:json.loads(recovered);valid=True
            except (ValueError,UnicodeDecodeError):pass
            rows.append(dict(source=name,source_sha256=h(original),encoding=variant_id,cue=cue,key_bits=1 if cue!="none" else 0,byte_exact=recovered==original,sha256_match=h(recovered)==h(original),json_valid=valid))
receipt=dict(schema="JANUS/MAGIC_KEY/R2_REVERSIBLE_CONTEXT_SANITY/v1",status="MECHANISM_ONLY_NO_INDEPENDENT_EXAM",sources=len(files),trials=len(rows),results=rows,limits=["Source and encoding known to evaluator; no heldout","Decoder is fixed not learned; no Native Model or AURA 5D","Reversing bytes is a classical bijection, not quantum locking","No stateful temporal memory tested","SHA-256 negative control remains in prior R2 run"],gates=dict(Ocean="HOLD",NativeLearning="NOT_RUN",SURVIVE="UNCHANGED",MAAT="UNCHANGED"))
(root/"r2-reversible-context-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
print(json.dumps(dict(trials=len(rows),correct=sum(x["byte_exact"] for x in rows if x["cue"]=="correct"),shuffled=sum(x["byte_exact"] for x in rows if x["cue"]=="shuffled"),none=sum(x["byte_exact"] for x in rows if x["cue"]=="none"))))
