"""Independent exact M5 V6 top3 release validator; no full shelf generation.

Default: frozen 100 + small supplemental engineering parity, full eligible plan check.
Optional --output: independently validate every emitted row and full manifest after generation.
"""
import argparse,json,gzip,hashlib,sys,time
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
sys.path.insert(0,str(HERE.parent))
import adapters as A
import precompute as P

def outjson(path,obj):path.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")
def hd(s):return hashlib.sha256(s).hexdigest()
def keyset(plan):return {(s,n) for c in plan["chunks"] for sh in c["shards"] for s,n in sh["keys"]}
def rowcheck(ctx,ids,scope,seed,vals,full=False):
 if type(seed) is not int or not 0<=seed<len(ids):raise ValueError("seed ordinal")
 if scope not in {"active","archive"}:raise ValueError("scope")
 if not isinstance(vals,list) or len(vals)>3 or len(set(vals))!=len(vals):raise ValueError("top3 limit/duplicate article")
 if any(type(i) is not int or not 0<=i<len(ids) for i in vals):raise ValueError("candidate ordinal")
 aid=ids[seed];recs=[ids[i] for i in vals]
 if scope=="active" and ctx.p[aid].get("recentPurchaseCount",0)<=0:raise ValueError("active seed not recent")
 if full and not ctx.rank_full.eligible(aid):raise ValueError("ineligible seed row in full plan")
 ctx.validate(aid,scope,recs)
 for bid in recs:
    b=ctx.p[bid]
    if not A.exact_photo(b):raise ValueError("photo mismatch")
    if scope=="active" and b.get("recentPurchaseCount",0)<=0:raise ValueError("active candidate")
    if ctx.rank_full.pair_gate(aid,bid):raise ValueError("pair gate mismatch")
 if len({A.fam(ctx.p[x]) for x in recs})!=len(recs) or A.fam(ctx.p[aid]) in {A.fam(ctx.p[x]) for x in recs}:raise ValueError("family mismatch")
 return recs

def sample_compare(ctx,ids):
 start=time.perf_counter()
 frozen=ROOT/"similarity-pilot-v6/holdout.json"
 assert hd(frozen.read_bytes())=="b8ed01a684b78a7cbb181f50336ce573c256af3b1761397ecf2ac51afc4fa875"
 tasks=json.loads(frozen.read_text())
 expected={(x["seed"],x["scope"]):[r["articleId"] for r in x["recommendations"][:3]] for x in json.loads((ROOT/"similarity-pilot-v6/recommendations.json").read_text()) if x["method"]=="v6"}
 # Pinned mechanical test subset: 12 root-balanced each scope, 4 variant-pair families each scope.
 seeds=json.loads((ROOT/"m5-index-pilot/seeds.json").read_text())
 extra=[]
 for s in ["active","archive"]:
    r=[x for x in seeds if x["scope"]==s and x["cohort"]=="root-balanced"]
    extra.extend([r[i*37] for i in range(12)])
    extra.extend([x for x in seeds if x["scope"]==s and x["cohort"]=="exact-variant-pair"][:4])
 ordmap={x:i for i,x in enumerate(ids)};rows=[];fail=[]
 for cohort,ts in [("frozen-v6-100",tasks),("mechanical-32",extra)]:
    for t in ts:
      a,s=t["seed"],t["scope"]
      actual=ctx.rank(a,s);ref=ctx.compare(a,s,actual)
      rowcheck(ctx,ids,s,ordmap[a],[ordmap[x] for x in actual])
      if actual!=ref or (cohort=="frozen-v6-100" and actual!=expected[a,s]):fail.append({"seed":a,"scope":s,"cohort":cohort,"actual":actual,"reference":ref,"frozen":expected.get((a,s))})
      rows.append({"seed":a,"scope":s,"cohort":cohort,"eligible":ctx.rank_full.eligible(a),"returned":len(actual),"exact":actual==ref,"exactIds":actual})
 # Verify all eligible planned keys exactly, not just declared counts.
 fp=P.fingerprint("m5-v6-exact-top3");plan=P.build_plan("m5-v6-exact-top3","full",12,16,ctx.p,ids,fp)
 expected_keys={(scope,i) for i,a in enumerate(ids) if ctx.rank_full.eligible(a) for scope in ["archive","active"] if scope=="archive" or ctx.p[a].get("recentPurchaseCount",0)>0}
 keys=keyset(plan);counts=Counter(s for s,_ in keys)
 if keys!=expected_keys or counts!={"archive":60539,"active":17026} or plan["limit"]!=3 or plan["provider"]!="exact-necessary-group-unbounded":
    fail.append({"fault":"plan mismatch","actual":dict(counts),"expected":dict(Counter(s for s,_ in expected_keys))})
 report={"tasks":len(rows),"exactMatches":sum(r["exact"] for r in rows),"failures":fail,"byCohort":{c:{"tasks":sum(r["cohort"]==c for r in rows),"returned":sum(r["returned"] for r in rows if r["cohort"]==c),"exactMatches":sum(r["cohort"]==c and r["exact"] for r in rows)} for c in ["frozen-v6-100","mechanical-32"]},"plannedScopeRows":dict(counts),"planRows":len(keys),"fingerprint":fp,"elapsedSeconds":time.perf_counter()-start}
 outjson(HERE/"sample-parity.json",report);outjson(HERE/"sample-parity-rows.json",rows);print(json.dumps(report,indent=2),flush=True)
 if fail:raise RuntimeError("independent sample parity failure")
 return report

