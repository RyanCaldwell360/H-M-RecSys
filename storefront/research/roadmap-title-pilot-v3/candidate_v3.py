"""Strict opening-clause title eligibility research. No file I/O, no ID exceptions."""
import re
TYPE_NOUNS={
 'Dress': [('dress',r'dress'),('shirt dress',r'shirt[- ]dress'),('T-shirt dress',r't[- ]shirt dress'),('dungaree dress',r'dungaree dress'),('pinafore dress',r'pinafore dress')],
 'Skirt':[('skirt',r'skirt')],
 'Trousers':[('jeans',r'jeans'),('chinos',r'chinos'),('joggers',r'joggers'),('trousers',r'trousers|pants')],
 'T-shirt':[('T-shirt',r't[- ]shirt')],
 'Shirt':[('shirt',r'shirt')],
 'Blouse':[('blouse',r'blouse')],
 'Sweater':[('sweater',r'jumper|sweater|pullover')],
 'Cardigan':[('cardigan',r'cardigan')],
 'Hoodie':[('hoodie',r'hoodie')],
 'Jacket':[('jacket',r'jacket'),('denim jacket',r'denim jacket'),('bomber jacket',r'bomber jacket'),('biker jacket',r'biker jacket')],
 'Coat':[('coat',r'coat')],
 'Blazer':[('blazer',r'blazer')],
 'Shorts':[('shorts',r'shorts'),('denim shorts',r'denim shorts')],
}
MODS=[
 ('ankle-length',r'ankle[- ]length','length'),('calf-length',r'calf[- ]length','length'),('knee-length',r'knee[- ]length','length'),
 ('cropped',r'cropped','length'),('short',r'short','length'),('long',r'long','length'),
 ('high-waisted',r'high[- ]waisted','rise'),('low-waisted',r'low[- ]waisted','rise'),
 ('wide-leg',r'wide[- ]leg(?:ged)?','fit'),('straight-leg',r'straight[- ]leg(?:ged)?','fit'),('skinny-fit',r'skinny[- ]fit','fit'),
 ('slim-fit',r'slim[- ]fit','fit'),('regular-fit',r'regular[- ]fit','fit'),('relaxed-fit',r'relaxed[- ]fit','fit'),
 ('fitted',r'fitted|close[- ]fitting','fit'),('oversized',r'oversized','fit'),('straight-cut',r'straight[- ]cut','fit'),
 ('long-sleeve',r'long[- ]sleeved','sleeve'),('short-sleeve',r'short[- ]sleeved','sleeve'),('sleeveless',r'sleeveless','sleeve'),
 ('A-line',r'a[- ]line','shape'),('double-breasted',r'double[- ]breasted','construction'),('single-breasted',r'single[- ]breasted','construction'),
 ('rib-knit',r'rib[- ]knit(?:ted)?','texture'),('fine-knit',r'fine[- ]knit(?:ted)?','texture'),('cable-knit',r'cable[- ]knit(?:ted)?','texture'),
 ('cotton',r'cotton','texture'),('denim',r'denim','texture'),('linen',r'linen','texture'),('jersey',r'jersey','texture'),
 ('velour',r'velour','texture'),('corduroy',r'corduroy','texture'),('satin',r'satin','texture'),('chiffon',r'chiffon','texture'),
]
# Only direct main body source material/fabric; no inferred composition/percent or secondary panels.
BODY=[
 ('denim',r'denim'),('jersey',r'(?:cotton\s+)?jersey'),('corduroy',r'corduroy'),('satin',r'satin'),('chiffon',r'chiffon'),('velour',r'velour'),
 ('rib-knit',r'rib[- ]knit(?:ted)?'),('fine-knit',r'fine[- ]knit(?:ted)?'),('cable-knit',r'cable[- ]knit(?:ted)?'),
]
# Avoid specialized use, sets, brand/collection markers, patterns and ambiguous quantity entirely.
RISK=re.compile(r'\b(?:sports?|swim(?:wear|ming|suit)?|aquatic|pool|beach|running|cycling|ski(?:ing)?|rain(?:wear|coat)?|waterproof|water[- ]repellent|windproof|functional|maternity|nursing|costumes?|fancy dress|dance|uniform|school uniform|workwear|medical|shaping|compression|set with|set of|matching|multipack|multi[- ]pack|pack of|bundle|two[- ]piece|three[- ]piece|licensed|collab(?:oration)?|disney|marvel|nasa|star wars|harry potter|pokemon|pokémon|barbie|snoopy|mickey|minnie|studio collection)\b|[™®©]',re.I)
PACK=re.compile(r'\b\d+\s*[- ]?(?:pack|pk|pce|pcs|piece|pairs?|p\b)\b|\b(?:two|three|four|five|six|seven|eight|nine|ten)[- ]pack\b|\b(?:two|three|four|five|six|seven|eight|nine|ten|\d+)\s+(?:pieces?|garments?|pairs?)\b',re.I)
# New titles do not drop sport, package, subtype, material, fit, motif or other meaningful raw distinctions.
SHOP_WORD=re.compile(r'\b(?:polo|tunic|turtleneck|roll[- ]neck|v[- ]neck|crew[- ]neck|high[- ]neck|halter|camisole|bandeau|strapless|one[- ]shoulder|off[- ]shoulder|wrap(?:over)?|peplum|puff|balloon|ruffle|frill|lace|sequin|embroider\w*|print\w*|stripe\w*|check\w*|plaid|floral|pattern\w*|velvet|leather|wool|cashmere|silk|linen|cotton|denim|jersey|satin|mesh|fleece|cord|corduroy|knit\w*|rib\w*|velour|chiffon|crochet|cropped?|mini|maxi|midi|long|short|sleeveless|sleeves?|high|low|waist\w*|slim|skinny|straight|relaxed|oversized|wide|flared|bootcut|tapered|jeggings|treggings|cargo|chino\w*|biker|bomber|trench|parka|puffer|anorak|hood\w*|zip\w*|button\w*|tailor\w*|double[- ]breasted|single[- ]breasted|blaz\w*|jacket|coat|set|suit|vest|tank|pocket\w*|jogger\w*|pleat\w*|quilt\w*|padded|mama|petite|plus|big|tall|curve|shap\w*|mom|boyfriend|girlfriend|slouch\w*|paperbag|flare|basic|premium|organic|recycled|conscious|essential|black|white|grey|gray|blue|red|green|pink|orange|yellow|beige|navy|brown|purple)\b',re.I)
CODE=re.compile(r'\b(?:TVP|PQ|SB|SG|BB|BG|SS|LS|MC|WP|OWN|NLIC|LIC|CONSCIOUS|PREMIUM|PRICE ITEM)\b',re.I)
# Existing generic names need an explicit added attribute; single-token opaque style names also need >=1.
def normalize(t):return re.sub(r'[^a-z0-9]+',' ',t.lower()).strip()
def spans(text,start,end,part,value):return {'dimension':part,'value':value,'start':start,'end':end,'text':text[start:end]}
def interpret(desc,typ):
 # Strict lexical grammar: preserve every adjective before noun or abstain.
 if typ not in TYPE_NOUNS:return None
 for noun,pat in sorted(TYPE_NOUNS[typ],key=lambda t:-len(t[0])):
  n=re.search(r'\b(?:'+pat+r')\b',desc[:100],re.I)
  if not n:continue
  prefix=desc[:n.start()]
  pos=0
  m=re.match(r'(?:an?\s+)?',prefix,re.I);pos=m.end()
  claims=[]
  while pos<len(prefix):
   sep=re.match(r'[ ,]+',prefix[pos:])
   if sep:pos+=sep.end();continue
   found=False
   for val,pat2,part in sorted(MODS,key=lambda r:-len(r[0])):
    mm=re.match(r'(?:'+pat2+r')(?=$|[ ,])',prefix[pos:],re.I)
    if mm:
     claims.append(spans(desc,pos,pos+mm.end(),part,val));pos+=mm.end();found=True;break
   if not found:break
  if pos!=len(prefix) or len(claims)>2 or len({e['dimension'] for e in claims})!=len(claims):continue
  # Explicit direct body fabric immediately after primary noun, not lining or trims.
  tail=desc[n.end():]
  if not any(e['dimension']=='texture' for e in claims) and len(claims)<2:
   for val,pat2 in BODY:
    mm=re.match(r'\s+in\s+(?:a\s+)?(?:soft\s+|stretch(?:y)?\s+|lightweight\s+|sturdy\s+){0,2}('+pat2+r')\b',tail,re.I)
    if mm:
     claims.append(spans(desc,n.end()+mm.start(1),n.end()+mm.end(1),'texture',val));break
  # Do not generate a title where only generic noun is supported.
  if not claims:continue
  if noun.startswith('denim ') and any(e['dimension']=='texture' for e in claims):continue
  claims.sort(key=lambda e:({'length':0,'rise':1,'fit':2,'shape':3,'sleeve':4,'construction':5,'texture':6}[e['dimension']]))
  proposed=' '.join([c['value'] for c in claims]+[noun])
  return proposed[0].upper()+proposed[1:],claims+[spans(desc,n.start(),n.end(),'noun',noun)]
 return None
