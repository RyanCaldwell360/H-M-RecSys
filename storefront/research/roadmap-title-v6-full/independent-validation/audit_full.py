"""Independent all-entry title V6 source+asset validation, no candidate generation.
Source-only; freezes manual audit packet disjoint from earlier title samples.
"""
import csv,gzip,json,hashlib,re
from collections import defaultdict,Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent;FULL=HERE.parent;ROOT=FULL.parent
SRC=ROOT/"source/articles.csv";BASE=ROOT/"baseline/v12/public/data/shop-bits";CURRENT=ROOT/".sites-checkout/public/data/shop-bits"
def sha(x):return hashlib.sha256(x).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()
def read(p):return json.loads(p.read_text())
def gzread(p):return json.loads(gzip.decompress(p.read_bytes()))
def chain(index):
 hashes=[(f.name,sha(f.read_bytes())) for f in sorted(index.glob("products-*.json.gz"),key=lambda f:int(f.name.split("-")[1].split(".")[0]))]
 return sha(json.dumps(hashes,separators=(",",":")).encode()),hashes
def save(name,x):(HERE/name).write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")

# Independently specified risk scans, not assertions of semantic gold labels.
PACK=re.compile(r"(?<![a-z0-9])(?:\d+|two|three|four|five|six|seven|eight|nine|ten)\s*[- ]?\s*(?:pack|pk|pck|pce|pcs|pieces?|pairs?|p)\b|\b(?:multi[- ]?pack|pack of|set|kit|duo|trio|bundle)\b",re.I)
COMPOUND=re.compile(r"\b(?:set (?:with|of)|(?:two|three|four|five|six|seven|eight|nine|ten|\d+)\s*[- ]?piece|pack of|matching (?:dress|hat|shirt|trousers|shorts|top|t[- ]shirt|leggings|sweater|cardigan|flannel|bib|toy|jacket|bag|scarf|tie|bow tie)|(?:with|and)\s+(?:a\s+|an\s+)?(?:detachable\s+)?(?:bow tie|neck tie|waistcoat)|(?:includes?|supplied with|comes with)\s+(?:a\s+|an\s+)?(?:matching\s+)?(?:hat|top|bag|toy|t[- ]shirt|bow tie|trousers|sweater|socks|shorts|dress|jacket|scarf))\b",re.I)
SPECIAL=re.compile(r"\b(?:maternity|nursing|costume|fancy dress|dance costume|sports?|swim(?:wear|ming|suit)?|functional|waterproof|water[- ]repellent|windproof|ski(?:ing)?|pool shoes|aquatic)\b",re.I)
PRICE=re.compile(r"\b\d+[.,]\d{1,2}\b|\d+\s*:-|[$€£¥]|\bprice\b",re.I)
SLEEVE=re.compile(r"(?<![\w/])(?:l\s*/\s*s|s\s*/\s*s|ls|ss)(?![\w/])",re.I)
SLEEVE_TEXT={"long":re.compile(r"\blong[- ]sleeved\b|\blong(?:\s+(?:raglan|puff|balloon|wide))? sleeves\b",re.I),"short":re.compile(r"\bshort[- ]sleeved\b|\bshort(?:\s+(?:raglan|puff|balloon|frilled))? sleeves\b",re.I)}
PLURAL=re.compile(r"\b(?:bras|bralettes|bodysuits|tops|dresses|shirts|t[- ]shirts|sweaters|jumpers|pullovers|jackets|coats|cardigans|blouses|hoodies|skirts|playsuits|jumpsuits|swimsuits|bags|scarves)\b",re.I)
FORBIDDEN_OUTPUT=re.compile(r"\b(?:pack|set|kit|duo|trio|bundle|waterproof|water[- ]repellent|windproof|maternity|nursing|sports?|swimwear|functional)\b|\d|[$€£¥™®©]",re.I)
def plain(s,maxlen):return isinstance(s,str) and 0<len(s)<=maxlen and s==s.strip() and not re.search(r"[<>\x00-\x1f\x7f]",s)
def title_from_evidence(ev):
 noun=[e for e in ev if e["dimension"]=="noun"];mods=[e for e in ev if e["dimension"]!="noun"]
 if len(noun)!=1 or not mods:return None
 if len(mods)==1 and mods[0]["dimension"]=="sleeve_length":
   return mods[0]["value"].capitalize()+"-sleeve "+noun[0]["value"]
 text=" ".join([m["value"] for m in mods]+[noun[0]["value"]])
 return text[0].upper()+text[1:]
