"""V5 research candidate: restricted ordinary-role pairing, not deployed."""
import re,hashlib,importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('style_v4_frozen',Path(__file__).resolve().parent.parent/'v4'/'rules.py')
V4=importlib.util.module_from_spec(spec);spec.loader.exec_module(V4)
V3=V4.V3;v2=V4.v2
T,B,D,J,S,A,G=V4.T,V4.B,V4.D,V4.J,V4.S,V4.A,V4.G
ADULT=V4.ADULT;MAP=V4.MAP
ROLE=dict(V4.ROLE)
ROLE[D]+=r'|\b(?:dungaree\s+shorts|playsuits?)\b'
ROLE[J]+=r'|\b(?:trench(?:\s+coat)?|shackets?|biker\s+jacket|car\s+coat)\b'
ROLE[S]+=r'|\b(?:high[ -]?tops?|hi[ -]?tops?|court\s+shoes|chelsea\s+boots|ballet\s+pumps?|wedges?|derby\s+shoes|slip[ -]?ons?)\b'
ROLE[G]=r'\b(?:handbags?|shoulder\s+bags?|cross[ -]?body\s+bags?|hobo\s+bags?|shopper(?:\s+bags?)?|tote(?:\s+bags?)?|backpacks?|rucksacks?)\b'
BAG_SPECIAL=r'\b(?:laptop|sports?\s+kit|gym|training|hiking|travel\s+gear|school\s+bag|diaper\s+bag|changing\s+bag|camera\s+bag)\b'
HEAVY=r'\b(?:heavy\s+knit|chunky\s+knit|thick\s+knit|thermal|fleece|wool\s+jumper|wool\s+sweater|jumper\s+in\s+(?:a\s+soft\s+)?wool|sweater\s+in\s+wool)\b'
LIGHT=r'\b(?:shorts|sleeveless\s+dress|strappy\s+dress|open[ -]back\s+top|backless\s+top)\b'
CLOSED=r'\b(?:boots?|trainers?|sneakers?|high[ -]?tops?|hi[ -]?tops?|loafers?|moccasins?|derby\s+shoes|court\s+shoes|ballet\s+pumps?|ballet\s+flats?)\b'
def profile(x):
 p=V4.profile(x);d=V3.source_text(x);neg=V3.negative_text(x)
 # Explicit noun in opening product sentence; 180 chars, not any later mention.
 # Protect against material/feature noun references by requiring the same root.
 first=re.split(r'[.!?;\n]',d,maxsplit=1)[0][:180]
 p['role_phrase']=V3.fact(ROLE.get(p['root'],r'(?!)'),first)
 p['ordinary_bag']=V3.fact(ROLE[G],first) if p['root']==G else None
 p['technical_bag']=V3.fact(BAG_SPECIAL,neg) if p['root']==G else None
 p['heavy_knit']=V3.fact(HEAVY,d) if p['root'] in {T,D} else None
 p['light_garment']=V3.fact(LIGHT,first) if p['root'] in {T,B,D} else None
 p['closed_footwear']=V3.fact(CLOSED,first) if p['root']==S else None
 return p
def extra_guard(p):
 if p['event_risk']:return 'specialist_event'
 if p['root'] not in ROLE:return 'unsupported_attachment_or_accessory'
 if not p['role_phrase']:return 'source_role_not_explicit'
 if p['root']==G and (not p['ordinary_bag'] or p['technical_bag'] or p['explicit_sport_bag']):return 'unverified_specialized_bag_context'
def seed_guard(x,p):return V3.seed_guard(x,p) or extra_guard(p)
def candidate_guard(x,p):return V3.candidate_guard(x,p) or extra_guard(p)
def thermal(a,b):
 return bool(((a['heavy_knit'] or a['cold_outer'] or a['cold_shoe']) and (b['light_garment'] or b['open_shoe'])) or ((b['heavy_knit'] or b['cold_outer'] or b['cold_shoe']) and (a['light_garment'] or a['open_shoe'])))
def evidence(a,b):
 ev,k,w=V4.evidence(a,b)
 if ev:return ev,k,w
 if not (a['role_phrase'] and b['role_phrase']):return 0,k,w
 roots=frozenset((a['root'],b['root']))
 contextual=bool(a['formal'] or b['formal'] or a['explicit_sport_garment'] or b['explicit_sport_garment'] or a['explicit_athletic_shoe'] or b['explicit_athletic_shoe'])
 # No new ordinary context pairing of explicit event/formal/technical items.
 if contextual:return 0,k,w
 # A jacket can be an optional second layer over a source garment.
 if J in roots and bool(roots&{T,B,D}):
  return 1,'literal_ordinary_layer_role',f'Source product words: {a["role_phrase"]} / {b["role_phrase"]}. Optional layering idea, no specific weather or physical fit claim.'
 # Closed everyday shoes with a source bottom or one-piece, not arbitrary top.
 if S in roots and bool(roots&{B,D}) and (a['closed_footwear'] or b['closed_footwear']):
  return 1,'literal_closed_footwear_role',f'Source product words: {a["role_phrase"]} / {b["role_phrase"]}. Exploratory styling idea; fit and exact color unverified.'
 # Ordinary source bag and garment, no capacity/occasion guarantee.
 if G in roots and bool(roots&{T,B,D}) and (a['ordinary_bag'] or b['ordinary_bag']):
  return 1,'literal_ordinary_bag_role',f'Source product words: {a["role_phrase"]} / {b["role_phrase"]}. Carry accessory idea; size/use not verified.'
 return 0,k,w
def pair_guard(x,y,a,b):
 return V3.pair_guard(x,y,a,b) or ('thermal_extremes' if thermal(a,b) else None) or ('weak_pair_role_or_context' if evidence(a,b)[0]==0 else None)
def slate_guard(seed,selected,nextp):
 fail=V4.slate_guard(seed,selected,nextp)
 if fail:return fail
 if any(thermal(p,nextp) for p in selected):return 'slate_thermal_extremes'
 return None
def palette(a,b):
 # Equal treatment for non-neutral alternatives and neutrals on a deterministic
 # half of seeds; no color harmony claim. Never optimize on a reviewed SKU.
 p,k,w=V4.palette(a,b)
 if k=='different_colour_exploration' and int(hashlib.sha256(a['id'].encode()).hexdigest()[:2],16)%2==0:return 3,k,w
 return p,k,w
