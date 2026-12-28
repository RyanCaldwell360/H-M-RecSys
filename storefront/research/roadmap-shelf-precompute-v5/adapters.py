"""Versioned internal prototype adapters. Full runs require independent clearance.
M5 V6 bounded provider and M6 V4 exact grouped provider preserve original guards.
"""
import sys,importlib.util,collections,gzip,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
SRC=ROOT/'v12-baseline/public/data/shop-bits'
def exact_photo(x):
 i=x['id'];p=x.get('image')
 return not p or p.endswith('/'+i+'.webp') or p=='/products/'+i+'.jpg'
def fam(x):return x.get('productCode') or x['id']
def import_at(name,path):
 spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def source_ids():return json.load(gzip.open(SRC/'ids.json.gz','rt'))
def adapter_sources(name):
 if name in {'m5-v6-grouped','m5-v6-exact-top3'}:
  return [ROOT/'similarity-pilot-v6/v6.py',ROOT/'similarity-pilot-v5/v5.py',ROOT/'similarity-pilot-v4/v4.py',ROOT/'similarity-pilot-v3/v3.py',ROOT/'similarity-pilot-v2/v2.py',ROOT/'similarity-pilot/pilot.py',ROOT/'m5-index-pilot/v5_adapter_pilot.py',ROOT/'m5-index-pilot/index_pilot.py',ROOT/'m5-index-pilot/ranker_adapter.py',ROOT/'similarity-pilot-v6/holdout.json']
 if name=='m6-v5-exact':
  return [ROOT/'style-pilot/v5/rules.py',ROOT/'style-pilot/v4/rules.py',ROOT/'style-pilot/v3/rules.py',ROOT/'style-pilot/v2/pilot.py',ROOT/'style-pilot/v5/seed-tasks.json']
 raise ValueError(name)
def frozen_tasks(name):
 if name in {'m5-v6-grouped','m5-v6-exact-top3'}:
  return [(t['seed'],t['scope']) for t in json.load(open(ROOT/'similarity-pilot-v6/holdout.json'))]
 if name=='m6-v5-exact':
  return [(t['id'],t['scope']) for t in json.load(open(ROOT/'style-pilot/v5/seed-tasks.json'))]
 raise ValueError(name)
def describe(name):
 if name=='m5-v6-grouped':return {'module':'similar','ranker':'v6','provider':'eligible-group-bounded','prefix':'shelf','scopes':['archive','active'],'limit':12}
 if name=='m5-v6-exact-top3':return {'module':'similar','ranker':'v6','provider':'exact-necessary-group-unbounded','prefix':'shelf','scopes':['archive','active'],'limit':3}
 if name=='m6-v5-exact':return {'module':'style-with','ranker':'v5','provider':'exact-profile-grouped','prefix':'style','scopes':['archive','historical'],'limit':2}
 raise ValueError(name)
class ExactNecessaryGroup:
 def __init__(self,p,ranker,ids):
  self.p=p;self.r=ranker;self.all=collections.defaultdict(list);self.active=collections.defaultdict(list)
  for i in ids:
   if not ranker.eligible(i):continue
   k=self.key(i);self.all[k].append(i)
   if p[i].get('recentPurchaseCount',0)>0:self.active[k].append(i)
 def key(self,i):
  x=self.p[i];r=self.r
  key=(x['department'],*x['path'][:2],x['type'],tuple(sorted(r.physical[i]['size'])),r.thermal[i])
  # All equality predicates directly required by V5/V6 pair_gate; no approximate filtering.
  if x['path'][0]=='fresh_jackets_coats':
   key+=(frozenset(r.functional[i][4]&{'insulated-down','weather-protective'}),frozenset(r.efacets[i].get('performance',set())&{'waterproof','water_repellent','windproof','thermal'}))
  return key
 def retrieve(self,aid,scope):
  if not self.r.eligible(aid):return [],0
  pool=(self.active if scope=='active' else self.all).get(self.key(aid),[])
  return pool,len(pool)

def eligible_full_ids(name,p):
 if name=='m5-v6-exact-top3':
  sys.path.insert(0,str(ROOT/'similarity-pilot-v6'))
  from v6 import eligibility_v6
  return {i for i,x in p.items() if eligibility_v6(x) is None}
 if name=='m6-v5-exact':
  r=import_at('plan_style_v5',ROOT/'style-pilot/v5/rules.py')
  return {i for i,x in p.items() if not r.seed_guard(x,r.profile(x))}
 return set(p)

class M5:
 def __init__(self,p,ids,exact=False):
  sys.path.insert(0,str(ROOT/'similarity-pilot-v6'));sys.path.insert(0,str(ROOT/'m5-index-pilot'))
  from v6 import V6
  from v5_adapter_pilot import EligibleGroupPostingIndex
  from ranker_adapter import bounded_ranker
  self.p=p;self.rank_full=V6(p);self.limit=3 if exact else 12;self.provider=ExactNecessaryGroup(p,self.rank_full,ids) if exact else EligibleGroupPostingIndex(p,self.rank_full,ids);self.worker=bounded_ranker(self.rank_full,self.provider)
 def rank(self,a,scope):
  if not self.rank_full.eligible(a):return []
  return [r['articleId'] for r in self.worker.rank(a,scope,'v6',self.limit)]
 def validate(self,a,scope,recs):
  x=self.p[a]
  if recs and not self.rank_full.eligible(a):raise ValueError('unsupported seed')
  seen=set()
  for yid in recs:
   y=self.p[yid]
   if fam(y)==fam(x) or fam(y) in seen or y['department']!=x['department'] or (scope=='active' and not y.get('recentPurchaseCount')) or not exact_photo(y) or self.rank_full.pair_gate(a,yid):raise ValueError('M5 invalid exact candidate')
   seen.add(fam(y))
  if len(recs)>self.limit:raise ValueError('too many results')
 def compare(self,a,scope,recs):
  # Engineering subset only; not semantic clearance.
  return [r['articleId'] for r in self.rank_full.rank(a,scope,'v6',self.limit)]
