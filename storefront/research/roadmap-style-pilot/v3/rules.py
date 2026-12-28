"""Conservative Style-with V3 research rules, not a deployed app.
Positive use evidence must be literal source description. Raw name and
taxonomy only guard uncertain specialist/fit risks, never establish use.
"""
import re
from functools import lru_cache
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'v2'))
import pilot as v2
T,B,D,J,S,A,G=v2.T,v2.B,v2.D,v2.J,v2.S,v2.A,v2.G
MAP=v2.MAP
ADULT=v2.ADULT
RX=lambda p,s:re.search(p,s,re.I)
NEUTRAL=v2.NEUTRAL
UNKNOWN={'Unknown','undefined','',None}
# Full source description positive patterns; no naming-only usage claims.
SPORT_GARMENT=r'\b(?:sports?\s+(?:top|tank|vest|bra|shorts|trousers|jacket|tights|leggings|shirt|dress|bodysuit|wear)|running\s+(?:top|shorts|trousers|jacket|tights)|(?:training|workout|cycling|yoga|athletic)\s+(?:top|shorts|trousers|jacket|tights|leggings|wear)|fast[ -]drying\s+(?:functional\s+)?(?:fabric|material|jersey|mesh)|quick[ -]drying\s+(?:functional\s+)?(?:fabric|material|jersey|mesh))\b'
ATHLETIC_SHOE=r'\b(?:(?:running|training|athletic|sports?|football|tennis|basketball|gym|hiking)\s+(?:shoes|trainers|sneakers|boots)|(?:shoes|trainers|sneakers|boots)\s+(?:designed\s+)?for\s+(?:running|training|sports?|hiking|football|tennis|basketball|gym))\b'
SPORT_BAG=r'\b(?:sports?\s+bags?|gym\s+bags?|training\s+bags?|bags?\s+for\s+(?:sports?|training|gym|workout))\b'
FORMAL=r'\b(?:suit\s+trousers|tux(?:edo)?|formal\s+(?:wear|outfit|jacket|dress|shoes)|cocktail\s+dress|evening\s+dress|tailored\s+blazer|tailored\s+suit)\b'
DRESSY_PROXY=r'\b(?:tailored|silk|satin|lace|sequined|sequins|glittery|velour)\b'
CASUAL_PROXY=r'\b(?:denim|jeans|hoodies?|sweatshirts?|joggers?|t[ -]shirts?|casual)\b'
TECH_WEATHER=r'\b(?:windbreaker|water[ -]repellent|waterproof|windproof|rain\s+jacket|raincoat|softshell)\b'
COLD_OUTER=r'\b(?:(?:padded|puffer|quilted|down|insulated)\s+(?:coat|jacket|parka|gilet|vest)|parka\b[^.]{0,70}\b(?:padded|quilted|lined|faux\s+fur)|(?:wool|felted\s+wool)[^.]{0,30}\bcoat|coat\b[^.]{0,75}\b(?:wool|down|padded|faux\s+fur)|faux\s+fur\s+(?:coat|jacket)|(?:coat|jacket)\s+in\s+(?:soft\s+)?faux\s+fur|filling\s+\d+%\s+down)\b'
COLD_SHOE=r'\b(?:pile|fleece|thermal|faux\s+fur|wool)\s*[- ]?\s*(?:lined|lining[s]?)|\b(?:lined|linings?)\s+(?:in|with)\s+(?:soft\s+)?(?:pile|fleece|faux\s+fur|wool)\b'
OPEN_SHOE=r'\b(?:sandals|flip[ -]?flops|slides|espadrilles|open\s+toe(?:s|d)?|open\s+heels?\s+and\s+toes?)\b'
WARM_GARMENT=r'\b(?:short\s+shorts|denim\s+shorts|5[ -]pocket\s+shorts|sleeveless\s+dress|strappy\s+dress|dress\s+in\s+an?\s+airy\s+weave|open[ -]back\s+top|backless\s+top)\b'
INDOOR_SHOE=r'\b(?:slippers|house\s+shoes|bedroom\s+shoes)\b'
SPECIAL_SHOE=r'\b(?:water\s+shoes|pool\s+shoes|dance\s+shoes|ballet\s+shoes\s+for\s+dance|pre[ -]walkers?|soft\s+sole\s+shoes)\b'
RISK_FIT=r'\b(?:maternity|mama|nursing|pregnancy|pregnant|breastfeeding|petite|plus[ -]size(?:d)?|under\s+the\s+tummy|over\s+the\s+tummy)\b|(?<!\w)HM\+(?!\w)|(?<!\w)&denim\+(?!\w)'
RISK_AGE=r'\b(?:for\s+(?:babies|infants|toddlers|children|kids)|baby\s+(?:bodysuit|romper|pyjamas|garment|bib|shoes)|newborn|toddler\s+sizes|infant\s+sizes|children.s\s+size|kids.\s+size)\b'
RISK_CONTEXT=r'\b(?:pyjamas|pajamas|nightdress|nightgown|sleep\s*wear|swimsuit|bikini|swim\s+shorts|nursing\s+bra|underwear|lingerie|dog\s+(?:coat|jacket|top)|(?:coat|jacket|top|jumper|vest|garment)\s+for\s+(?:a\s+)?dogs?|charging\s+cable|smartphone\s+case|headphones|fancy\s+dress\s+costume)\b'
BODY_RISK=r'\b(?:sports?\s+bodysuits?|bodysuits?|body\s+in\s+(?:jersey|lace|mesh|microfibre|stretch)|onesies?|romper\s+suits?)\b'
BELT_ATTACH=r'\b(?:belt\s+loops?|loops?\s+for\s+(?:a\s+)?belt)\b'
# Nominal hues: choices for exploration only. No exact photo/shade claims.
HUE_CONTRAST={frozenset(x) for x in [('Blue','Orange'),('Red','Green'),('Yellow','Purple'),('Pink','Khaki green'),('Pink','Green'),('Turquoise','Orange'),('Lilac Purple','Yellow')]}
def root(x):return v2.root(x)
def child(x):return v2.child(x)
def source_text(x):return x.get('description') or ''
def negative_text(x):return (x.get('name') or '')+' '+source_text(x)
def fact(p,text):
 m=RX(p,text);return m.group() if m else None
