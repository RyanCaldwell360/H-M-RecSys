"""Agent-authored manual task taxonomy (not derived from v12 outputs or real user traffic).
Generate exactly 100 source-proxy relevance queries and 28 integrity/smoke scenarios.
"""
import json, hashlib
from pathlib import Path
out=Path(__file__).parent
rows=[]
def add(q,t,*,group='category',color=None,dept=None,text=None,desc=None,scope='active'):
    c={"types":t.split("|")}
    if color:c["colour_master"]=color.split("|")
    if dept:c["source_index_group"]=dept.split("|")
    if text:c["text_regex"]=text
    if desc:c["description_regex"]=desc
    rows.append({"id":f"B{len(rows)+1:03}","query":q,"group":group,"scope":scope,"source_criteria":c})
# 22 bread-and-butter product-finding tasks (source type; no model tags used).
for q,t in [
 ('t-shirts','T-shirt'),('sweaters','Sweater'),('hoodies','Hoodie'),('cardigans','Cardigan'),
 ('jackets','Jacket'),('coats','Coat'),('blazers','Blazer'),('dresses','Dress'),
 ('skirts','Skirt'),('shorts','Shorts'),('trousers','Trousers'),('leggings','Leggings/Tights'),
 ('sneakers','Sneakers'),('boots','Boots'),('sandals','Sandals'),('handbags','Bag|Cross-body bag|Shoulder bag|Tote bag'),
 ('sunglasses','Sunglasses'),('earrings','Earring|Earrings'),('scarves','Scarf'),('bras','Bra'),
 ('swimsuits','Swimsuit'),('pajamas','Pyjama set|Pyjama jumpsuit/playsuit')]: add(q,t)
# 20 colour intents; exact independent source colour-family representation.
for q,t,c in [
 ('black t-shirt','T-shirt','Black'),('white shirt','Shirt','White'),('blue dress','Dress','Blue'),
 ('pink cardigan','Cardigan','Pink'),('grey sweater','Sweater','Grey'),('red skirt','Skirt','Red'),
 ('black hoodie','Hoodie','Black'),('beige coat','Coat','Beige'),('black jacket','Jacket','Black'),
 ('brown boots','Boots','Brown'),('white sneakers','Sneakers','White'),('black sandals','Sandals','Black'),
 ('green trousers','Trousers','Green'),('blue shorts','Shorts','Blue'),('red swimsuit','Swimsuit','Red'),
 ('yellow dress','Dress','Yellow'),('pink bra','Bra','Pink'),('gold earrings','Earring|Earrings','Metal'),
 ('white socks','Socks','White'),('black bag','Bag|Cross-body bag|Shoulder bag|Tote bag','Black')]:
    # Gold is not equivalent to all metals: enforce literal gold-colour wording in source text.
    add(q,t,group='colour',color=c,text=r'\bgold(?:-colou?red|en)?\b' if q=='gold earrings' else None)
# 17 material/fabric intents: literal description evidence only.
for q,t,rx in [
 ('cotton t-shirt','T-shirt',r'\bcotton\b'),('linen trousers','Trousers',r'\blinen\b'),
 ('wool coat','Coat',r'\bwool\b'),('wool sweater','Sweater',r'\bwool\b'),
 ('cashmere sweater','Sweater',r'\bcashmere\b'),('viscose blouse','Blouse',r'\bviscose\b'),
 ('satin dress','Dress',r'\bsatin\b'),('denim jacket','Jacket',r'\bdenim\b'),
 ('denim shorts','Shorts',r'\bdenim\b'),('lace bra','Bra',r'\blace\b'),
 ('fleece jacket','Jacket',r'\bfleece\b'),('corduroy trousers','Trousers',r'\bcorduroy\b'),
 ('velvet dress','Dress',r'\bvelvet\b'),('chiffon blouse','Blouse',r'\bchiffon\b'),
 ('rib-knit cardigan','Cardigan',r'\brib(?:bed)?[- ]knit(?:ted)?\b'),
 ('jersey dress','Dress',r'\bjersey\b'),('silk scarf','Scarf',r'\bsilk\b')]: add(q,t,group='fabric',desc=rx)
# 19 detailed feature/fit intents; independent textual support for each requested feature.
jeans=r'\bjeans\b|\bdenim\b'
for q,t,rx,text in [
 ('black high waist jeans','Trousers',r'\bhigh[- ]waist(?:ed)?\b|\bhigh[- ]rise\b',jeans),
 ('wide leg jeans','Trousers',r'\bwide[- ]legs?\b',jeans),
 ('skinny jeans','Trousers',r'\bskinny\b',jeans),
 ('slim jeans','Trousers',r'\bslim(?:[- ]fit)?\b',jeans),
 ('straight leg jeans','Trousers',r'\bstraight[- ]legs?\b',jeans),
 ('low rise jeans','Trousers',r'\blow[- ]waist(?:ed)?\b|\blow[- ]rise\b',jeans),
 ('cropped trousers','Trousers',r'\bcropped\b',None),
 ('flared trousers','Trousers',r'\bflared\b',None),
 ('v neck t-shirt','T-shirt',r'\bv[- ]neck\b',None),
 ('round neck top','Top|Vest top|T-shirt',r'\b(?:round|crew)[- ]neck\b',None),
 ('long sleeve shirt','Shirt',r'\blong[- ]sleeves?\b',None),
 ('sleeveless blouse','Blouse',r'\bsleeveless\b',None),
 ('puff sleeve dress','Dress',r'\bpuff(?:ed)?[- ]sleeves?\b',None),
 ('wrap dress','Dress',r'\bwrap(?:[- ]over)?\b',None),
 ('maxi dress','Dress',r'\bmaxi\b|\b(?:ankle|floor)[- ]length\b|\blong\b[^.]{0,10}\bdress\b',None),
 ('striped shirt','Shirt',r'\bstrip(?:e|ed|es)\b',None),
 ('drawstring trousers','Trousers',r'\bdrawstring\b',None),
 ('waterproof jacket','Jacket',r'\bwaterproof\b',None),
 ('padded bra','Bra',r'(?<!un)\bpadded\b',None)]: add(q,t,group='feature',text=text,desc=rx,color='Black' if q.startswith('black') else None)