def raw_guard(raw,title,typ):
 # Raw literal title retained and searchable for every result. Require existing subtype tokens not lost.
 if RISK.search(raw) or PACK.search(raw) or CODE.search(raw):return 'raw_identity_use_or_quantity'
 raw_n=normalize(raw); proposed=normalize(title)
 if raw_n==proposed:return 'already_equivalent'
 # Remove explicit type synonyms and claim words already rendered. Only exact generic + single opaque name candidate.
 known=[x[0] for x in TYPE_NOUNS.get(typ,[])]
 noun_re=[x[1] for x in TYPE_NOUNS.get(typ,[])]
 stripped=raw
 # If a supported subtype appears, do not remove unless rendered.
 for label,pat in TYPE_NOUNS.get(typ,[]):
  if normalize(label) in proposed:
   stripped=re.sub(r'\b(?:'+pat+r')\b',' ',stripped,flags=re.I)
 for val,pat,part in MODS:
  if normalize(val) in proposed:stripped=re.sub(r'\b(?:'+pat+r')\b',' ',stripped,flags=re.I)
 # Preserve shorthand and specific terms by declining rather than normalizing uncertain identity.
 if SHOP_WORD.search(stripped):return 'meaningful_raw_information_preserved'
 if re.search(r'[/+&©®™]|\b[A-Z]{2,}\d+\b|\d',stripped):return 'unresolved_raw_code_or_identity'
 residual=normalize(stripped).split()
 if len(residual)>1:return 'raw_name_not_demonstrably_opaque'
 # A single non-shopping word may be a style/model name; do not remove its identity, retain as subtitle/search.
 if residual and (len(residual[0])<3 or len(residual[0])>16):return 'opaque_name_unresolved'
 if not residual and raw_n and set(proposed.split())<=set(raw_n.split()):return 'no_specificity_gain'
 return None