def profile(x):
 d=source_text(x);neg=negative_text(x);r=root(x);c=child(x)
 p=dict(id=x['id'],root=r,child=c,colour=x.get('colourFamily'),department=x.get('department'),
    fit_risk=fact(RISK_FIT,neg),age_risk=fact(RISK_AGE,neg),special_use=fact(RISK_CONTEXT,d),
    body_risk=fact(BODY_RISK,d),explicit_sport_garment=fact(SPORT_GARMENT,d) if r!=S else None,
    explicit_athletic_shoe=fact(ATHLETIC_SHOE,d) if r==S else None,
    formal=fact(FORMAL,d),dressy_proxy=fact(DRESSY_PROXY,d),casual_proxy=fact(CASUAL_PROXY,d),
    tech_weather=fact(TECH_WEATHER,d) if r==J else None,
    cold_outer=fact(COLD_OUTER,d) if r==J else None,cold_shoe=fact(COLD_SHOE,d) if r==S else None,
    open_shoe=fact(OPEN_SHOE,d) if r==S else None,warm_garment=fact(WARM_GARMENT,d) if r in {T,B,D} else None,
    explicit_sport_bag=fact(SPORT_BAG,d) if r==G else None,
    bag_purpose_risk=fact(r'\b(?:gym\s*bag|training\s*bag|sports?\s*bag)\b',neg) if r==G else None,
    shoe_special=fact(INDOOR_SHOE+'|'+SPECIAL_SHOE,d) if r==S else None,
    belt_seed=c=='fresh_accessories_belts',belt_attach=fact(BELT_ATTACH,d),
    men_women_child=False)
 if r==S and c in {'fresh_shoes_slippers','fresh_shoes_dance_shoes','fresh_shoes_water_shoes','fresh_shoes_soft_sole_shoes'}:p['shoe_special']=p['shoe_special'] or c
 # Source literal “trainer” is lifestyle category unless explicit sports-use above.
 p['lifestyle_shoe']=r==S and not p['explicit_athletic_shoe'] and not p['shoe_special']
 return p
