"""Conservative V6 filter over frozen V4 candidate, with narrower primary and readable sleeve-only rules."""
import re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'title-pilot-v4'))
from candidate_v4 import family as v4_family,SLEEVE_TOKEN,PACK_TOKEN
# Pack or multiple item ambiguity is not safe to imply a singular offer.
PACK_RAW=re.compile(r'(?<!\w)\d+\s*[- ]?(?:p|pk|pcs|pack|piece(?:s)?|pairs?)(?!\w)|\b(?:multipack|multi[- ]pack|pack|set|kit|duo|trio|bundle)\b',re.I)
MULTI_OFFER=re.compile(r'\b(?:set (?:with|of)|(?:two|three|four|five|six|seven|eight|nine|ten|\d+)\s*(?:[- ]piece|[- ]pack)|pack of|multipack|multi[- ]pack|matching (?:dress|hat|shirt|trousers|shorts|top|t[- ]shirt|leggings|sweater|cardigan|flannel|bib|toy|jacket|bag|scarf|tie|bow tie)|(?:with|and)\s+(?:a\s+|an\s+)?(?:detachable\s+)?(?:bow tie|neck tie|tie or bow tie|waistcoat|matching set)|(?:includes?|supplied with|comes with)\s+(?:a\s+|an\s+)?(?:matching\s+)?(?:hat|top|bag|toy|t[- ]shirt|bow tie|trousers|sweater|socks|shorts|dress|jacket|scarf))\b',re.I)
# Compound product claims, quantity, price-like tokens or strong special-use conflicts aren't cleaned or asserted.
PRICE=re.compile(r'\b\d+[.,]\d{1,2}\b|\d+\s*:-|[$€£¥]|\bprice\b',re.I)
SPECIAL=re.compile(r'\b(?:maternity|nursing|costume|fancy dress|dance costume|sports?|swim(?:wear|ming|suit)?|functional|waterproof|water[- ]repellent|windproof|ski(?:ing)?)\b',re.I)
PLURAL_NOUN=re.compile(r'\b(?:bras|bralettes|bodysuits|tops|dresses|shirts|t[- ]shirts|sweaters|jumpers|pullovers|jackets|coats|cardigans|blouses|hoodies|skirts|playsuits|jumpsuits|swimsuits|bags|scarves)\b',re.I)
SLEEVE_NOUNS={
 'T-shirt':r'\b(?:t[- ]?shirts?|tees?)\b','Shirt':r'\bshirts?\b','Top':r'\b(?:tops?|tees?)\b','Blouse':r'\bblouses?\b',
 'Dress':r'\bdresses?\b','Sweater':r'\b(?:sweaters?|jumpers?|pullovers?)\b','Cardigan':r'\bcardigans?\b','Hoodie':r'\bhoodies?\b',
 'Jacket':r'\bjackets?\b','Coat':r'\bcoats?\b','Bodysuit':r'\bbodysuits?\b','Polo shirt':r'\bpolo(?:\s+shirts?)?\b',
}
# Only conventional shopper descriptors/no internal codes in the retained style string.
SHOP_TERMS=re.compile(r'\b(?:long|short|sleeve|sleeved|cotton|linen|jersey|denim|silk|wool|cashmere|ribbed|knit|knitted|relaxed|slim|fitted|regular|basic|printed|striped|floral|solid|round|crew|v[- ]neck|neck|collared|button|zip|puff|cable|satin|longline|cropped|shorter|oversized|loose|classic|soft|premium|organic|patterned|wide|straight|white|black|blue|red|green|brown|grey|gray|pink|beige|purple)\b',re.I)
OPAQUE_CODES=re.compile(r'\b(?:TP|TVP|PQ|SB|SG|BG|BB|OL|MC|WP|OWN|LIC|NLIC|SSG|SSB|SL|BD|CTN|FW|CE|ND|R-NECK|ES|HW|RW)\b',re.I)
def simple_raw_style(raw,typ):
 pat=SLEEVE_NOUNS.get(typ)
 if not pat or not re.search(pat,raw,re.I) or PRICE.search(raw) or PACK_RAW.search(raw) or OPAQUE_CODES.search(raw):return False
 # No opaque price/model/pack strings or punctuation other than the sleeve slash and simple hyphens.
 raw=SLEEVE_TOKEN.sub(' ',raw)
 if re.search(r'\d|[^\w\s-]',raw):return False
 raw=re.sub(pat,' ',raw,flags=re.I)
 raw=SHOP_TERMS.sub(' ',raw)
 residual=re.findall(r'\b\w+\b',raw)
 # At most one recognizable style word; preserve raw name as identity, not inferred brand.
 return len(residual)<=1 and all(3<=len(w)<=16 and w.isalpha() and not w.isupper() for w in residual)
def family(items,rep):
 base=v4_family(items,rep)
 def reject(reason):return {'status':'abstain','reason':reason,'primary_descriptor':None,'variants':[{'article_id':a['id'],'raw_style':a['original_name'],'expanded_style':a['original_name'],'expansions':[],'unresolved':[]} for a in items]}
 if base['status']!='proposed':return base
 desc=items[0]['description'];typ=items[0]['type'];allraw=[a['original_name'] for a in items]
 if any(PACK_RAW.search(x) for x in allraw) or MULTI_OFFER.search(desc):return reject('possible_pack_or_compound_offer')
 if any(PRICE.search(x) for x in allraw):return reject('price_or_price_like_style_identity')
 if SPECIAL.search(desc) or any(a.get('department')=='Sport' for a in items):return reject('specialized_use_source')
 d=base['primary_descriptor']
 if d and d['kind']=='specific_type_feature':
  noun=[e for e in d['evidence'] if e['dimension']=='noun']
  if len(noun)!=1 or not any(e['dimension']!='noun' for e in d['evidence']):return reject('no_primary_noun_and_feature')
  if PLURAL_NOUN.search(noun[0]['text']):return reject('plural_source_offer_uncertain')
  # Primary descriptor approval does not automatically approve expansions; display raw style exactly.
  return {'status':'proposed','reason':None,'primary_descriptor':d,'variants':[{'article_id':a['id'],'raw_style':a['original_name'],'expanded_style':a['original_name'],'expansions':[],'unresolved':v['unresolved']} for a,v in zip(items,base['variants'])]}
 # Type-only is not enough; optional sleeve-only only for a clear visible-style garment noun and no codes/price.
 if all(simple_raw_style(a['original_name'],typ) for a in items):
  vrows=base['variants']
  if any(v['expansions'] for v in vrows) and all(all(x['evidence']['dimension']=='sleeve_length' for x in v['expansions']) for v in vrows):
   # Require each variant that contains shorthand to be source verified; preserve original style on other variants.
   if all(not SLEEVE_TOKEN.search(v['raw_style']) or bool(v['expansions']) for v in vrows):
    return {'status':'proposed','reason':None,'primary_descriptor':None,'variants':vrows}
 return reject('no_specific_primary_or_clear_sleeve_style')
