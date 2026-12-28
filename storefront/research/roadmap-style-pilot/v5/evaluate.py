"""Compare popularity, V2, V3 on frozen fresh 80 seed tasks.
Blind V2 vs V3 for later independent reviewer. No site edits.
"""
import json,hashlib,collections,random,statistics
from pathlib import Path
import rules as V5
from rules import V4,v2
HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
pin=HERE/'seed-tasks.json'
assert sha(pin.read_bytes())=='136b1c64dad99bfab70a8c622b13be5738662b6eee63a881a0cc8a01a83103e2'
tasks=json.load(pin.open());rows=v2.load();byid={r['id']:r for r in rows};assert len(tasks)==80
old=[t['id'] for f in (HERE.parent/'seed-tasks.json',HERE.parent/'v2/seed-tasks.json',HERE.parent/'v3/seed-tasks.json',HERE.parent/'v4/seed-tasks.json') for t in json.load(f.open())]
assert not ({byid[t['id']]['productCode'] for t in tasks}&{byid[i]['productCode'] for i in old})
groups=collections.defaultdict(list)
for r in rows:groups[(v2.root(r),r['department'])].append(r)
# cache profile per exact article variant
profiles={r['id']:V5.profile(r) for r in rows}
prev_profiles={r['id']:V4.profile(r) for r in rows}
profiles_guards={r['id']:V5.candidate_guard(r,profiles[r['id']]) for r in rows}
prev_guards={r['id']:V4.candidate_guard(r,prev_profiles[r['id']]) for r in rows}
rejects=collections.Counter();seed_blocks=collections.Counter()
results=[];blind=[];key=[];rng=random.Random(712824)
for task in tasks:
 x=byid[task['id']];xp=profiles[x['id']];scope=task['scope'];base=[];old=[];new=[];selected=[];prev_selected=[];pp=prev_profiles[x['id']]
 seed_block=V5.seed_guard(x,xp)
 if seed_block:seed_blocks[seed_block]+=1
 for cat in v2.MAP.get(v2.root(x),[]):
  pool=[y for y in groups[cat,x['department']] if v2.eligible(x,y,scope)]
  if pool:
   y=max(pool,key=lambda y:(y['recentPurchaseCount'],y['id']))
   base.append(y)
  if not V4.seed_guard(x,pp):
   choices=[]
   for y in pool:
    yp=prev_profiles[y['id']]
    if prev_guards[y['id']] or V4.pair_guard(x,y,pp,yp) or V4.slate_guard(pp,prev_selected,yp):continue
    ev,_,_=V4.evidence(pp,yp);pal,_,_=V4.palette(pp,yp)
    tie=int(hashlib.sha256(('v4|'+x['id']+'|'+y['id']).encode()).hexdigest()[:8],16)
    choices.append((ev,pal,tie,y['id'],y))
   if choices:
    y=max(choices,key=lambda z:z[:4])[-1];old.append(y);prev_selected.append(prev_profiles[y['id']])
  if seed_block:continue
  choices=[]
  for y in pool:
   yp=profiles[y['id']]
   fail=profiles_guards[y['id']] or V5.pair_guard(x,y,xp,yp) or V5.slate_guard(xp,selected,yp)
   if fail:rejects[fail]+=1;continue
   ev,kind,why=V5.evidence(xp,yp);pal,pkind,pwhy=V5.palette(xp,yp)
   # source cue most important. Favor genuinely different nominal hue choices,
   # then stable seed-specific tie break (no paid model/popularity dependence).
   tie=int(hashlib.sha256(('v5|'+x['id']+'|'+y['id']).encode()).hexdigest()[:8],16)
   choices.append((ev,pal,tie,y['id'],y,kind,why,pkind,pwhy))
  if choices:
   z=max(choices,key=lambda a:a[:4]);y=z[4];selected.append(profiles[y['id']])
   new.append((y,z[5],z[6],z[7],z[8]))
 def details(lst):
  out=[];s=[]
  for y in lst:
   yp=profiles[y['id']]
   ev,kind,reason=V5.evidence(xp,yp);pal,pkind,pwhy=V5.palette(xp,yp)
   # universal V4 comparisons for all methods. These are rule flags only,
   # not independent audit results. Analyze seed, item and prior slate separately.
   out.append({**v2.compact(y),'v5_seed_guard':seed_block,
      'v5_candidate_guard':profiles_guards[y['id']],'v5_pair_guard':V5.pair_guard(x,y,xp,yp),
      'v5_slate_guard':V5.slate_guard(xp,s,yp),'evidence_kind':kind,'evidence_reason':reason,
      'palette_kind':pkind,'palette_reason':pwhy,'source_use':{k:v for k,v in yp.items() if k in {'explicit_sport_garment','explicit_athletic_shoe','formal','fit_risk','age_risk','special_use','cold_outer','cold_shoe','open_shoe','warm_garment','belt_attach','bag_purpose_risk','shoe_special'} and v}})
   s.append(yp)
  return out
 v5rows=[y for y,*_ in new]
 r={'task':len(results)+1,'scope':scope,'stratum':task['stratum'],'risk_slot':task['risk_slot'],'risk_slot_fallback':task['risk_slot_fallback'],
    'seed':v2.compact(x),'seed_v5_guard':seed_block,'popularity_baseline':details(base),'v4':details(old),'v5':details(v5rows)}
 results.append(r)
 methods=[('v4',old),('v5',v5rows)];rng.shuffle(methods)
 key.append({'task':r['task'],'A':methods[0][0],'B':methods[1][0]})
 # no scoring reasons or fields revealing method, reviewer uses same source cues
 blind.append({'task':r['task'],'scope':scope,'seed':v2.compact(x),'A':[v2.compact(y) for y in methods[0][1]],'B':[v2.compact(y) for y in methods[1][1]]})
 if r['task']%10==0:print('Scored',r['task'],'of 80',flush=True)