class M6:
 FACTS=('fit_risk','age_risk','special_use','body_risk','explicit_sport_garment','explicit_athletic_shoe','formal','dressy_proxy','casual_proxy','tech_weather','cold_outer','cold_shoe','open_shoe','warm_garment','explicit_sport_bag','bag_purpose_risk','shoe_special','belt_seed','belt_attach','lifestyle_shoe','role_phrase','event_risk','ordinary_bag','technical_bag','heavy_knit','light_garment','closed_footwear')
 def __init__(self,p,ids):
  self.r=import_at('precompute_style_v5',ROOT/'style-pilot/v5/rules.py');self.p=p;self.v2=self.r.v2
  # Match original V3/V4 input normalization; never change source description or name.
  for x in p.values():x.setdefault('recentPurchaseCount',0);x.setdefault('image',None);x['description']=x.get('description') or '';x['name']=x.get('name') or ''
  self.profiles={i:self.r.profile(p[i]) for i in ids};self.guards={i:self.r.candidate_guard(p[i],self.profiles[i]) for i in ids}
  keyed=collections.defaultdict(list);self.groups=collections.defaultdict(list);self.raw=collections.defaultdict(list)
  for i in ids:
   x=p[i];q=self.profiles[i];role=q['root'];dept=x['department']
   self.raw[(dept,role)].append(i)
   if self.guards[i] or not self.v2.photo(x):continue
   sig=(role,q['child'],q['colour'],dept)+tuple(bool(q[k]) for k in self.FACTS)
   for scope in ['archive']+(['historical'] if x.get('recentPurchaseCount') else []):keyed[dept,role,scope,sig].append(i)
  for (dept,role,scope,sig),items in keyed.items():
   self.groups[(dept,role,scope)].append((items,self.profiles[items[0]],collections.Counter(fam(p[i]) for i in items)))
 def key(self,a,b,ap,bp):
  return self.r.evidence(ap,bp)[0],self.r.palette(ap,bp)[0],int(hashlib.sha256(('v5|'+a+'|'+b).encode()).hexdigest()[:8],16),b
 def rank(self,a,scope,exhaustive=False):
  x=self.p[a];ap=self.profiles[a];selected=[];result=[]
  if self.r.seed_guard(x,ap):return []
  for role in self.r.MAP.get(ap['root'],[]):
   if len(result)>=2:break
   blocked={fam(x)}|{fam(self.p[i]) for i in result};best=None
   if exhaustive:pool=self.raw.get((x['department'],role),[])
   else:
    top=None;groups=[]
    for items,bp,fams in self.groups.get((x['department'],role,scope),[]):
     if len(items)<=sum(fams.get(f,0) for f in blocked):continue
     if self.r.pair_guard(x,self.p[items[0]],ap,bp) or self.r.slate_guard(ap,selected,bp):continue
     tier=(self.r.evidence(ap,bp)[0],self.r.palette(ap,bp)[0])
     if top is None or tier>top:top=tier;groups=[items]
     elif tier==top:groups.append(items)
    pool=(i for items in groups for i in items)
   for i in pool:
    y=self.p[i];bp=self.profiles[i]
    if fam(y) in blocked or not self.v2.eligible(x,y,scope) or self.guards[i] or self.r.pair_guard(x,y,ap,bp) or self.r.slate_guard(ap,selected,bp):continue
    k=self.key(a,i,ap,bp)
    if best is None or k>best[0]:best=(k,i)
   if best:result.append(best[1]);selected.append(self.profiles[best[1]])
  return result
 def validate(self,a,scope,recs):
  x=self.p[a];ap=self.profiles[a];seen=set();roles=set();selected=[]
  if recs and self.r.seed_guard(x,ap):raise ValueError('unsupported seed')
  for i in recs:
   y=self.p[i];bp=self.profiles[i];f=fam(y);role=bp['root']
   if f==fam(x) or f in seen or role in roles or not self.v2.eligible(x,y,scope) or self.guards[i] or self.r.pair_guard(x,y,ap,bp) or self.r.slate_guard(ap,selected,bp):raise ValueError('M6 invalid exact candidate')
   seen.add(f);roles.add(role);selected.append(bp)
  if len(recs)>2:raise ValueError('too many results')
 def compare(self,a,scope,recs):return self.rank(a,scope,True)
def prepare(name):
 # Avoid importing same basename modules from different research dirs in a single process.
 from importlib.util import spec_from_file_location,module_from_spec
 mod=import_at('precompute_source_loader',ROOT/'similarity-pilot/pilot.py')
 p=mod.load(SRC);ids=source_ids();assert len(ids)==105542 and set(ids)==set(p)
 return (M5(p,ids,exact=name=='m5-v6-exact-top3') if name.startswith('m5-') else M6(p,ids)),ids
