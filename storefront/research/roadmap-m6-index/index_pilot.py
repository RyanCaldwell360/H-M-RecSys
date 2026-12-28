"""Exact grouped candidate retrieval engineering benchmark for unapproved M6 V3.
Candidate eligibility, scoring and selected slate guard unchanged. Offline role/profile/color/scope index only.
"""
import sys,json,gzip,hashlib,time,statistics,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent
V3DIR=HERE.parent/'style-pilot/v3'
sys.path.insert(0,str(V3DIR))
import rules as V3
from rules import v2
MAX_TIES=512
# Preserve all boolean source-cue states and exact values checked by V3 scoring/guards.
# Source phrase strings may differ within a group; actual selected article supplies its own evidence text.
VALUES=('root','child','colour','department')
FACTS=('fit_risk','age_risk','special_use','body_risk','explicit_sport_garment','explicit_athletic_shoe','formal','dressy_proxy','casual_proxy','tech_weather','cold_outer','cold_shoe','open_shoe','warm_garment','explicit_sport_bag','bag_purpose_risk','shoe_special','belt_seed','belt_attach','lifestyle_shoe')
def sig(p):return tuple(p[k] for k in VALUES)+tuple(bool(p[k]) for k in FACTS)
def gz(p,data):p.write_bytes(gzip.compress(json.dumps(data,separators=(',',':'),ensure_ascii=False).encode(),mtime=0,compresslevel=6))
def hashnum(s):return int(hashlib.sha256(s.encode()).hexdigest()[:8],16)
def tie(x,y):return hashnum('v3|'+x['id']+'|'+y['id'])
def rank_key(x,y,xp,yp):
 return (V3.evidence(xp,yp)[0],V3.palette(xp,yp)[0],tie(x,y),y['id'])