def validate_output(ctx,ids,path):
 start=time.perf_counter()
 plan=json.loads((path/"plan.json").read_text());manifest=json.load(gzip.open(path/"manifest.json.gz","rt"))
 assert plan["adapter"]=="m5-v6-exact-top3" and plan["mode"]=="full" and plan["limit"]==3
 actual_fp=P.fingerprint("m5-v6-exact-top3");assert all(plan[k]==v and manifest[k]==v for k,v in actual_fp.items())
 planhash=P.h(P.canonical(plan));assert manifest["planSHA256"]==planhash and manifest["complete"] is True
 for k in ["module","ranker","provider","catalogArticles","catalogFamilies","idOrderCanonicalSHA256","shelfSize","scopes","limit","scopeRows","mode","publicationStatus"]:
    assert manifest[k]==plan[k]
 assert manifest["limit"]==3 and manifest["publishable"] is False
 assert plan["idOrderCanonicalSHA256"]==hd(json.dumps(ids,separators=(",",":"),ensure_ascii=False).encode())
 approval=HERE.parent/"m5-v6-top3-approval.json"
 assert manifest["approvalSHA256"]==P.approve_full(plan,approval)
 expected={(s,i) for i,a in enumerate(ids) if ctx.rank_full.eligible(a) for s in ["archive","active"] if s=="archive" or ctx.p[a].get("recentPurchaseCount",0)>0}
 assert keyset(plan)==expected and len(expected)==77565
 cp=[P.check_chunk(path,plan,c,planhash) for c in plan["chunks"]];assert all(c is not None for c in cp)
 files={x["shard"]:x for x in manifest["shards"]};assert len(files)==len(manifest["shards"])
 cpfiles={f["shard"]:f for c in cp for f in c["files"]};assert files==cpfiles
 assert {f.name for f in (path/"shards").glob("shelf-*.json.gz")}=={x["name"] for x in files.values()}
 seen=set();counts=Counter();returns=Counter();nonempty=Counter();nophotos=0
 for shard,rec in files.items():
    b=(path/"shards"/rec["name"]).read_bytes();assert hd(b)==rec["sha256"] and len(b)==rec["bytes"]
    raw=gzip.decompress(b);obj=json.loads(raw)
    # Canonical bytes pin the exact decompressed JSON (not just gzip filename).
    assert raw==P.canonical(obj) and hd(raw)==rec["canonicalSHA256"]
    for key,vals in obj.items():
        s,i=key.split(":");idx=int(i);assert idx//plan["shelfSize"]==shard and (s,idx) not in seen
        seen.add((s,idx));recs=rowcheck(ctx,ids,s,idx,vals,full=True)
        counts[s]+=1;returns[s]+=len(recs);nonempty[s]+=bool(recs)
        nophotos+=sum(not ctx.p[a].get("image") for a in recs)
 assert seen==expected and sum(counts.values())==manifest["computedRows"]==77565
 assert sum(returns.values())==manifest["returnedArticles"] and sum(nonempty.values())==manifest["nonemptyRows"]
 assert manifest["compressedShardBytes"]==sum(f["bytes"] for f in files.values())
 assert plan["scopeRows"]==dict(counts)
 assert manifest["scopeCounts"]=={s:{"rows":counts[s],"returned":returns[s],"nonempty":nonempty[s]} for s in counts}
 # Exact order/variant parity on 100 frozen seeds (including deliberate missing rows for ineligible)
 # plus deterministic sampled eligible full keys. This is not duplicate full recomputation.
 sampled=sorted(expected,key=lambda x:hd((x[0]+":"+str(x[1])).encode()))[:32]
 frozen=json.loads((ROOT/"similarity-pilot-v6/holdout.json").read_text());ordmap={a:i for i,a in enumerate(ids)}
 sampled+= [(x["scope"],ordmap[x["seed"]]) for x in frozen if (x["scope"],ordmap[x["seed"]]) in expected]
 cache={}
 for s,idx in set(sampled):
    sh=idx//plan["shelfSize"]
    if sh not in cache:cache[sh]=json.load(gzip.open(path/"shards"/files[sh]["name"],"rt"))
    got=[ids[i] for i in cache[sh][s+":"+str(idx)]]
    exact=ctx.compare(ids[idx],s,got);assert got==exact
 report={"complete":True,"planSHA256":planhash,"manifestSHA256":hd((path/"manifest.json.gz").read_bytes()),"fullRows":len(seen),"scopeRows":dict(counts),"returnedArticles":dict(returns),"nonemptyRows":dict(nonempty),"shards":len(files),"candidateRowsWithoutPhoto":nophotos,"exactSampleRows":len(set(sampled)),"integrityViolations":0,"elapsedSeconds":time.perf_counter()-start,"limitations":"Full constraint validation and sampled exact ranking; not human relevance or visual photo audit."}
 outjson(HERE/"full-validation.json",report);print(json.dumps(report,indent=2),flush=True)

def main():
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);parser.add_argument("--skip-sample",action="store_true");args=parser.parse_args()
 ctx,ids=A.prepare("m5-v6-exact-top3")
 if not args.skip_sample:sample_compare(ctx,ids)
 if args.output:validate_output(ctx,ids,args.output)
if __name__=="__main__":main()