def seed_guard(x,p):
 if x['department'] not in ADULT or root(x) not in MAP:return 'unsupported_seed_root_or_department'
 if not v2.cat_safe(x):return 'v2_seed_category_unsafe'
 if p['fit_risk'] or p['age_risk']:return 'special_fit_or_age_context_unverified'
 if p['special_use'] or p['body_risk'] or p['shoe_special']:return 'special_use_seed'
 if p['bag_purpose_risk'] and not p['explicit_sport_bag']:return 'bag_special_use_name_only'
 return None
def candidate_guard(y,p):
 if y['department'] not in ADULT or not v2.cat_safe(y):return 'candidate_category_unsafe'
 if p['fit_risk'] or p['age_risk']:return 'special_fit_or_age_context_unverified'
 if p['special_use'] or p['body_risk'] or p['shoe_special']:return 'special_use_candidate'
 if p['bag_purpose_risk'] and not p['explicit_sport_bag']:return 'bag_special_use_name_only'
 return None
def temperature_conflict(a,b):
 cold_a=a['cold_outer'] or a['cold_shoe'];cold_b=b['cold_outer'] or b['cold_shoe']
 warm_a=a['warm_garment'] or a['open_shoe'];warm_b=b['warm_garment'] or b['open_shoe']
 return bool((cold_a and warm_b) or (cold_b and warm_a))
def pair_guard(x,y,a,b):
 # Same-department scope/photo/family verified before calling. These are hard
 # compatibility restrictions; users did not supply size or intended use.
 if a['belt_seed'] and not b['belt_attach']:return 'belt_attachment_unverified'
 if b['belt_seed'] and not a['belt_attach']:return 'belt_attachment_unverified'
 # Explicit athletic garment vs shoes requires explicit source footwear use.
 if a['explicit_sport_garment'] and b['root']==S and not b['explicit_athletic_shoe']:return 'sport_garment_shoe_use_unverified'
 if b['explicit_sport_garment'] and a['root']==S and not a['explicit_athletic_shoe']:return 'shoe_not_explicit_athletic'
 # Technical garments should not be inferred from generic accessories/bags.
 if b['explicit_sport_garment'] and not (a['explicit_sport_garment'] or a['explicit_athletic_shoe'] or a['explicit_sport_bag']):return 'sport_context_unverified'
 if a['explicit_sport_garment'] and b['root'] in {T,B,D,J} and not (b['explicit_sport_garment'] or b['tech_weather']):return 'sport_seed_garment_context_unverified'
 if a['explicit_sport_bag'] and not b['explicit_sport_garment'] and b['root']!=S:return 'sport_bag_garment_context_unverified'
 if a['explicit_athletic_shoe'] and b['formal']:return 'athletic_formal_conflict'
 if b['explicit_athletic_shoe'] and a['formal']:return 'athletic_formal_conflict'
 if (a['formal'] and b['explicit_sport_garment']) or (b['formal'] and a['explicit_sport_garment']):return 'explicit_formal_sport_conflict'
 if (a['formal'] and b['child']=='fresh_shoes_trainers') or (b['formal'] and a['child']=='fresh_shoes_trainers'):return 'formal_trainer_context_uncertain'
 if (a['formal'] and b['casual_proxy'] and not b['formal'] and b['root']==S) or (b['formal'] and a['casual_proxy'] and not a['formal'] and a['root']==S):
    return 'formal_shoe_context_ambiguous'
 # Dressy proxy is not an event claim. Avoid obvious extremes only:
 # e.g. formal tailored seed paired with technical hoodie/jogger or open
 # casual slide. Source name/style alone never asserts occasion.
 if a['formal'] and b['child'] in {'fresh_bottoms_joggers','fresh_tops_sweatshirts_hoodies'}:return 'formal_athleisure_conflict'
 if b['formal'] and a['child'] in {'fresh_bottoms_joggers','fresh_tops_sweatshirts_hoodies'}:return 'formal_athleisure_conflict'
 if temperature_conflict(a,b):return 'explicit_season_extremes'
 # Keep two garment candidates that can be styled together. Do not infer
 # entire outfit sizing/fit, dress codes, or physical attachment.
 return None