def candidate_family(items,representative):
 def abstain(reason):return {'status':'abstain','reason':reason,'title':None,'variants':[]}
 types={x['type'] for x in items};desc={x['description'] or '' for x in items}
 if len(types)!=1:return abstain('source_type_conflict')
 if len(desc)!=1:return abstain('source_description_conflict')
 typ=next(iter(types));d=next(iter(desc))
 if typ not in TYPE_NOUNS:return abstain('outside_narrow_garment_scope')
 if not d or RISK.search(d) or PACK.search(d) or any(x['department']=='Sport' for x in items):return abstain('specialized_use_quantity_or_set')
 # Never emit pattern or color in V3; opaque printed names and conflicting appearances are not resolved.
 result=interpret(d,typ)
 if not result:return abstain('no_strict_opening_clause_with_meaningful_detail')
 title,claims=result
 old={x['original_name'] for x in items}
 guards={raw_guard(name,title,typ) for name in old}
 if guards-{None}:return abstain('raw_guard:'+','.join(sorted(guards-{None})))
 return {'status':'proposed','reason':None,'title':title,'variants':[{'article_id':x['id'],'original_name':x['original_name'],'display_fallback':x['name'],'evidence':claims} for x in items],
         'utility_proxy':'strict_primary_noun_plus_explicit_modifier_and_preserved_raw_identity'}