def verify_evidence(row,r,fail,flags):
 aid=row["article_id"];desc=r["detail_desc"];fields=row["fields"];ev=row["evidence"]
 for e in ev:
    if type(e.get("start")) is not int or type(e.get("end")) is not int or not 0<=e["start"]<e["end"]<=len(desc) or desc[e["start"]:e["end"]]!=e["text"]:fail.append([aid,"literal span"])
 if "descriptor" in fields:
    title=fields["descriptor"]
    if set(fields)!={"descriptor"} or not plain(title,100) or title_from_evidence(ev)!=title:fail.append([aid,"descriptor/evidence serialization mismatch"])
    if FORBIDDEN_OUTPUT.search(title):flags.append([aid,"forbidden output lexeme",title])
    for e in ev:
      if e["dimension"]=="noun" and PLURAL.search(e["text"]):flags.append([aid,"uncertain plural noun",e["text"]])
 elif "sleeve" in fields:
    if set(fields)!={"readableStyle","sleeve"} or fields["sleeve"] not in {"long","short"} or not plain(fields["readableStyle"],200) or not ev or any(e["dimension"]!="sleeve_length" or e["value"]!=fields["sleeve"] or not SLEEVE_TEXT[fields["sleeve"]].search(e["text"]) for e in ev):fail.append([aid,"sleeve field mismatch"])
    # Reconstruct only the source LS/SS expansions; never alter any other raw style characters.
    def replace(m):
      token=re.sub(r"[/\s]","",m.group()).lower();v="long" if token=="ls" else "short"
      return v.capitalize()+"-sleeve" if v==fields["sleeve"] else m.group()
    if SLEEVE.sub(replace,row["sourceStyle"])!=fields["readableStyle"]:fail.append([aid,"not exact sleeve-only transformation"])
 else:fail.append([aid,"unexpected fields"])
 if PACK.search(row["sourceStyle"]) or COMPOUND.search(desc) or SPECIAL.search(desc) or PRICE.search(row["sourceStyle"]):flags.append([aid,"potential quantity/specialized/price source",row["sourceStyle"],desc[:140]])