# 12 audience situations: source groups, not model-learned categories.
for q,t,d in [
 ('mens denim jacket','Jacket','Menswear'),('mens white shirt','Shirt','Menswear'),
 ('mens hoodie','Hoodie','Menswear'),('mens slim trousers','Trousers','Menswear'),
 ('women black dress','Dress','Ladieswear'),('women wool coat','Coat','Ladieswear'),
 ('women sandals','Sandals','Ladieswear'),('kids sneakers','Sneakers','Baby/Children'),
 ('kids rain jacket','Jacket','Baby/Children'),('kids pyjamas','Pyjama set|Pyjama jumpsuit/playsuit','Baby/Children'),
 ('sport leggings','Leggings/Tights','Sport'),('sport bra','Bra','Sport')]:
    desc={'mens denim jacket':r'\bdenim\b','mens slim trousers':r'\bslim\b','women wool coat':r'\bwool\b','kids rain jacket':r'\brain\b|\bwaterproof\b|\bwater[- ]repellent\b'}.get(q)
    add(q,t,group='audience',dept=d,color='White' if q=='mens white shirt' else 'Black' if q=='women black dress' else None,desc=desc)
# 10 alternate spelling/vernacular query routes, each with explicit product intent.
for q,t,desc in [
 ('pants','Trousers',None),('tees','T-shirt',None),('sweatshirt','Sweater',r'\bsweatshirt\b|\bsweat(?:shirt)? fabric\b'),
 ('jumper','Sweater',None),('trainers','Sneakers',None),('gray hoodie','Hoodie',None),
 ('swimming costume','Swimsuit',None),('puffer jacket','Jacket',r'\b(?:puffer|padded|quilted)\b'),
 ('zip up hoodie','Hoodie',r'\bzip\b|\bzipper\b'),('summer linen shirt','Shirt',r'\blinen\b')]:
    add(q,t,group='vernacular',desc=desc,color='Grey' if q=='gray hoodie' else None)
assert len(rows)==100, len(rows)
# Smoke cases: benchmark claims are integrity/semantics, not rank relevance.
# Category & facet predicates here deliberately use the learned index as the filter contract.
smoke=[
 ('active_scope','', 'scope'),('archive_scope','assortment=archive','scope'),('pictured_scope','assortment=pictured','scope'),
 ('women','department=Women','facets'),('men','department=Men','facets'),('kids','department=Kids','facets'),('baby','department=Baby','facets'),
 ('black','colour=Black','facets'),('two_colours','colour=Black&colour=Blue','facets'),
 ('cotton','material=cotton','facets'),('cotton_wool_or','material=cotton&material=wool','facets'),
 ('cotton_black_and','material=cotton&colour=Black','facets'),('wool_blue_women','material=wool&colour=Blue&department=Women','facets'),
 ('denim_jeans','category=fresh_bottoms_jeans&fabric=denim','facets'),('high_rise_black_jeans','category=fresh_bottoms_jeans&colour=Black&rise=high','facets'),
 ('wide_leg_pants','category=fresh_bottoms_trousers&leg_shape=wide','facets'),
 ('dress_root','category=fresh_dresses_one_pieces','facets'),('red_vneck_dress','category=fresh_dresses_one_pieces_dresses&colour=Red&neckline=v_neck','facets'),
 ('long_sleeve_tops','category=fresh_tops&sleeve_length=long','facets'),('archive_waterproof_coat','assortment=archive&category=fresh_jackets_coats&performance=waterproof','facets'),
 ('archive_pink_bra','assortment=archive&colour=Pink&cup_construction=padded','facets'),
 ('pattern_stripe','appearance=Stripe&department=Women','facets'),('pictured_material','assortment=pictured&material=linen','facets'),
 ('empty_impossible_attributes','category=fresh_bottoms_jeans&cup_construction=underwired&neckline=one_shoulder','facets'),
 ('actual_family','q=0892823','family'),('actual_red_variant','q=0892823&colour=Red','family'),
 ('pagination','q=black','pagination'),('saved_variants','assortment=archive','saved')]
s=[dict(id=f"S{i:02}",label=x[0],params=x[1],kind=x[2]) for i,x in enumerate(smoke,1)]
a={"version":"M0-v12-frozen","origin":"Hand-authored before execution; relevance proxies use independent original H&M source rows, not learned tags/search output","relevance_tasks":rows,"smoke_tasks":s}
p=out/'tasks.json';p.write_text(json.dumps(a,indent=2,ensure_ascii=False)+'\n')
(out/'tasks.sha256').write_text(hashlib.sha256(p.read_bytes()).hexdigest()+'  tasks.json\n')
print(len(rows),len(s),hashlib.sha256(p.read_bytes()).hexdigest())
