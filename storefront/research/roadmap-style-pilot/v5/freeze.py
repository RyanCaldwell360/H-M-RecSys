"""Fixed disjoint audit seeds, selected before any V5 scoring.
No evaluation candidate imported here."""
import json,hashlib,random,re,sys,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v2'))
import pilot as old
rows=old.load();byid={x['id']:x for x in rows}
old_seeds=[t for f in (HERE.parent/'seed-tasks.json',HERE.parent/'v2/seed-tasks.json',HERE.parent/'v3/seed-tasks.json',HERE.parent/'v4/seed-tasks.json') for t in json.load(f.open())]
prior={old.family(byid[t['id']]) for t in old_seeds};assert len(prior)==len(old_seeds)==320
seed='hm-style-v5-new-control-holdout-20261228'
rank=lambda x,slot:hashlib.sha256((seed+'|'+slot+'|'+x['id']).encode()).hexdigest()
selected=[]
seen=set(prior)
# These selectors are risk strata, not recommendations or verified intent.
SPORT=r'\b(?:sports?|training|running|workout|gym|yoga|athletic|quick[ -]drying|fast[ -]drying)\b'
DRESSY=r'\b(?:tailored|suit\s+trousers|formal|tuxedo|cocktail|evening|lace|glitter|silk|satin|sequin)\b'
WARM=r'\b(?:sleeveless|short[ -]sleeve(?:d|s)?|shorts|sandals|espadrilles|jute|straw|linen)\b'
COLD=r'\b(?:wool|padded\s+jacket|puffer|parka|down\s+jacket|pile[ -]lined|thermal|fleece)\b'
def txt(a):return (a.get('description') or '')
def tags(a):return (a.get('name') or '')+' '+txt(a)
def test(p):return lambda a:bool(re.search(p,txt(a),re.I))
def test_any(p):return lambda a:bool(re.search(p,tags(a),re.I))
def path_has(s):return lambda a:s in a['path']
slot_map={
 old.T:[('literal_sport',test(SPORT)),('dressy_construction',test(DRESSY)),('warm_weather_proxy',test(WARM)),('cold_weather_proxy',test(COLD)),('general',lambda a:True)],
 old.B:[('literal_sport',test(SPORT)),('dressy_construction',test(DRESSY)),('warm_weather_proxy',test(WARM)),('special_fit_cue',test_any(r'\b(?:mama|maternity|petite|nursing|under\s+the\s+tummy)\b')),('general',lambda a:True)],
 old.D:[('dressy_construction',test(DRESSY)),('warm_weather_proxy',test(WARM)),('cold_weather_proxy',test(COLD)),('one_piece_layering',test(r'\b(?:dungarees?|jumpsuits?|boiler\s+suit)\b')),('general',lambda a:True)],
 old.J:[('literal_technical',test(SPORT+r'|\b(?:windbreaker|water[ -]repellent|waterproof|windproof)\b')),('dressy_construction',test(DRESSY)),('cold_weather_proxy',test(COLD)),('light_layer_proxy',test(r'\b(?:unlined|lightweight|linen)\b')),('general',lambda a:True)],
 old.S:[('literal_athletic',test(SPORT)),('fashion_footwear',test(r'\b(?:platform|decorative|bow|high\s+heel|covered\s+heels?|pointed\s+toes?|patent|slip[ -]on)\b')),('open_footwear',test(r'\b(?:sandals|espadrilles|flip[ -]flops|slides)\b')),('cold_weather_shoe',test(r'\b(?:boots|pile\s+linings?|faux\s+fur)\b')),('general',lambda a:True)],
 old.A:[('attachment_belt',path_has('fresh_accessories_belts')),('warm_weather_headwear',test(r'\b(?:straw|sun\s+hat|paper\s+straw)\b')),('cold_weather_scarf',test(r'\b(?:knit|wool|fleece)\b')),('jewellery',path_has('fresh_accessories_jewellery')),('general',lambda a:True)],
 old.G:[('sports_or_gym_cue',test_any(r'\b(?:gym|sports?|training|workout)\b')),('straw_or_light_bag',test(r'\b(?:straw|canvas|jute)\b')),('backpack',path_has('fresh_bags_cases_backpacks')),('small_bag',test(r'\b(?:small|mini)\s+(?:bag|shoulder\s+bag|handbag)\b')),('general',lambda a:True)],
}
for cat in old.MAP:
 for scope in ('historical','archive'):
  pool=[a for a in rows if old.root(a)==cat and a['department'] in old.ADULT and old.photo(a) and old.cat_safe(a) and (old.active(a) if scope=='historical' else not old.active(a))]
  for slot,pred in slot_map[cat]:
   opts=[a for a in pool if old.family(a) not in seen and pred(a)]
   fallback=False
   if not opts:opts=[a for a in pool if old.family(a) not in seen];fallback=True
   assert opts,(cat,scope,slot)
   a=min(opts,key=lambda x:rank(x,cat+'|'+scope+'|'+slot));seen.add(old.family(a))
   selected.append({'id':a['id'],'scope':scope,'stratum':cat,'risk_slot':slot,'risk_slot_fallback':fallback})
for cat in ['fresh_sleepwear','fresh_swimwear','fresh_underwear_socks','fresh_tech_accessories','fresh_pet_wear']:
 for scope in ('historical','archive'):
  pool=[a for a in rows if old.root(a)==cat and old.photo(a) and old.family(a) not in seen and (old.active(a) if scope=='historical' else not old.active(a))]
  requested=cat
  fallback=False
  if not pool:
   for repl in ('fresh_personal_care','fresh_clothing_care','fresh_toys','fresh_costumes'):
    pool=[a for a in rows if old.root(a)==repl and old.photo(a) and old.family(a) not in seen and (old.active(a) if scope=='historical' else not old.active(a))]
    if pool:fallback=True;break
  assert pool,(cat,scope)
  a=min(pool,key=lambda x:rank(x,cat+'|'+scope));seen.add(old.family(a))
  selected.append({'id':a['id'],'scope':scope,'stratum':'unsupported:'+old.root(a),'requested_control_root':requested,'risk_slot':'specialist_control','risk_slot_fallback':fallback})
assert len(selected)==80 and len({old.family(byid[t['id']]) for t in selected})==80
assert not ({old.family(byid[t['id']]) for t in selected}&prior)
file=HERE/'seed-tasks.json';content=json.dumps(selected,indent=2)
if file.exists():assert file.read_text()==content
else:file.write_text(content)
print('Frozen',len(selected),hashlib.sha256(content.encode()).hexdigest(),'prior disjoint families',len(prior),'fallback slots',sum(t['risk_slot_fallback'] for t in selected))
print(collections.Counter(t['risk_slot'] for t in selected))
