"""Research-only dual labels and literal shorthand expansions. No IDs, sample or labels read."""
import re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'title-pilot-v3'))
from candidate_v3 import interpret,TYPE_NOUNS
SLEEVE_TOKEN=re.compile(r'(?<!\w)(LS|SS|L/S|S/S)(?!\w)',re.I)
PACK_TOKEN=re.compile(r'(?<!\w)(\d+)\s*[- ]?(P|PK|PCS|PACK)(?!\w)',re.I)
SLEEVE_TEXT={'long':re.compile(r'\blong[- ]sleeved\b|\blong(?:\s+(?:raglan|puff|balloon|wide))? sleeves\b',re.I),'short':re.compile(r'\bshort[- ]sleeved\b|\bshort(?:\s+(?:raglan|puff|balloon|frilled))? sleeves\b',re.I)}
SLEEVE_TYPES=set(TYPE_NOUNS)-{'Skirt','Shorts','Trousers'}|{'Top','Vest top','Polo shirt','Blouse','Bodysuit','Pyjama jumpsuit/playsuit','Jumpsuit/Playsuit','Outdoor overall','Underwear body'}
NOUNS={**TYPE_NOUNS,
 'Top':[('top',r'top'),('tunic',r'tunic'),('camisole',r'camisole')],
 'Vest top':[('tank top',r'tank top|vest top'),('camisole',r'camisole'),('top',r'top')],
 'Polo shirt':[('polo shirt',r'polo shirt')],
 'Leggings/Tights':[('leggings',r'leggings'),('tights',r'tights')],
 'Bra':[('sports bra',r'sports bra'),('balconette bra',r'balconette bra'),('bralette',r'bralette'),('bra',r'bra')],
 'Underwear bottom':[('Brazilian briefs',r'brazilian briefs'),('hipster briefs',r'hipster briefs'),('shortie briefs',r'shortie briefs'),('thong briefs',r'thong briefs'),('boxer briefs',r'boxer briefs'),('trunks',r'trunks'),('briefs',r'briefs')],
 'Socks':[('socks',r'socks')],
 'Underwear Tights':[('tights',r'tights'),('stockings',r'stockings')],
 'Bodysuit':[('bodysuit',r'bodysuits?')],
 'Swimsuit':[('swimsuit',r'swimsuit')],
 'Swimwear bottom':[('swim shorts',r'swim shorts'),('bikini bottoms',r'bikini bottoms')],
 'Bikini top':[('bikini top',r'bikini top')],
 'Pyjama set':[('pajamas',r'pyjamas|pajamas')],
 'Pyjama jumpsuit/playsuit':[('one-piece pajamas',r'all[- ]in[- ]one (?:pyjamas|pajamas)')],
 'Jumpsuit/Playsuit':[('jumpsuit',r'jumpsuit'),('playsuit',r'playsuit')],
 'Bag':[('shoulder bag',r'shoulder bag'),('weekend bag',r'weekend bag'),('handbag',r'handbag'),('backpack',r'backpack')],
 'Scarf':[('tube scarf',r'tube scarf'),('scarf',r'scarf')],
 'Sneakers':[('high-top sneakers',r'hi[- ]tops'),('sneakers',r'trainers|sneakers')],
 'Boots':[('boots',r'boots')],
 'Sandals':[('sandals',r'sandals')],
 'Earring':[('hoop earrings',r'hoop earrings'),('earrings',r'earrings')],
 'Earrings':[('hoop earrings',r'hoop earrings'),('earrings',r'earrings')],
}
# Known source introductory qualifiers may precede noun, not used as assertions unless selected.
PREFIX=r'(?:(?:baby exclusive|conscious exclusive|studio collection)\.\s*)?(?:an?\s+)?(?:(?:short|long|soft|fine|thin|lightweight|padded|lined|fully lined|non[- ]wired|underwired|seamless|knitted|pattern[- ]knit|patterned|printed|striped|fitted|loose[- ]fit(?:ting)?|close[- ]fit(?:ting)?|high[- ]waisted|low[- ]waisted|short[- ]sleeved|long[- ]sleeved|sleeveless|calf[- ]length|knee[- ]length|ankle[- ]length|rib[- ]knit(?:ted)?|fine[- ]knit(?:ted)?|cable[- ]knit(?:ted)?|straight[- ]cut|wide[- ]leg(?:ged)?|double[- ]breasted|single[- ]breasted|cropped|oversized|cotton|denim|metal|stretchy|stretch|classic|regular[- ]fit|slim[- ]fit)[ ,]+){0,5}'
TYPE_RISK=re.compile(r'\b(?:fancy dress|costume|dance costume|set with|set of|matching (?:top|bottom|trousers|shorts|dress|bra|hat)|body with|with (?:a|an) matching)\b',re.I)
# exact count and explicit lexical unit. Counts are accepted only in initial product statement.
NUM={str(i):i for i in range(2,13)}|dict(zip('two three four five six seven eight nine ten eleven twelve'.split(),range(2,13)))
N=r'(?P<n>\d+|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)'
PACK_TEXT=[
 ('pack',re.compile(r'^\s*pack of\s+'+N+r'\b',re.I)),
 ('pack',re.compile(r'^\s*'+N+r'[- ]pack\b',re.I)),
 ('pairs',re.compile(r'^\s*'+N+r'\s+pairs of\b',re.I)),
 ('pieces',re.compile(r'^\s*'+N+r'[- ]piece set\b',re.I)),
 ('pieces',re.compile(r'^\s*set of\s+'+N+r'\s+pieces\b',re.I)),
 # Named countable primary items only, not grams, straps, compartments, hooks, buttons, sleeves, or secondary items.
 ('items',re.compile(r'^\s*'+N+r'\s+(?:(?:soft|cotton|jersey|different|printed|matching|short[- ]sleeved|long[- ]sleeved)\s+){0,3}(?:shirts|t[- ]shirts|tops|bodysuits|briefs|bras|dresses|shorts|leggings|trunks|hairbands|scrunchies|necklaces|bracelets|patches|lip balms|scarf|scarves)\b',re.I))
]
def ev(desc,m,dimension,value):return {'dimension':dimension,'value':value,'start':m.start(),'end':m.end(),'text':m.group()}
def explicit_pack(desc):
 for unit,pat in PACK_TEXT:
  m=pat.search(desc)
  if m:
   count=NUM.get(m.group('n').lower());return (count,unit,ev(desc,m,'quantity',count)) if count else None
 return None