def evidence(a,b):
 # Distinguish shared literal use from broad garment cues. Explicit evidence
 # here is a *source cue*, not verified event, size or performance match.
 if (a['explicit_sport_garment'] or a['explicit_athletic_shoe'] or a['explicit_sport_bag']) and (b['explicit_sport_garment'] or b['explicit_athletic_shoe'] or b['explicit_sport_bag']):
  return 3,'explicit_shared_sport_source_cue',f'Source wording: {a["explicit_sport_garment"] or a["explicit_athletic_shoe"] or a["explicit_sport_bag"]} / {b["explicit_sport_garment"] or b["explicit_athletic_shoe"] or b["explicit_sport_bag"]}. No performance or occasion guarantee.'
 if a['formal'] and b['formal']:
  return 3,'explicit_shared_formal_source_cue',f'Source wording: {a["formal"]} / {b["formal"]}. Occasion and dress code unverified.'
 if a['belt_seed'] and b['belt_attach']:
  return 2,'explicit_attachment_feature',f'Garment description: {b["belt_attach"]}. Belt width and fit not verified.'
 for key in ('dressy_proxy','casual_proxy','tech_weather','cold_outer','cold_shoe','warm_garment','open_shoe'):
  if a[key] and b[key]:
   return 1,'shared_literal_style_proxy',f'Shared source style clue: {a[key]} / {b[key]}. Styling interpretation, not verified compatibility.'
 if (a['cold_outer'] or a['cold_shoe']) and (b['cold_outer'] or b['cold_shoe']):return 1,'season_proxy','Both source records describe cold-weather construction; intended conditions unknown.'
 if (a['warm_garment'] or a['open_shoe']) and (b['warm_garment'] or b['open_shoe']):return 1,'season_proxy','Both source records have light/open construction; climate and occasion unknown.'
 return 0,'category_only','Complementary category idea; occasion, fit and physical compatibility not verified.'

def palette(a,b):
 x,y=a['colour'],b['colour']
 if x in UNKNOWN or y in UNKNOWN:return 0,'unknown_colour','Nominal color undefined; no color inference.'
 if x==y:return 1,'same_nominal_once','Same nominal color family (one per slate); exact shades and visual harmony unknown.'
 if y in NEUTRAL:return 4,'different_neutral','Different neutral nominal color; visual match not established.'
 if frozenset((x,y)) in HUE_CONTRAST:return 3,'coarse_hue_alternative','Coarse nominal hue contrast idea only; exact shade/pattern not inspected.'
 if x in NEUTRAL:return 3,'seed_neutral_alternative','Seed neutral; different hue exploration, not verified harmony.'
 return 2,'different_colour_exploration','Different nominal color, style possibility only; visual harmony unknown.'

def slate_guard(seed,selected,nextp):
 # Cap exact seed nominal color at one per slate; cap any repeated known
 # recommendation nominal color at two. Unknown colors not treated as matches.
 y=nextp['colour'];x=seed['colour']
 if y not in UNKNOWN and x==y and any(p['colour']==x for p in selected):return 'same_seed_colour_cap'
 if y not in UNKNOWN and sum(p['colour']==y for p in selected)>=2:return 'recommendation_colour_repetition_cap'
 for p in selected:
  if temperature_conflict(p,nextp):return 'slate_season_extremes'
  # Don't combine explicitly formal vs sport unless treated as alternate
  # one-piece option. Keep all slate members coherent conservatively.
  if (p['formal'] and (nextp['explicit_sport_garment'] or nextp['explicit_athletic_shoe'])) or (nextp['formal'] and (p['explicit_sport_garment'] or p['explicit_athletic_shoe'])):
   return 'slate_formal_sport_conflict'
 return None
