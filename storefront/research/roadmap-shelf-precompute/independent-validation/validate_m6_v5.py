"""Independent read-only validation of completed M6 V5 top2 staging release."""
import json,gzip,hashlib,collections,sys,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent;BASE=ROOT/'shelf-precompute-v5';OUT=BASE/'m6-v5-top2-full'
SRC=ROOT/'v12-baseline/public/data/shop-bits'
def readgz(p):return json.load(gzip.open(p,'rt'))
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def digest(paths,base=ROOT):return h(canonical([(str(p.relative_to(base)),h(p.read_bytes()),p.stat().st_size) for p in sorted(paths)]))
def require(cond,*msg):
 if not cond:raise AssertionError(msg)
def main():
 manifest_path=OUT/'manifest.json.gz'
 require(manifest_path.exists(),'manifest not yet finalized; no partial approval')
 m=readgz(manifest_path);plan=json.load((OUT/'plan.json').open())
 require(m['complete'] and not m['publishable'] and m['limit']==2,'wrong manifest')
 require(m['planSHA256']==h(canonical(plan)),'plan digest')
 require(plan['adapter']=='m6-v5-exact','wrong adapter')
 for key in ('ranker','provider','sourceDigest','algorithmDigest','scopeRows','idOrderSHA256','idOrderCanonicalSHA256','limit','catalogArticles','catalogFamilies'):
  require(m[key]==plan[key],key)
 source=[SRC/'ids.json.gz',SRC/'meta.json.gz',*SRC.glob('products-*.json.gz')]
 require(digest(source)==m['sourceDigest'],'pinned source digest')
 sources=[ROOT/'style-pilot/v5/rules.py',ROOT/'style-pilot/v4/rules.py',ROOT/'style-pilot/v3/rules.py',ROOT/'style-pilot/v2/pilot.py',ROOT/'style-pilot/v5/seed-tasks.json',BASE/'adapters.py',BASE/'precompute.py']
 require(digest(sources)==m['algorithmDigest'],'pinned algorithm digest')
 approval=BASE/'m6-v5-top2-approval.json'
 require(h(approval.read_bytes())==m['approvalSHA256'],'approval digest')
 approved=json.load(approval.open())
 require(approved['approved'] and all(approved[k]==plan[k] for k in ('adapter','algorithmDigest','sourceDigest','idOrderSHA256','ranker','provider')),'approval match')
 ids=readgz(SRC/'ids.json.gz')
 require(h((SRC/'ids.json.gz').read_bytes())==m['idOrderSHA256'],'id compressed hash')
 require(h(json.dumps(ids,separators=(',',':'),ensure_ascii=False).encode())==m['idOrderCanonicalSHA256'],'ordinal canonical hash')
 spec=importlib.util.spec_from_file_location('independent_v5',ROOT/'style-pilot/v5/rules.py')
 V=importlib.util.module_from_spec(spec);spec.loader.exec_module(V);v2=V.v2
 rows=v2.load();p={x['id']:x for x in rows}
 require(len(ids)==len(p)==105542 and set(ids)==set(p),'source exact IDs')
 require(len({x['productCode'] for x in rows})==47224,'catalog families')
 prof={i:V.profile(p[i]) for i in ids};guards={i:V.candidate_guard(p[i],prof[i]) for i in ids}
 required={(s,i) for i,a in enumerate(ids) if not V.seed_guard(p[a],prof[a]) for s in ('archive','historical') if s=='archive' or p[a]['recentPurchaseCount']>0}
 planned={(s,i) for c in plan['chunks'] for shard in c['shards'] for s,i in shard['keys']}
 require(required==planned and len(required)==m['computedRows'],'eligible population coverage')
 seen=set();count=collections.defaultdict(collections.Counter);stored={};root_counts=collections.Counter();family_count=collections.Counter();ev_count=collections.Counter();pal_count=collections.Counter()
 for f in m['shards']:
  path=OUT/'shards'/f['name'];b=path.read_bytes()
  require(len(b)==f['bytes'] and h(b)==f['sha256'],'compressed shard',path.name)
  obj=json.loads(gzip.decompress(b))
  require(h(canonical(obj))==f['canonicalSHA256'] and h(canonical(sorted(obj)))==f['keysSHA256'],'canonical shard',path.name)
  for key,vals in obj.items():
   s,raw=key.split(':');i=int(raw);k=(s,i)
   require(k in required and k not in seen and i//64==f['shard'],'unknown duplicate or shard mismatch',key)
   seen.add(k);a=ids[i];x=p[a];ap=prof[a];selected=[];families={x['productCode']};roles=set()
   require(type(vals)==list and len(vals)<=2 and len(set(vals))==len(vals),'invalid slate length',key)
   require(not V.seed_guard(x,ap),'seed blocked',key)
   if s=='historical':require(x['recentPurchaseCount']>0,'historical seed inactive',key)
   stored[k]=vals;count[s]['rows']+=1;count[s]['nonempty']+=bool(vals);count[s]['returned']+=len(vals)
   root_counts[(s,ap['root'],bool(vals))]+=1
   for val in vals:
    require(type(val)==int and 0<=val<len(ids) and val!=i,'invalid ordinal',key)
    y=p[ids[val]];bp=prof[y['id']];fam=y['productCode'];role=bp['root']
    require(y['department']==x['department'] and fam not in families and role not in roles and role in V.MAP.get(ap['root'],[]),'family/scope/role',key,val)
    require(s=='archive' or y['recentPurchaseCount']>0,'historical candidate inactive',key,val)
    require(y['image'] and y['image'].endswith('/'+y['id']+'.webp'),'missing exact article photo ref',key,val)
    require(not guards[y['id']] and not V.pair_guard(x,y,ap,bp) and not V.slate_guard(ap,selected,bp),'V5 guard',key,val)
    require(V.evidence(ap,bp)[0]>0,'source evidence absent',key,val)
    ev_count[V.evidence(ap,bp)[1]]+=1;pal_count[V.palette(ap,bp)[1]]+=1;family_count[fam]+=1
    selected.append(bp);families.add(fam);roles.add(role)
 require(seen==required,'row coverage mismatch')
 frozen=ROOT/'style-pilot/v5/results.json';assert h(frozen.read_bytes())=='68762098a7994c2985c457c0e0d8e2c1bbd1a46e4bf6e74aef3f5477aff5063b'
 ordinal={a:i for i,a in enumerate(ids)}
 frozen_rows=json.load(frozen.open())
 frozen_checks=[]
 for task in frozen_rows:
  a=task['seed']['id'];s=task['scope'];key=(s,ordinal[a]);wanted=[ordinal[y['id']] for y in task['v5']]
  if key not in required:
   require(not wanted and key not in stored,'unexpected excluded frozen result',key)
   status='excluded'
  else:
   require(stored[key]==wanted,'frozen exact V5 mismatch',key,stored[key],wanted)
   status='exact'
  frozen_checks.append({'scope':s,'article':a,'status':status,'expected_cards':len(wanted)})
 require(len(frozen_checks)==80,'frozen sample cardinality')

 require({s:dict(c) for s,c in count.items()}==m['scopeCounts'],'scope stats')
 require(sum(c['returned'] for c in count.values())==m['returnedArticles'] and sum(c['nonempty'] for c in count.values())==m['nonemptyRows'],'aggregate stats')
 require(sum(f['bytes'] for f in m['shards'])==m['compressedShardBytes'],'compressed bytes')
 # Deterministic independent raw-scan replay; sample distinct seed family, scope,
 # root and empty/nonempty strata. No production adapter or provider imported.
 groups=collections.defaultdict(list)
 for a in ids:groups[(p[a]['department'],prof[a]['root'])].append(a)
 prior={p[t['id']]['productCode'] for fp in [ROOT/'style-pilot/seed-tasks.json',*(ROOT/f'style-pilot/v{n}/seed-tasks.json' for n in (2,3,4,5))] for t in json.load(fp.open())}
 strata=collections.defaultdict(list)
 for k,vals in stored.items():
  s,i=k;a=ids[i];fam=p[a]['productCode']
  if fam not in prior:strata[(s,prof[a]['root'],bool(vals))].append(k)
 sample=[];used=set(prior)
 for st,opts in sorted(strata.items()):
  for k in sorted(opts,key=lambda k:h(('m6-independent-final|'+str(k)).encode())):
   fam=p[ids[k[1]]]['productCode']
   if fam not in used:
    sample.append(k);used.add(fam)
   if sum((s,prof[ids[i]]['root'],bool(stored[(s,i)]))==st for s,i in sample)>=2:break
 ordmap={a:i for i,a in enumerate(ids)};replay=[]
 for s,i in sample:
  a=ids[i];x=p[a];ap=prof[a];chosen=[];chosen_p=[];fams={x['productCode']}
  for role in V.MAP[ap['root']]:
   if len(chosen)>=2:break
   best=None
   for b in groups[(x['department'],role)]:
    y=p[b];bp=prof[b]
    if y['productCode'] in fams or not v2.eligible(x,y,s) or guards[b] or V.pair_guard(x,y,ap,bp) or V.slate_guard(ap,chosen_p,bp):continue
    key=(V.evidence(ap,bp)[0],V.palette(ap,bp)[0],int(h(('v5|'+a+'|'+b).encode())[:8],16),b)
    if best is None or key>best:best=key
   if best:
    b=best[-1];chosen.append(ordmap[b]);chosen_p.append(prof[b]);fams.add(p[b]['productCode'])
  require(chosen==stored[(s,i)],'independent exhaustive mismatch',s,a,chosen,stored[(s,i)])
  replay.append({'scope':s,'article':a,'recommendations':[ids[j] for j in chosen],'exact':True})
 result={'independent_validation':'passed','manifestSHA256':h(manifest_path.read_bytes()),'algorithmSHA256':m['algorithmDigest'],'sourceSHA256':m['sourceDigest'],'expected_rows':len(required),'rows_checked':len(seen),'shards_checked':len(m['shards']),'scope_counts':{s:dict(c) for s,c in count.items()},'root_scope_coverage':[{'scope':s,'root':r,'nonempty':b,'rows':n} for (s,r,b),n in sorted(root_counts.items())],'evidence_counts':ev_count,'palette_counts':pal_count,'distinct_recommended_families':len(family_count),'top_family_repetition':max(family_count.values(),default=0),'exhaustive_sample_rows':len(replay),'exact_sample_matches':len(replay),'frozen_checks':frozen_checks,'frozen_exact_eligible':sum(x['status']=='exact' for x in frozen_checks),'frozen_excluded':sum(x['status']=='excluded' for x in frozen_checks),'sample_replays':replay,'photo_limit':'Only exact article image references checked, not actual image bytes or visual harmony.','release_status':'staging; no production changes'}
 (HERE/'m6-v4-final-validation.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({k:v for k,v in result.items() if k not in ('sample_replays','root_scope_coverage')},indent=2))
if __name__=='__main__':main()