def summary(method):
 recs=[(t,r) for t in results for r in t[method]]
 nonempty=sum(bool(t[method]) for t in results)
 fam=collections.Counter(r['productCode'] for t,r in recs)
 slates=[tuple(r['productCode'] for r in t[method]) for t in results if t[method]]
 count_nonempty_eligible=sum(bool(t[method]) for t in results if not t['stratum'].startswith('unsupported:'))
 flags=collections.Counter()
 for t,r in recs:
  for k in ('v5_seed_guard','v5_candidate_guard','v5_pair_guard','v5_slate_guard'):
   if r[k]:flags[f'{k}:{r[k]}']+=1
 return {'tasks':len(results),'nonempty':nonempty,'supported_root_nonempty':count_nonempty_eligible,'unsupported_control_nonempty':sum(bool(t[method]) for t in results if t['stratum'].startswith('unsupported:')),
  'recommendations':len(recs),'mean_items_when_nonempty':round(len(recs)/max(nonempty,1),3),
  'distinct_families':len(fam),'top_5_family_occurrences':sum(v for _,v in fam.most_common(5)),'max_family_repetition':max(fam.values(),default=0),'unique_ordered_nonempty_slates':len(set(slates)),
  'v5_seed_policy_violations':sum(bool(r['v5_seed_guard']) for _,r in recs),'v5_candidate_policy_violations':sum(bool(r['v5_candidate_guard']) for _,r in recs),'v5_pair_violations':sum(bool(r['v5_pair_guard']) for _,r in recs),'v5_slate_violations':sum(bool(r['v5_slate_guard']) for _,r in recs),
  'v5_any_rule_violation_items':sum(any(r[k] for k in ('v5_seed_guard','v5_candidate_guard','v5_pair_guard','v5_slate_guard')) for _,r in recs),'rule_violation_reasons':flags,
  'evidence_kinds':collections.Counter(r['evidence_kind'] for _,r in recs),'palette_kinds':collections.Counter(r['palette_kind'] for _,r in recs),
  'same_known_nominal_seed_colour_items':sum(r['palette_kind']=='same_nominal_once' for _,r in recs),
  'slates_with_more_than_one_exact_nominal_match':sum(sum(r['palette_kind']=='same_nominal_once' for r in t[method])>1 for t in results),
  'slates_with_neutral_or_coarse_hue_alternative':sum(any(r['palette_kind'] in {'different_neutral','coarse_hue_alternative','seed_neutral_alternative'} for r in t[method]) for t in results),
  'same_seed_family':sum(t['seed']['productCode']==r['productCode'] for t,r in recs),
  'wrong_department':sum(t['seed']['department']!=r['department'] for t,r in recs),'wrong_historical_scope':sum(t['scope']=='historical' and not r['recentPurchaseCount'] for t,r in recs),
  'missing_exact_photo_reference':sum(not r['image'].endswith('/'+r['id']+'.webp') for t,r in recs),
  'no_duplicate_family_within_slate':all(len({r['productCode'] for r in t[method]})==len(t[method]) for t in results)}
metrics={m:summary(m) for m in ('popularity_baseline','v4','v5')}
assert metrics['v5']['v5_any_rule_violation_items']==0
assert metrics['v5']['same_seed_family']==metrics['v5']['wrong_department']==metrics['v5']['wrong_historical_scope']==metrics['v5']['missing_exact_photo_reference']==metrics['v5']['unsupported_control_nonempty']==0
assert metrics['v5']['slates_with_more_than_one_exact_nominal_match']==0
assert metrics['v5']['no_duplicate_family_within_slate']
out={'pin_sha256':sha(pin.read_bytes()),'seed_blocks':seed_blocks,'pool_rejection_counts':rejects,'methods':metrics,'independent_reviewer_results':None}
for name,data in [('results.json',results),('blind-packet.json',blind),('blind-key.json',key),('metrics.json',out)]: (HERE/name).write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(metrics,indent=2))
