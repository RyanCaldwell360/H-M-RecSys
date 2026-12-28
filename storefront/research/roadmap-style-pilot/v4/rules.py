"""V4 restricted complementary garment suggestions. Research, not deployment."""
from pathlib import Path
import sys,re
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'v3'))
# Same basename; load independent frozen V3 module under explicit alias.
import importlib.util
spec=importlib.util.spec_from_file_location('style_v3_frozen',Path(__file__).resolve().parent.parent/'v3'/'rules.py')
V3=importlib.util.module_from_spec(spec);spec.loader.exec_module(V3)
v2=V3.v2
T,B,D,J,S,A,G=V3.T,V3.B,V3.D,V3.J,V3.S,V3.A,V3.G
MAP=v2.MAP;ADULT=v2.ADULT
# No attachments or jewelry, no event-specific or occupational gear; negative
# blockers may be found anywhere in raw name/source description.
EVENT=r'\b(?:wedding|bridal|bridesmaid|bride|prom\s+dress|christening|communion|costume|uniform|workwear\s+uniform|safety\s+(?:wear|boots|shoes)|protective\s+(?:clothing|equipment)|motorcycle\s+gear)\b'
# Explicit initial noun phrase with a role. Avoid mention of included accessories,
# washing instructions and secondary noun mentions in later sentences.
ROLE={T:r'\b(?:tops?|shirts?|blouses?|t[ -]shirts?|polos?|jumpers?|sweaters?|pullovers?|cardigans?|hoodies?|sweatshirts?|vests?)\b',
 B:r'\b(?:trousers|pants|jeans|jeggings|leggings|tights|joggers|shorts|skirts?|chinos|culottes)\b',
 D:r'\b(?:dress(?:es)?|jumpsuits?|dungarees|boiler\s+suits?)\b',
 J:r'\b(?:jackets?|coats?|parkas?|blazers?|anoraks?|gilets?|windbreakers?|raincoats?)\b',
 S:r'\b(?:boots?|shoes?|trainers?|sneakers?|sandals?|loafers?|moccasins?|pumps?|espadrilles?|ballet\s+flats?|slip[ -]ons?)\b'}
# Broad selectivity: source style cue same class, or an unambiguous basic
# garment pair. Generic category is insufficient; shoes and layerings need
# shared source cues. No claims of complete outfits or physical fit.
def profile(x):
 p=V3.profile(x);d=V3.source_text(x);neg=V3.negative_text(x)
 first=re.split(r'[.!?;\n]',d,maxsplit=1)[0][:110]
 p['role_phrase']=V3.fact(ROLE.get(p['root'],r'(?!)'),first)
 p['event_risk']=V3.fact(EVENT,neg)
 return p
def seed_guard(x,p):return V3.seed_guard(x,p) or ('specialist_event' if p['event_risk'] else None) or ('unsupported_attachment_or_accessory' if p['root'] not in ROLE else None) or ('source_role_not_explicit' if not p['role_phrase'] else None)
def candidate_guard(x,p):return V3.candidate_guard(x,p) or ('specialist_event' if p['event_risk'] else None) or ('unsupported_attachment_or_accessory' if p['root'] not in ROLE else None) or ('source_role_not_explicit' if not p['role_phrase'] else None)
def evidence(a,b):
 ev,kind,why=V3.evidence(a,b)
 if ev>=3:return ev,kind,why
 if ev==1:return 2,kind,why
 if frozenset((a['root'],b['root']))==frozenset((T,B)) and a['role_phrase'] and b['role_phrase']:
  return 1,'literal_complementary_garment_roles',f'Source garment words: {a["role_phrase"]} / {b["role_phrase"]}. Pairing idea only, not verified style or size compatibility.'
 return 0,'insufficient_source_role_context','No strong source cue for this complementary pairing.'
def pair_guard(x,y,a,b):
 return V3.pair_guard(x,y,a,b) or ('weak_pair_role_or_context' if evidence(a,b)[0]==0 else None)
def palette(a,b):
 x,y=a['colour'],b['colour'];_,k,why=V3.palette(a,b)
 # Rank neutrals, seed-neutral alternatives, and coarse contrast equally;
 # stable seed-specific tie rather than a deterministic neutral priority.
 # Distinct colors from other classes remain alternatives, not harmony claims.
 if k in {'different_neutral','coarse_hue_alternative','seed_neutral_alternative'}:return 3,k,why
 if k in {'different_colour_exploration','same_nominal_once'}:return 2,k,why
 return 0,k,why
def slate_guard(seed,selected,nextp):
 # Two independently suggested complements; not an automatically complete outfit.
 if len(selected)>=2:return 'max_two_independent_pairings'
 fail=V3.slate_guard(seed,selected,nextp)
 if fail:return fail
 # Exclude two identical recommendation hue values; known nominal colors only.
 if nextp['colour'] not in V3.UNKNOWN and any(p['colour']==nextp['colour'] for p in selected):return 'distinct_nominal_recommendation_hues'
 return None
