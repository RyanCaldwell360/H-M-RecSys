"""Unblind already-frozen independently authored V5 source-text judgments."""
import json,hashlib,collections
from pathlib import Path
P=Path(__file__).parent
f=P/'blind-variant-ux-judgments.json'
assert hashlib.sha256(f.read_bytes()).hexdigest()=='89fe65c412b25b37edbfb811ff825caa819bfc62972ad1b2d4a530555e605625'
assert hashlib.sha256((P/'blind-packet.json').read_bytes()).hexdigest()=='568dab14af0fedb4609eaf4bbff78749c0abf2d33029888b7e0d281f1e987bab'
j=json.load(f.open())['slates'];k={str(a['task']):a for a in json.load((P/'blind-key.json').open())};res=json.load((P/'results.json').open())
m={x:collections.Counter() for x in ['v4','v5']};pref=collections.Counter();both=collections.Counter();u=[];controls=collections.Counter()
for x in j:
 key=k[str(x['task'])];r=res[int(x['task'])-1]
 for a in 'AB':
  v=key[a];marks=x[a].replace('-','');assert len(marks)==len(r[v])
  m[v].update(marks)
  for i,(mark,y) in enumerate(zip(marks,r[v])):
   if mark!='Y':u.append(dict(task=x['task'],method=v,item=y['id'],seed=r['seed']['id'],mark=mark,reason=x['reason']))
 p=key.get(x['preference'],x['preference']);pref[p]+=1
 if r['v4'] and r['v5']:both[p]+=1
 if r['stratum'].startswith('unsupported:'):
  controls['count']+=1
  if not r['v4'] and not r['v5']:controls['both_abstain']+=1
out={'independent_counts':m,'preference_all80':pref,'preference_both_nonempty':both,'controls':controls,'supported_root_nonempty':{v:sum(bool(r[v]) and not r['stratum'].startswith('unsupported:') for r in res) for v in m},'non_yes_item_notes':u}
(P/'independent-audit-summary.json').write_text(json.dumps(out,indent=2)+'\n')