def explicit_sleeve(desc,typ):
 if typ not in SLEEVE_TYPES or TYPE_RISK.search(desc):return None
 found=[(kind,m) for kind,p in SLEEVE_TEXT.items() if (m:=p.search(desc))]
 if len(found)!=1:return None
 kind,m=found[0]
 return kind,ev(desc,m,'sleeve_length',kind)
def subtitle(desc,typ):
 # V3 strict detailed descriptor only with literal primary noun and modifiers.
 if typ not in NOUNS or TYPE_RISK.search(desc):return None
 detailed=interpret(desc,typ)
 if detailed:
  title,e=detailed
  return {'text':title,'evidence':e,'kind':'specific_type_feature'}
 # Fallback primary noun must be in initial source clause with bounded unasserted qualifiers.
 for label,pat in sorted(NOUNS[typ],key=lambda t:-len(t[0])):
  m=re.match(r'^'+PREFIX+r'(?P<noun>'+pat+r')\b',desc,re.I)
  if not m:continue
  e=[{'dimension':'noun','value':label,'start':m.start('noun'),'end':m.end('noun'),'text':m.group('noun')}]
  # Only unambiguous main garment sleeve evidence, no performance, quantity, composition or patterns.
  sl=explicit_sleeve(desc,typ)
  if sl:
   kind,span=sl;e.append(span); title=kind.capitalize()+'-sleeve '+label
  else:title=label[0].upper()+label[1:]
  return {'text':title,'evidence':e,'kind':'specific_type_feature' if sl else 'type_only'}
 return None
def expand_raw(raw,desc,typ):
 replacements=[];unresolved=[]
 sl=explicit_sleeve(desc,typ);pack=explicit_pack(desc)
 for m in SLEEVE_TOKEN.finditer(raw):
  token=m.group().replace('/','').lower();wanted='long' if token=='ls' else 'short'
  if not sl or sl[0]!=wanted:unresolved.append({'token':m.group(),'reason':'no_matching_unambiguous_main_sleeve_evidence'});continue
  replacements.append({'start':m.start(),'end':m.end(),'raw':m.group(),'replacement':wanted.capitalize()+'-sleeve','evidence':sl[1]})
 for m in PACK_TOKEN.finditer(raw):
  n=int(m.group(1))
  if not pack or pack[0]!=n:unresolved.append({'token':m.group(),'reason':'no_matching_explicit_primary_quantity'});continue
  _,unit,e=pack
  t=m.group(2).lower()
  if unit=='pieces':
   if t in {'pk','pack'}:unresolved.append({'token':m.group(),'reason':'pack_versus_set_ambiguous'});continue
   replacement=f'{n}-piece'
  elif unit=='pairs':replacement=f'{n}-pair pack' if t in {'p','pk','pack'} else None
  elif unit in {'items','pack'}:replacement=f'{n}-pack' if t in {'pk','pack','p'} else None
  else:replacement=None
  if replacement is None:unresolved.append({'token':m.group(),'reason':'unit_ambiguous'});continue
  replacements.append({'start':m.start(),'end':m.end(),'raw':m.group(),'replacement':replacement,'evidence':e})
 text=raw
 for x in sorted(replacements,key=lambda z:-z['start']):text=text[:x['start']]+x['replacement']+text[x['end']:]
 return {'raw_style':raw,'expanded_style':text,'expansions':replacements,'unresolved':unresolved}
def norm(s):return re.sub(r'[^a-z0-9]+',' ',s.lower()).strip()
def family(items,rep):
 if len({x['type'] for x in items})!=1 or len({x['description'] for x in items})!=1:
  return {'status':'abstain','reason':'source_type_or_description_conflict','primary_descriptor':None,'variants':[{'article_id':a['id'],'raw_style':a['original_name'],'expanded_style':a['original_name'],'expansions':[],'unresolved':[]} for a in items]}
 typ=items[0]['type'];desc=items[0]['description'];d=subtitle(desc,typ)
 variants=[{'article_id':a['id'],**expand_raw(a['original_name'],desc,typ)} for a in items]
 # Type-only descriptor that repeats any raw style category is redundant; a type-plus-feature must add a supported detail.
 if d and all(set(norm(d['text']).split())<=set(norm(v['expanded_style']).split()) for v in variants):d=None
 # Keep original style visible/searchable; expansion is optional readable rendering only.
 # Primary descriptor and style are distinct, both retained. No family-level new quantity.
 has_exp=any(v['expansions'] for v in variants)
 return {'status':'proposed' if d or has_exp else 'abstain','reason':None if d or has_exp else 'no_verified_nonredundant_detail_or_expansion','primary_descriptor':d,'variants':variants}
