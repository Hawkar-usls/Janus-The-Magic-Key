import json,hashlib,urllib.request,urllib.error,pathlib,re,subprocess,time
root=pathlib.Path("research/magic-key-heritage/runtime");root.mkdir(parents=True,exist_ok=True)
idx=json.loads(pathlib.Path("heritage/INDEX.json").read_text(encoding="utf-8"))
rows=[r for r in idx["records"] if not r.get("local_path")]
out=[];terms=re.compile(r"(agent|model|prompt|instruction|activation|control|json)",re.I)
for r in rows:
 path=r["source_path"];url="https://raw.githubusercontent.com/Hawkar-usls/janus-meta-registry/"+idx["source_commit"]+"/"+path
 try:
  data=None
  for attempt in range(4):
   try:
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"JANUS-Magic-Key-archival-audit"}),timeout=25) as f: data=f.read(2000000)
    break
   except urllib.error.HTTPError as e:
    if e.code not in (429,500,502,503,504) or attempt==3:raise
    time.sleep(2*(attempt+1))
  if data is None:raise ValueError("empty_download")
  if len(data)!=r["bytes"]:raise ValueError("size_mismatch")
  blob="blob "+str(len(data))+"\0";actual=hashlib.sha1(blob.encode()+data).hexdigest()
  if actual!=r["git_blob_sha"]:raise ValueError("git_blob_sha_mismatch")
  target=root/"restored"/r["name"];target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
  matches=[{"line":i,"text":s[:180]} for i,s in enumerate(data.decode("utf-8","replace").splitlines(),1) if terms.search(s)][:12]
  out.append({"name":r["name"],"status":"VERIFIED","sha256":hashlib.sha256(data).hexdigest(),"git_blob_sha":actual,"size":len(data),"candidate_lines":matches})
 except Exception as e:out.append({"name":r["name"],"status":"HOLD","reason":str(e)[:100]})
receipt={"schema":"janus.magic_key.heritage_restoration.r1","source_commit":idx["source_commit"],"expected":len(rows),"verified":sum(x["status"]=="VERIFIED" for x in out),"records":out,"original_agent_control_receipt":"NOT_INDEPENDENTLY_VERIFIED","external_model_calls":0}
(root/"decision.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf-8")
print("verified",receipt["verified"],"of",receipt["expected"])
if receipt["verified"]!=len(rows):raise SystemExit(2)