def pct(a,p):return sorted(a)[int((len(a)-1)*p)]
class Index:
 def __init__(self,rows,profiles,guards,ordinal):
  self.byid={r['id']:r for r in rows};self.profiles=profiles;self.guards=guards;self.ordinal=ordinal
  self.groups=collections.defaultdict(list);self.raw_roles=collections.defaultdict(list)
  keyed=collections.defaultdict(list)
  for y in rows:
   self.raw_roles[(v2.root(y),y['department'])].append(y)
   if guards[y['id']] or not v2.photo(y):continue
   p=profiles[y['id']];key=(p['department'],p['root'],sig(p))
   keyed[(*key,'archive')].append(y)
   if v2.active(y):keyed[(*key,'historical')].append(y)
  for (dept,role,signature,scope),items in sorted(keyed.items(),key=lambda x:repr(x[0])):
   items.sort(key=lambda y:y['id']);fams=collections.Counter(v2.family(y) for y in items)
   group={'signature':signature,'profile':profiles[items[0]['id']],'items':items,'families':fams}
   self.groups[(dept,role,scope)].append(group)
 def export(self):
  # Full eligible candidate postings: no client download; compact ordinal arrays per group.
  dest=HERE/'offline-role-postings';dest.mkdir(exist_ok=True)
  sizes={}
  for scope in ('archive','historical'):
   groups=[(k,v) for k,v in self.groups.items() if k[-1]==scope]
   for (dept,role,s),g in groups:
    gz(dest/f'{s}-{dept}-{role}.json.gz',[{'sig':x['signature'],'ordinals':[self.ordinal[y['id']] for y in x['items']]} for x in g])
   sizes[scope]={'role_files':len(groups),'profiles':sum(len(v) for k,v in groups),'articles':sum(len(group['items']) for k,v in groups for group in v),'bytes':sum(f.stat().st_size for f in dest.glob(scope+'-*.gz'))}
  return sizes
 def exhaustive(self,x,scope):
  xp=self.profiles[x['id']];selected=[];recs=[];counts=collections.Counter()
  if V3.seed_guard(x,xp):return recs,counts
  for role in v2.MAP.get(v2.root(x),[]):
   best=None
   for y in self.raw_roles[(role,x['department'])]:
    counts['article_visits']+=1
    if not v2.eligible(x,y,scope):continue
    yp=self.profiles[y['id']]
    if self.guards[y['id']] or V3.pair_guard(x,y,xp,yp) or V3.slate_guard(xp,selected,yp):continue
    counts['tie_hashes']+=1;k=rank_key(x,y,xp,yp)
    if best is None or k>best[0]:best=(k,y)
   if best:
    y=best[1];recs.append(y);selected.append(self.profiles[y['id']])
  return recs,counts
 def grouped(self,x,scope,bounded=False):
  xp=self.profiles[x['id']];selected=[];recs=[];counts=collections.Counter()
  if V3.seed_guard(x,xp):return recs,counts
  for role in v2.MAP.get(v2.root(x),[]):
   tier=None;highest=[]
   blocked={v2.family(x)}|{v2.family(y) for y in recs}
   for g in self.groups.get((x['department'],role,scope),[]):
    counts['profile_visits']+=1;yp=g['profile']
    # No group-level inference from representative identity: only guard/score signatures.
    if len(g['items'])<=sum(g['families'].get(f,0) for f in blocked):continue
    # Pair guard V3 uses x, y profiles exclusively; pass representative source row without using its family.
    if V3.pair_guard(x,g['items'][0],xp,yp) or V3.slate_guard(xp,selected,yp):continue
    t=(V3.evidence(xp,yp)[0],V3.palette(xp,yp)[0])
    if tier is None or t>tier:tier=t;highest=[g]
    elif t==tier:highest.append(g)
   if not highest:continue
   candidates=[]
   if bounded:
    # Experimental bounded tie sampler (not exact V3 article parity). Highest grade only; deterministic round-robin group windows.
    # Avoid duplicate candidate articles and preserve top grade. Sampling changes tie outcome; requires separate UX/quality review.
    windows=[]
    for g in highest:
     a=g['items'];n=len(a);start=hashnum('m6-window|'+x['id']+'|'+repr(g['signature']))%n
     windows.append((a,start,0))
    # Hard bound both scanned tie rows and hashed candidates. If no eligible item within budget abstain, never backfill a weaker tier.
    budget=MAX_TIES
    while budget and windows:
     nxt=[]
     for a,i,off in windows:
      if not budget:break
      # Wrap within group exactly once via offset.
      y=a[(i+off)%len(a)];counts['article_visits']+=1;budget-=1
      if v2.family(y) not in blocked:candidates.append(y)
      # Advance index in per-group circular window; no replacement or list copy.
      if off+1<len(a):nxt.append((a,i,off+1))
     windows=nxt
   else:
    for g in highest:
     for y in g['items']:
      counts['article_visits']+=1
      if v2.family(y) not in blocked:candidates.append(y)
   best=None
   for y in candidates:
    yp=self.profiles[y['id']];counts['tie_hashes']+=1
    # Recheck actual candidate (not merely profile prototype) to protect future guard edits.
    if not v2.eligible(x,y,scope) or self.guards[y['id']] or V3.pair_guard(x,y,xp,yp) or V3.slate_guard(xp,selected,yp):continue
    k=rank_key(x,y,xp,yp)
    if k[:2]!=tier:raise AssertionError('profile signature omitted a ranking field')
    if best is None or k>best[0]:best=(k,y)
   if best:
    y=best[1];recs.append(y);selected.append(self.profiles[y['id']])
  return recs,counts
