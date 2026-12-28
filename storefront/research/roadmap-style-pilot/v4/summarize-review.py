"""Unblind already-frozen independently authored V4 source-text judgments."""
import json,hashlib,collections
from pathlib import Path
P=Path(__file__).parent
f=P/'blind-variant-ux-judgments.json'
assert hashlib.sha256(f.read_bytes()).hexdigest()=='4a6eb6254f04725bae898b629c6e8670837489467d48b157a72c57469cab00fe'
assert hashlib.sha256((P/'blind-packet.json').read_bytes()).hexdigest()=='f4f8e29179230e852fea882dc1f23bc66700c7889a1f6d2656e0c4455cc26c09'
j=json.load(f.open())['slates'];k={str(a['task']):a for a in json.load((P/'blind-key.json').open())};res=json.load((P/'results.json').open())
m={x:collections.Counter() for x in ['v3','v4']};pref=collections.Counter();both=collections.Counter();u=[];controls=collections.Counter()
for x in j:
 key=k[str(x['task'])];r=res[int(x['task'])-1]
 for a in 'AB':
  v=key[a];marks=x[a].replace('-','');assert len(marks)==len(r[v])
  m[v].update(marks)
  for i,(mark,y) in enumerate(zip(marks,r[v])):
   if mark!='Y':u.append(dict(task=x['task'],method=v,item=y['id'],seed=r['seed']['id'],mark=mark,reason=x['reason']))
 p=key.get(x['preference'],x['preference']);pref[p]+=1
 if r['v3'] and r['v4']:both[p]+=1
 if r['stratum'].startswith('unsupported:'):
  controls['count']+=1
  if not r['v3'] and not r['v4']:controls['both_abstain']+=1
out={'independent_counts':m,'preference_all80':pref,'preference_both_nonempty':both,'controls':controls,'supported_root_nonempty':{v:sum(bool(r[v]) and not r['stratum'].startswith('unsupported:') for r in res) for v in m},'non_yes_item_notes':u}
(P/'independent-audit-summary.json').write_text(json.dumps(out,indent=2)+'\n')