def main():
 receipt=read(FULL/"full-receipt.json");cfg=read(FULL/"run-config.json");assert receipt["config"]==cfg
 fail=[];flags=[]
 if sha(SRC.read_bytes())!=cfg["source_sha256"]:fail.append(["source hash"])
 if sha((FULL/"generate.py").read_bytes())!=cfg["generator_sha256"]:fail.append(["generator hash"])
 for path,dig in cfg["rule_hashes"].items():
    if sha((ROOT/path).read_bytes())!=dig:fail.append(["rule hash",path])
 if sha(canon(cfg))[:16]!=receipt["runid"] or sha(canon(cfg["policy"]))!=cfg["policy_sha256"] or sha(canon({"rules":cfg["rule_hashes"],"policy":cfg["policy"]}))!=cfg["candidateVersion"]:fail.append(["config pin"])
 if sha((ROOT/"title-pilot-v6/independent-variant-ux-summary.json").read_bytes())!=cfg["auditSha256"]:fail.append(["audit hash"])
 bchain,bfiles=chain(BASE);cchain,cfiles=chain(CURRENT)
 if bchain!=cfg["sourceSnapshotSha256"] or cchain!=bchain or bfiles!=cfiles:fail.append(["source shard chain/diff"])
 ids=gzread(BASE/"ids.json.gz");curids=gzread(CURRENT/"ids.json.gz")
 if ids!=curids or sha((BASE/"ids.json.gz").read_bytes())!=cfg["ids_gzip_sha256"] or sha((CURRENT/"ids.json.gz").read_bytes())!=cfg["ids_gzip_sha256"]:fail.append(["ids mismatch"])
 source={r["article_id"]:r for r in csv.DictReader(SRC.open())};ordmap={aid:i for i,aid in enumerate(ids)}
 assert len(source)==len(ids)==len(ordmap)==105542 and set(source)==set(ids)
 indexed={}
 for fname,_ in bfiles:
    n=int(fname.split("-")[1].split(".")[0])
    for j,p in enumerate(gzread(BASE/fname)):
        aid=p["id"]
        if aid!=ids[n*32+j] or aid in indexed:fail.append([aid,"index ordinal duplicate"])
        indexed[aid]=p
        r=source[aid]
        if p["productCode"]!=r["product_code"] or p["type"]!=r["product_type_name"] or p["description"]!=r["detail_desc"] or p.get("sourceName",p["name"])!=r["prod_name"]:fail.append([aid,"index source mismatch"])
 rows={};families=defaultdict(list);cp_receipts=[];proposed={};counts=Counter()
 for key in (f"{x:02x}" for x in range(256)):
    rec=read(FULL/"checkpoints"/(key+".receipt.json"));b=(FULL/"checkpoints"/(key+".jsonl.gz")).read_bytes();raw=gzip.decompress(b)
    if rec["runid"]!=receipt["runid"] or rec["bucket"]!=key or rec["gzip_sha256"]!=sha(b) or rec["raw_sha256"]!=sha(raw) or rec["status"]!="complete":fail.append([key,"cp digest"])
    cp_receipts.append(rec);rs=[json.loads(x) for x in raw.splitlines()]
    if b"".join(canon(x)+b"\n" for x in rs)!=raw:fail.append([key,"cp canonical bytes"])
    iids=sorted(x["article_id"] for x in rs)
    inputhash=sha(canon([(i,source[i]["prod_name"],source[i]["detail_desc"],source[i]["product_type_name"]) for i in iids]))
    if rec["article_count"]!=len(rs) or rec["family_count"]!=len({x["productCode"] for x in rs}) or rec["proposed_articles"]!=sum(x["status"]=="proposed" for x in rs) or rec["input_sha256"]!=inputhash:fail.append([key,"cp count/input"])
    for row in rs:
      aid=row["article_id"];r=source[aid];p=indexed[aid]
      if aid in rows or row["ordinal"]!=ordmap[aid] or row["productCode"]!=r["product_code"] or sha(row["productCode"].encode())[:2]!=key or row["sourceStyle"]!=r["prod_name"] or row["sourceName"]!=p["name"] or row["sourceType"]!=r["product_type_name"] or row["sourceDescSha256"]!=sha(r["detail_desc"].encode()) or row["scope"]!=("recent" if p.get("recentPurchaseCount",0)>0 else "archive-only"):
        fail.append([aid,"row source identity/duplicate/ordinal"])
      rows[aid]=row;families[row["productCode"]].append(row);counts[row["status"]]+=1
      if row["status"]=="proposed":
        verify_evidence(row,r,fail,flags)
        proposed[aid]={"productCode":row["productCode"],"sourceStyle":row["sourceStyle"],"sourceType":row["sourceType"],**row["fields"]}
      elif row["status"]!="abstain" or row["fields"] or row["evidence"] or not row["reason"]:fail.append([aid,"abstention not empty"])
 if sha(canon(cp_receipts))!=receipt["checkpoint_chain_sha256"] or cp_receipts!=receipt["checkpoint_receipts"]:fail.append(["cp chain"])
 if set(rows)!=set(source) or len(families)!=47224 or len(proposed)!=receipt["proposed_articles"]:fail.append(["catalog coverage"])
 propfams={}
 for code,rs in families.items():
    ps=[x for x in rs if x["status"]=="proposed"]
    if not ps:continue
    propfams[code]=ps
    if len({(x["sourceType"],x["sourceDescSha256"]) for x in rs})!=1:fail.append([code,"metadata disagreement"])
    # Family-level descriptor must be common and present exactly for every variant, sleeve labels remain article-specific.
    descs={x["fields"].get("descriptor") for x in ps}
    if any(x is not None for x in descs) and (len(descs)!=1 or len(ps)!=len(rs)):fail.append([code,"family descriptor incomplete/conflicting"])
    if any(PACK.search(x["sourceStyle"]) or PRICE.search(x["sourceStyle"]) for x in rs):flags.append([code,"family raw marker",list({x["sourceStyle"] for x in rs})])
 if len(propfams)!=receipt["proposed_families"]:fail.append(["family count"])
 entries={};asset_receipts=receipt["asset_receipts"];assetdir=FULL/"presentation-assets";expected_files={x["file"] for x in asset_receipts}
 if sha(canon(asset_receipts))!=receipt["asset_chain_sha256"] or set(x.name for x in assetdir.iterdir() if x.is_file())!=expected_files:fail.append(["asset chain/file set"])
 presence=None
 for rec in asset_receipts:
    f=assetdir/rec["file"];b=f.read_bytes();raw=gzip.decompress(b)
    if sha(b)!=rec["gzip_sha256"] or len(b)!=rec["gzip_bytes"] or len(raw)!=rec["raw_bytes"]:fail.append([f.name,"asset digest"])
    if f.name==receipt["presence_file"]:presence=raw;continue
    obj=json.loads(raw)
    if raw!=canon(obj) or obj["sourceSnapshotSha256"]!=bchain or obj["candidateVersion"]!=cfg["candidateVersion"] or obj["auditSha256"]!=cfg["auditSha256"] or len(obj["entries"])!=rec["entries"]:fail.append([f.name,"asset header"])
    for aid,e in obj["entries"].items():
      if aid in entries or aid not in proposed or e!=proposed[aid] or ordmap[aid]//receipt["shard_size"]!=rec["shard"]:fail.append([aid,"sparse exact entry"])
      entries[aid]=e
 assert presence is not None and len(presence)==(len(ids)+7)//8
 if entries!=proposed or any(bool(presence[i>>3]&(1<<(i&7)))!=(aid in proposed) for i,aid in enumerate(ids)) or any(presence[i>>3]&(1<<(i&7)) for i in range(len(ids),len(presence)*8)):fail.append(["presence/overlay mismatch"])
 withdrawn=read(ROOT/"v17-title-withdrawal/receipt.json")["removed"]
 if set(withdrawn)&set(entries):fail.append(["withdrawn ambiguity restored"])
 if sum(r["gzip_bytes"] for r in asset_receipts)!=receipt["total_gzip_bytes"]:fail.append(["asset byte count"])
 # New deterministic sample, disjoint from all prior title evaluation families.
 excluded=set()
 for file in [ROOT/"title-pilot/sample-pin.json",ROOT/"title-pilot/independent-review-pin.json",ROOT/"title-pilot-v2/fresh-holdout-pin.json",*[ROOT/f"title-pilot-v{n}/pin.json" for n in range(3,7)]]:
    excluded.update(x["productCode"] for x in read(file)["sample"])
 strata=defaultdict(lambda:defaultdict(list))
 for code,rs in propfams.items():
    if code in excluded:continue
    field="descriptor" if "descriptor" in rs[0]["fields"] else "sleeve"
    scope="recent" if any(x["scope"]=="recent" for x in families[code]) else "archive-only"
    strata[field,scope][rs[0]["sourceType"]].append(code)
 def h(s):return sha(("title-v6-full-independent-families:"+s).encode())
 selected=[]
 for (field,scope),target in [(("descriptor","recent"),40),(("descriptor","archive-only"),40),(("sleeve","recent"),10),(("sleeve","archive-only"),10)]:
    pool=strata[field,scope]
    for ids2 in pool.values():ids2.sort(key=h)
    n=0
    while n<target:
      prev=n
      for typ in sorted(pool):
        if pool[typ] and n<target:
            code=pool[typ].pop(0);n+=1;selected.append((code,field,scope))
      if prev==n:raise RuntimeError("sample stratum shortage")
 assert len(selected)==100 and not ({s[0] for s in selected}&excluded)
 packet=[]
 for code,field,scope in selected:
    var=[]
    for row in sorted(families[code],key=lambda x:x["article_id"]):
      aid=row["article_id"];r=source[aid];p=indexed[aid]
      var.append({"id":aid,"rawStyle":r["prod_name"],"sourceName":p["name"],"type":r["product_type_name"],"description":r["detail_desc"],"colour":p["colour"],"appearance":p["appearance"],"department":p["department"],"visibleFields":entries.get(aid),"evidence":row["evidence"]})
    packet.append({"family":code,"field":field,"scope":scope,"variants":var})
 sample=HERE/"manual-review-packet.json"
 if sample.exists():assert read(sample)==packet
 else:save(sample.name,packet)
 summary={"sourceHash":cfg["source_sha256"],"pinnedAndCurrentShardChain":bchain,"currentSourceUnchanged":bfiles==cfiles and ids==curids,"catalogArticles":len(rows),"families":len(families),"proposedArticles":len(proposed),"proposedFamilies":len(propfams),"withdrawnAbsent":len(withdrawn),"literalSpans":sum(len(x["evidence"]) for x in rows.values()),"assetBytes":receipt["total_gzip_bytes"],"mechanicalFaultCount":len(fail),"independentRiskFlagCount":len(flags),"manualSampleFamilies":len(packet),"priorFamiliesExcluded":len(excluded),"manualPacketSHA256":sha(sample.read_bytes())}
 save("mechanical-summary.json",summary);save("mechanical-faults.json",fail);save("risk-flags.json",flags)
 print(json.dumps(summary,indent=2),flush=True)
 if fail:raise RuntimeError("mechanical integrity fault")
if __name__=="__main__":main()