def main():
 tasks=json.load(open(V3DIR/'seed-tasks.json'));assert len(tasks)==80
 assert hashlib.sha256((V3DIR/'seed-tasks.json').read_bytes()).hexdigest()=='96ef82c02f50fc0258175a223f9c80ee34f1982cbc3765ffb6c9eca9a45f629e'
 prior=json.load(open(V3DIR/'results.json'));assert [r['seed']['id'] for r in prior]==[t['id'] for t in tasks]
 rows=v2.load();ids=json.load(gzip.open(HERE.parent/'v12-baseline/public/data/shop-bits/ids.json.gz','rt'));ordinal={a:i for i,a in enumerate(ids)}
 begin=time.perf_counter();profiles={r['id']:V3.profile(r) for r in rows};guards={r['id']:V3.candidate_guard(r,profiles[r['id']]) for r in rows};profile_sec=time.perf_counter()-begin
 begin=time.perf_counter();index=Index(rows,profiles,guards,ordinal);index_sec=time.perf_counter()-begin
 sizes=index.export();print('role index',sizes,flush=True)
 out=[];faults=[]
 for t,r in zip(tasks,prior):
  x=index.byid[t['id']];scope=t['scope'];row={'seed':x['id'],'scope':scope,'stratum':t['stratum']}
  for method in ['exhaustive','grouped','bounded']:
   begin=time.perf_counter()
   recs,counts=index.exhaustive(x,scope) if method=='exhaustive' else index.grouped(x,scope,method=='bounded')
   elapsed=(time.perf_counter()-begin)*1000
   actual=[y['id'] for y in recs];profiles_selected=[];families=set();tiers=[]
   for y in recs:
    xp=profiles[x['id']];yp=profiles[y['id']]
    if V3.seed_guard(x,xp) or not v2.eligible(x,y,scope) or guards[y['id']] or V3.pair_guard(x,y,xp,yp) or V3.slate_guard(xp,profiles_selected,yp) or v2.family(y) in families:faults.append({'seed':x['id'],'method':method,'article':y['id']})
    profiles_selected.append(yp);families.add(v2.family(y));tiers.append([v2.root(y),V3.evidence(xp,yp)[0],V3.palette(xp,yp)[0]])
   row[method]={'articles':actual,'families':sorted(families),'tiers':tiers,'ms':elapsed,**dict(counts)}
  if row['exhaustive']['articles']!=[a['id'] for a in r['v3']]:faults.append({'seed':x['id'],'method':'ref-replay'})
  if row['grouped']['articles']!=row['exhaustive']['articles']:faults.append({'seed':x['id'],'method':'grouped-parity'})
  out.append(row)
  if len(out)%10==0:print('scored',len(out),flush=True)
 def agg(mode,rs):
  vals=[r[mode] for r in rs];ref=[r['exhaustive'] for r in rs];n=sum(len(r['articles']) for r in ref)
  return {'tasks':len(vals),'nonempty':sum(bool(r['articles']) for r in vals),'returned':sum(len(r['articles']) for r in vals),'exact_slate_parity':sum(a['articles']==b['articles'] for a,b in zip(vals,ref)),'same_tier_slate':sum(a['tiers']==b['tiers'] for a,b in zip(vals,ref)),'exact_article_overlap':sum(len(set(a['articles'])&set(b['articles'])) for a,b in zip(vals,ref))/max(1,n),'family_overlap':sum(len(set(a['families'])&set(b['families'])) for a,b in zip(vals,ref))/max(1,n),'ms_total':sum(r['ms'] for r in vals),'ms_p50':pct([r['ms'] for r in vals],.5),'ms_p95':pct([r['ms'] for r in vals],.95),'article_visits_total':sum(r.get('article_visits',0) for r in vals),'article_visits_max':max(r.get('article_visits',0) for r in vals),'profile_visits_total':sum(r.get('profile_visits',0) for r in vals),'profile_visits_max':max(r.get('profile_visits',0) for r in vals),'tie_hashes_total':sum(r.get('tie_hashes',0) for r in vals),'tie_hashes_max':max(r.get('tie_hashes',0) for r in vals)}
 metrics={'profileSeconds':profile_sec,'indexSeconds':index_sec,'postingStats':sizes,'faults':faults,'metrics':{m:{'overall':agg(m,out),**{s:agg(m,[r for r in out if r['scope']==s]) for s in ('historical','archive')}} for m in ('exhaustive','grouped','bounded')}}
 (HERE/'results.json').write_text(json.dumps(metrics,indent=2));(HERE/'tasks.json').write_text(json.dumps(out,indent=2))
 # Prototype shelf format keyed exact ordinal/scope; only frozen V3 tasks, no production output.
 sl=HERE/'demo-shelf-shards';sl.mkdir(exist_ok=True);ss=collections.defaultdict(dict)
 for r in out:
  i=ordinal[r['seed']];ss[i//64][r['scope']+':'+str(i)]=[ordinal[a] for a in r['grouped']['articles']]
 for shard,payload in ss.items():gz(sl/f'style-{shard}.json.gz',payload)
 for r in out:
  i=ordinal[r['seed']];a=json.load(gzip.open(sl/f'style-{i//64}.json.gz','rt'))[r['scope']+':'+str(i)];assert [ids[j] for j in a]==r['grouped']['articles']
 gz(sl/'manifest.json.gz',{'schemaVersion':1,'module':'style-with','ranker':'v3','idOrderSHA256':hashlib.sha256((HERE.parent/'v12-baseline/public/data/shop-bits/ids.json.gz').read_bytes()).hexdigest(),'catalogArticles':len(ids),'shelfSize':64,'scopeKeys':['historical','archive'],'prototypeComputedRows':len(out),'missingRow':'uncomputed, hide','emptyRow':'abstained, hide','publicationStatus':'isolated engineering demo; unapproved ranker'})
 print(json.dumps(metrics,indent=2),flush=True)
if __name__=='__main__':main()
