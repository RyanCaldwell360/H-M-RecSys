"""Research-only revision: conservative display proposal, quantity and
information-loss guardrails. Exact source identities stay separate.
No production changes. All claims carry literal source offsets.
"""
from __future__ import annotations
import re
from dataclasses import asdict
import baseline_rules as base

# New noun patterns are lexical coverage improvements within existing root
# guards. Require an explicit opening source noun, not the internal name.
def prepend(root, entries):
    base._NOUNS[root]=entries+base._NOUNS.get(root,[])
prepend('fresh_accessories', [('tube scarf',r'tube\s+scar(?:f|ves)'),('infinity scarf',r'infinity\s+scar(?:f|ves)'),('fabric patch',r'(?:iron[ -]on\s+)?(?:fabric\s+)?patch(?:es)?')])
prepend('fresh_bags_cases',[('phone case',r'smart\s*phone\s+cases?')])
prepend('fresh_tech_accessories',[('phone case',r'smart\s*phone\s+cases?'),('headphones',r'(?:on[ -]ear\s+|over[ -]ear\s+)?headphones'),('earphones',r'earphones|earbuds')])
prepend('fresh_toys',[('yo-yo',r'yo[ -]?yos?'),('doll',r'dolls?')])
prepend('fresh_personal_care',[('hairbrush',r'hair\s*brush(?:es)?'),('brush',r'brush(?:es)?'),('makeup sponge',r'make[ -]?up\s+sponges?')])
prepend('fresh_clothing_care',[('fabric patch',r'(?:iron[ -]on\s+)?(?:fabric\s+)?patch(?:es)?'),('lint roller',r'lint\s+rollers?')])
prepend('fresh_pet_wear',[('dog rain jacket',r'(?:dog\s+rain\s+jackets?|rain\s+jackets?\s+for\s+dogs?)'),('dog vest',r'(?:dog\s+vests?|vests?\s+for\s+dogs?)')])
prepend('fresh_shoes',[('high-top sneakers',r'hi[ -]?tops|high[ -]top\s+(?:sneakers|trainers)'),('water shoes',r'(?:water|pool)\s+shoes'),('slides',r'slides'),('slip-on sneakers',r'slip[ -]on\s+(?:sneakers|trainers)')])
prepend('fresh_bottoms',[('clamdiggers',r'clamdiggers?'),('capri pants',r'capri\s+(?:pants|trousers)')])
prepend('fresh_sleepwear',[('one-piece pajamas',r'all[ -]in[ -]one\s+(?:pyjamas|pajamas)|one[ -]piece\s+(?:pyjamas|pajamas)'),('pajamas',r'pyjamas|pajamas')])
prepend('fresh_jackets_coats',[('denim shirt jacket',r'denim\s+shirt\s+jackets?'),('vest',r'waistcoats?|gilets?|padded\s+vests?')])
# Prevent the original "gilet" regex mapping waistcoat to an outerwear style.
base._NOUNS['fresh_jackets_coats']=[(noun,pat) for noun,pat in base._NOUNS['fresh_jackets_coats'] if noun!='gilet']
# Natural localized nouns only where source lexical meaning is unambiguous.
_LOCALE={'trainers':'sneakers','pyjamas':'pajamas','pyjama shorts':'pajama shorts',
         'pyjama trousers':'pajama pants','pyjama top':'pajama top','fancy dress costume':'costume'}
# Source plural countable objects should not be silently singularized.
_PLURALS={'necklace':('necklaces',r'necklaces$'),'scarf':('scarves',r'scarves$'),
 'tube scarf':('tube scarves',r'scarves$'),'infinity scarf':('infinity scarves',r'scarves$'),
 'lip balm':('lip balms',r'balms$'),'lipstick':('lipsticks',r'lipsticks$'),
 'ring':('rings',r'rings$'),'bracelet':('bracelets',r'bracelets$'),'anklet':('anklets',r'anklets$'),
 'hair clip':('hair clips',r'(?:clips|grips|slides)$'),'hair tie':('hair ties',r'(?:ties|elastics|holders)$'),
 'scrunchie':('scrunchies',r'scrunchies$'),'hairband':('hairbands',r'bands$'),
 'hat':('hats',r'hats$'),'cap':('caps',r'caps$'),'belt':('belts',r'belts$'),
 'T-shirt':('T-shirts',r'shirts$'),'top':('tops',r'tops$'),'tank top':('tank tops',r'(?:tops|vests)$'),
 'sports tank top':('sports tank tops',r'(?:tops|vests)$'),'sports T-shirt':('sports T-shirts',r'shirts$'),
 'bralette':('bralettes',r'bralettes$'),'bra':('bras',r'bras$'),'sports bra':('sports bras',r'bras$'),
 'briefs':('briefs',r'briefs$'),'fabric patch':('fabric patches',r'patches$'),
 'toy':('toys',r'toys$'),'soft toy':('soft toys',r'(?:toys|animals)$'),'doll':('dolls',r'dolls$'),
 'vest':('vests',r'(?:waistcoats|gilets|vests)$'),'bag':('bags',r'bags$'),
 'phone case':('phone cases',r'cases$'),'blouse':('blouses',r'blouses$'),'shirt':('shirts',r'shirts$'),
 'dress':('dresses',r'dresses$'),'sweater':('sweaters',r'(?:jumpers|pullovers|sweaters)$'),
 'cardigan':('cardigans',r'cardigans$'),'hoodie':('hoodies',r'hoodies$'),
 'sweatshirt':('sweatshirts',r'sweatshirts$'),'earrings':('earrings',r'earrings?$'),
 'bodysuit':('bodysuits',r'(?:suits|bodies)$'),'skirt':('skirts',r'skirts$'),
}
# Do not infer exact quantity from a source code or strip meaningful pack
# counts. Quantity explicit or unresolved -> keep original display title.
_RAW_PACK=re.compile(r'(?<!\w)\d+\s*[- ]?\s*(?:pack(?:s)?|pk|p\b|pce|pcs|piece(?:s)?|pairs?)(?!\w)|\b(?:multipack|multi[ -]pack|pack\s+of|multi[ -]buy)\b|\b(?:two|three|four|five|six|seven|eight|nine|ten)[ -]pack\b',re.I)
_DESC_PACK=re.compile(r'\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s*(?:[- ]\s*)?(?:pack(?:s)?|pieces?|pairs?)\b|\b(?:multipack|multi[ -]pack|pack\s+of)\b|(?:\d+)\s*[x×]\s*\d+(?:\.\d+)?\s*(?:g|ml)\b',re.I)
_PARTIAL=re.compile(r'\b(?:one\s+(?:pair|of\s+the)|other\s+(?:pair|piece|one)|(?:one|two|three|\d+)\s+pairs?\s+with|(?:one|two|three|\d+)\s+printed\s+pairs?|each\s+(?:pair|piece)|different\s+(?:colors|colours|designs))\b',re.I)
# Existing raw titles with potential brand/collaboration/style identity should
# not lose that signal without independent evidence. This guard does not
# assert a license/brand. Preserve markers; source title remains searchable.
_IDENTITY=re.compile(r'[©®™]|\b(?:licensed|collab(?:oration)?|disney|marvel|nasa|star\s+wars|harry\s+potter|minecraft|sonic|pokemon|pokémon|barbie|peanuts|snoopy|looney\s+tunes|mickey|minnie)\b|(?<!\w)[A-Za-z0-9]+\s+[xX]\s+[A-Za-z0-9]+(?!\w)',re.I)
# High precision lexical features. All direct features must be explicitly in
# the source description, typically the initial product clause; no secondary
# part embellishment. Pattern/value related raw-title aliases used only to
# detect prospective information loss, not as evidence for an emitted claim.
# format (feature id, output label, source lexical pattern, raw-title pattern)
_FEATURES=[
 ('tube','tube',r'tube\s+scar(?:f|ves)',r'\btube\b'),
 ('rib-knit','rib-knit',r'(?:rib(?:bed)?[ -]knit(?:ted)?|in\s+(?:a\s+)?(?:soft\s+|fine\s+|stretch\s+)?rib(?:bed)?\s+knit)',r'\brib(?:bed)?\b'),
 ('fine-knit','fine-knit',r'fine[ -]knit(?:ted)?',r'fine[ -]knit'),
 ('cable-knit','cable-knit',r'cable[ -]knit(?:ted)?',r'cable[ -]knit'),
 ('velour','velour',r'\bvelour\b',r'\bvelour\b'),
 ('velvet','velvet',r'\bvelvet\b',r'\bvelvet\b'),
 ('denim','denim',r'\bdenim\b',r'(?<!\w)denim(?!\w)'),
 ('corduroy','corduroy',r'\bcorduroy\b',r'\bcord(?:uroy)?\b'),
 ('chiffon','chiffon',r'\bchiffon\b',r'\bchiffon\b'),
 ('satin','satin',r'\bsatin\b',r'\bsatin\b'),
 ('mesh','mesh',r'\bmesh\b',r'\bmesh\b'),
 ('jersey','jersey',r'\bjersey\b',r'\bjersey\b'),
 ('fleece','fleece',r'\bfleece\b',r'\bfleece\b'),
 ('leather-look','faux-leather',r'imitation\s+leather|faux[ -]leather|leather[ -]look',r'imitation\s+leather|faux[ -]leather|leather[ -]look|\bPU\b'),
 ('pleated','pleated',r'\bpleated\b|\bpleated\s+all\s+round\b|\bplissé\b',r'pleat(?:ed)?|pliss[eé]'),
 ('quilted','quilted',r'\bquilted\b',r'quilt(?:ed)?'),
 ('padded','padded',r'\bpadded\b',r'\bpadded\b'),
 ('puff-sleeve','puff-sleeve',r'puff\s+sleeves?',r'puff[ -]sleeve|\bpuff\b'),
 ('balloon-sleeve','balloon-sleeve',r'balloon\s+sleeves?',r'balloon[ -]sleeve'),
 ('cold-shoulder','cold-shoulder',r'cold[ -]shoulder(?:s)?|cut[ -]out(?:s)?\s+at\s+the\s+shoulders?',r'cold[ -]shoulder'),
 ('double-breasted','double-breasted',r'double[ -]breasted',r'double[ -]breasted'),
 ('single-breasted','single-breasted',r'single[ -]breasted',r'single[ -]breasted'),
 ('button-front','button-front',r'buttons?\s+down\s+the\s+front|button[ -]front',r'button[ -]front|button[ -]through'),
 ('zip-front','zip-front',r'zip\s+down\s+the\s+front|zip[ -]front',r'zip[ -]front|zip[ -]up'),
 ('hooded','hooded',r'hooded|(?:drawstring|double[ -]layered)\s+(?:drawstring\s+)?hood',r'hooded|\bhood\b'),
 ('lace-up','lace-up',r'lac(?:e[ -]up|ing)\s+(?:at\s+the\s+)?front',r'lace[ -]up'),
 ('wrap','wrap',r'wrapover\s+front|wrap[ -]over\s+front|wrap[ -]front',r'wrap(?:over)?'),
 ('tiered','tiered',r'\btiered\b',r'\btiered\b'),
 ('sequin','sequin',r'sequin[ -]embroidered|embroidered\s+with\s+sequins|covered\s+in\s+sequins',r'\bsequins?\b'),
 ('embroidery','embroidered',r'\bembroidered\b',r'embroider(?:ed|y)'),
 ('striped','striped',r'\bstriped\b',r'\bstripe(?:d|s)?\b'),
 ('printed','printed',r'\bprinted\b',r'\bprint(?:ed)?\b'),
 ('checked','checked',r'\bchecked\b',r'\bcheck(?:ed|s)?\b'),
 ('balconette','balconette',r'\bbalconette\b',r'\bbalconette\b'),
 ('push-up','push-up',r'push[ -]up',r'push[ -]up'),
 ('underwired','underwired',r'\bunderwired\b',r'\bunderwired?\b'),
 ('seamless','seamless',r'\bseamless\b',r'\bseamless\b'),
 ('lace','lace',r'\blace\b',r'\blace\b'),
 ('cropped','cropped',r'\bcropped\b',r'\bcrop(?:ped)?\b'),
 ('short-length','short',r'\bshort\s+(?:dress(?:es)?|skirts?|jackets?|cardigans?|tops?)\b',r'\bmini\b|short[ -]length'),
]
# Features that can characterize main garment if explicitly in source. Some
# meaningful style terms are too risky to generate but still preservation cues.
_DIRECT_GARMENTS={'fresh_tops','fresh_bottoms','fresh_dresses_one_pieces','fresh_jackets_coats','fresh_underwear_socks','fresh_swimwear','fresh_sleepwear','fresh_accessories'}
_BODY_FEATURES={'rib-knit','fine-knit','cable-knit','velour','velvet','denim','corduroy','chiffon','satin','mesh','jersey','fleece','leather-look','pleated','quilted','padded','tiered','sequin','embroidery','striped','printed','checked','lace','cropped','short-length'}
_CONSTRUCTION={'puff-sleeve','balloon-sleeve','cold-shoulder','double-breasted','single-breasted','button-front','zip-front','hooded','lace-up','wrap','balconette','push-up','underwired','seamless'}
_BRA_FEATURES={'balconette','push-up','underwired'}
_NOUN_CONCEPTS=[
 ('jeans',r'\bjeans\b'),('pants',r'\b(?:trousers|pants|chinos|clamdiggers|capri)\b'),
 ('joggers',r'\b(?:joggers?|sweatpants)\b'),('leggings',r'\b(?:leggings|jeggings|treggings)\b'),
 ('shorts',r'\bshorts\b'),('skirt',r'\bskirts?\b'),('dress',r'\bdress(?:es)?\b'),
 ('shirt',r'\bshirts?\b'),('t-shirt',r'\bt[ -]?shirts?\b|\btees?\b'),('tank',r'\b(?:tank\s*tops?|vest\s+tops?|camisoles?)\b'),
 ('top',r'\btops?\b'),('blouse',r'\bblouses?\b'),('hoodie',r'\bhoodies?\b'),('sweatshirt',r'\bsweatshirts?\b'),
 ('sweater',r'\b(?:sweaters?|jumpers?|pullovers?)\b'),('cardigan',r'\bcardigans?\b'),
 ('jacket',r'\bjackets?\b|\bjkt\b'),('blazer',r'\bblazers?\b'),('coat',r'\bcoats?\b'),
 ('bra',r'\bbras?\b|\bbralettes?\b'),('socks',r'\bsocks\b'),('briefs',r'\bbriefs\b'),
 ('swimwear',r'\bswimsuits?\b'),('bikini',r'\bbikinis?\b'),('pajamas',r'\b(?:pyjamas|pajamas|pjs?)\b'),
 ('robe',r'\brobes?\b'),('jumpsuit',r'\bjumpsuits?\b'),('playsuit',r'\bplaysuits?\b'),
 ('set',r'\bsets?\b'),('scarf',r'\bscar(?:f|ves)\b'),('beanie',r'\bbeanies?\b'),
 ('hat',r'\bhats?\b'),('cap',r'\bcaps?\b'),('gloves',r'\bgloves\b'),('hairband',r'\bhair[ -]?bands?\b'),('belt',r'\bbelts?\b'),
 ('bag',r'\bbags?\b'),('wallet',r'\bwallets?\b'),('necklace',r'\bnecklaces?\b'),
 ('earrings',r'\bearrings?\b'),('ring',r'\brings?\b'),('bracelet',r'\bbracelets?\b'),
 ('sunglasses',r'\bsunglasses\b'),('boots',r'\bboots?\b'),('sandals',r'\bsandals?\b'),
 ('sneakers',r'\b(?:trainers?|sneakers?)\b'),('shoes',r'\bshoes?\b'),('slippers',r'\bslippers?\b'),
 ('loafers',r'\bloafers?\b'),('phone-case',r'\b(?:phone|smartphone|mobile)\s+cases?\b'),('toy',r'\btoys?\b'),
]
# A narrower new noun preserves the broad old concept. Keep these bounded:
# category words alone must not erase an important more specific old noun.
_BROADER={'t-shirt':{'shirt','top'},'tank':{'top'},'blouse':{'top'},'hoodie':{'top'},'sweatshirt':{'top'},'sweater':{'top'},'cardigan':{'top'},'blazer':{'jacket'},'sneakers':{'shoes'},'boots':{'shoes'},'sandals':{'shoes'},'slippers':{'shoes'},'loafers':{'shoes'},'jeans':{'pants'},'joggers':{'pants'},'leggings':{'pants'},'beanie':{'hat'},'cap':{'hat'}}
# Distinctive raw descriptors whose presence should not silently disappear.
# This is a degradation guard, not a title evidence rule.
_RAW_MORE=[('high-waist',r'high[ -](?:waist(?:ed)?|rise)|\bHW\b'),('low-waist',r'low[ -](?:waist(?:ed)?|rise)|\bLW\b'),
 ('skinny',r'\bskinny\b'),('bootcut',r'\bbootcut\b|kick[ -]?flare'),('wide-leg',r'wide[ -]leg'),
 ('straight-leg',r'straight[ -]leg'),('slim-fit',r'\bslim\b'),('boyfriend',r'\bboyfriend\b'),
 ('paperbag',r'paper[ -]?bag'),('off-shoulder',r'off[ -]the[ -]shoulder'),('V-neck',r'v[ -]neck'),
 ('crew-neck',r'crew[ -]neck'),('roll-neck',r'roll[ -]neck|turtleneck'),
 ('long-sleeve',r'long[ -]sleeve(?:d|s)?|\bl/s\b'),('short-sleeve',r'short[ -]sleeve(?:d|s)?|\bs/s\b'),
 ('mermaid',r'\bmermaid\b'),('selvedge',r'selvedge|selvage'),('bow',r'\bbow\b'),('cutout',r'cut[ -]out'),
 ('maternity',r'\bmaternity\b|\bmama\b'),('petite',r'\bpetite\b'),('plus-range',r'\bdenim\+|\bplus[ -]size\b')]
_MATCH_MORE={'high-waist':r'high[ -](?:waist(?:ed)?|rise)','low-waist':r'low[ -](?:waist(?:ed)?|rise)',
 'skinny':r'\bskinny\b','bootcut':r'bootcut|flare[ d-]','wide-leg':r'wide[ -]leg','straight-leg':r'straight[ -]leg',
 'slim-fit':r'\bslim\b','off-shoulder':r'off[ -]the[ -]shoulder','roll-neck':r'roll[ -]neck|turtleneck',
 'long-sleeve':r'long[ -]sleeve(?:d|s)?','short-sleeve':r'short[ -]sleeve(?:d|s)?'}
_RX=lambda p,s:bool(re.search(p,s,re.I))
def _feature_labels(text):
    """Conservative raw-name information markers only."""
    return {fid for fid,_,_,raw in _FEATURES if _RX(raw,text)}|{fid for fid,pat in _RAW_MORE if _RX(pat,text)}
def _title_labels(text):
    labels={fid for fid,label,_,raw in _FEATURES if _RX(re.escape(label),text) or _RX(raw,text)}
    labels|={fid for fid,pat in _RAW_MORE if _RX(_MATCH_MORE.get(fid,pat),text)}
    return labels

def _noun_labels(text):
    found={k for k,pat in _NOUN_CONCEPTS if _RX(pat,text)}
    # A phrase like T-shirt also hits shirt, but is more specific; make
    # concept set comparable without deleting a genuinely distinct raw noun.
    return found
def _expanded_noun_labels(text):
    labels=_noun_labels(text)
    for x in list(labels):labels.update(_BROADER.get(x,set()))
    return labels

def pack_guard(raw_name,desc):
    if _RAW_PACK.search(raw_name):return 'source_name_pack_marker_preserved'
    if _DESC_PACK.search(desc):return 'description_piece_or_pack_quantity_preserved'
    if _PARTIAL.search(desc):return 'description_component_specific_quantity_ambiguous'
    return None

def _locale_plural(noun):
    value=_LOCALE.get(noun.value,noun.value)
    if noun.value in _PLURALS:
        plural,pat=_PLURALS[noun.value]
        if _RX(pat,noun.text):value=plural
    return base.Evidence('noun',value,noun.text,noun.start,noun.end)

def _direct_features(article,noun):
    desc=article.get('description') or ''
    root=(article.get('path') or [''])[0]
    if root not in _DIRECT_GARMENTS:return []
    # Use opening first sentence up to 180 chars for main-body features.
    head=re.split(r'[.;\n]',desc,maxsplit=1)[0][:180]
    if root=='fresh_sleepwear' and ('pajamas' in noun.value) and re.search(r'\b(?:top|bottoms|trousers|shorts)\b',head,re.I):return []
    found=[]
    for fid,label,pat,_ in _FEATURES:
        if fid=='tube' or (fid in _BRA_FEATURES and root not in {'fresh_underwear_socks','fresh_swimwear'}):continue
        if fid in _CONSTRUCTION and root=='fresh_accessories':continue
        if fid=='hooded' and root not in {'fresh_tops','fresh_jackets_coats'}:continue
        # Do not couple raw sleeve terms to accessories or other irrelevant nouns.
        if fid in {'puff-sleeve','balloon-sleeve','cold-shoulder'} and root not in {'fresh_tops','fresh_dresses_one_pieces','fresh_jackets_coats'}:continue
        source=head
        # Strong construction evidence may be in later explicit description
        # sentences; require exact specific phrase and ensure no negation/part cue.
        if fid in _CONSTRUCTION:source=desc[:320]
        for m in base._whole_pattern(pat).finditer(source):
            local=desc[max(0,m.start()-22):min(len(desc),m.end()+18)]
            if base._NEG.search(local) and fid!='leather-look':continue
            # Body descriptor must modify main object/fabric. Do not label
            # lining, edge, panels, decorative trim or component-only fabric.
            if fid in _BODY_FEATURES:
                before=head[:m.start()]
                if re.search(r'\b(?:with|featuring|decorated\s+with|including)\b',before,re.I):continue
                if base._LOCAL_TRIMS.search(local):continue
                if _RX(r'\b(?:contrast|contrasting|side\s+panel|on\s+the\s+front)\b',local):continue
            if _RX(re.escape(label),noun.value):continue
            found.append(base.Evidence('direct:'+fid,label,m.group(),m.start(),m.end()))
            break
    return found

# Exact two-piece set noun composition. Don't assume quantities, don't label a
# set of multiple components as one garment. Restrict to known opening clauses.
_SET_COMPONENTS=[
 ('T-shirt',r't[ -]?shirts?'),('top',r'tops?'),('shirt',r'shirts?'),('blouse',r'blouses?'),('sweater',r'jumpers?|sweaters?'),
 ('trousers',r'trousers|pants'),('leggings',r'leggings'),('shorts',r'shorts'),('skirt',r'skirts?'),
 ('dress',r'dress(?:es)?'),('bodysuit',r'body\s*suits?|bodies'),('bralette',r'bralettes?'),('jacket',r'jackets?')]
def _set_noun(desc):
    head=re.split(r'[.;\n]',desc,maxsplit=1)[0][:180]
    if not _RX(r'^\s*set\s+(?:with|of|consisting\s+of)\b',head):return None
    # Exactly one coordinating "and", no comma-list or extra accessories.
    if len(re.findall(r'\band\b',head,re.I))!=1 or ',' in head:return None
    if _RX(r'\b(?:accessories|hairbands?|hats?|socks|belt|bag|vests?|wings|shoes)\b',head):return None
    left,right=re.split(r'\band\b',head,maxsplit=1,flags=re.I)
    def side(text):
        hits=[]
        for order,(noun,pat) in enumerate(_SET_COMPONENTS):
            m=base._whole_pattern(pat).search(text)
            if m:hits.append((m.start(),order,noun))
        if not hits:return None
        return min(hits)[2]
    a,b=side(left),side(right)
    if not a or not b or a==b:return None
    return base.Evidence('noun',f'{a} & {b} set',head,0,len(head))

# Stronger distinctive construction/shape before generic sleeve length. If a
# raw meaningful feature is supported, prefer retaining it.
_PRIORITY={'rise':0,'leg_shape':1,'direct:balconette':0,'direct:push-up':1,'direct:puff-sleeve':0,'direct:balloon-sleeve':0,
 'direct:cold-shoulder':0,'direct:double-breasted':0,'direct:single-breasted':0,'direct:lace-up':0,
 'direct:sequin':0,'direct:pleated':0,'direct:rib-knit':1,'direct:fine-knit':2,'direct:hooded':1,
 'direct:cable-knit':1,'direct:velour':1,'direct:leather-look':1,'performance':0,'neckline':2,
 'hem_length':2,'fit':3,'pattern_detail':4,'fabric':4,'sleeve_length':6}
def _rank(mods,raw):
    rawlabels=_feature_labels(raw)
    def key(e):
        concept=_title_labels(e.value)
        return (not bool(rawlabels&concept),_PRIORITY.get(e.dimension,3),e.dimension,e.value)
    ordered=sorted(mods,key=key)
    result=[];seen_values=set();seen_dims=set()
    for e in ordered:
        if e.value in seen_values:continue
        fid=e.dimension.removeprefix('direct:')
        # Map related direct and facet features to coarse exclusion groups.
        group='texture' if fid in {'rib-knit','fine-knit','cable-knit','velour','velvet','denim','corduroy','chiffon','satin','mesh','jersey','fleece','leather-look','lace','fabric'} else 'sleeve' if fid in {'puff-sleeve','balloon-sleeve','sleeve_length'} else fid
        if group in seen_dims:continue
        if fid=='sleeve_length' and any(x.dimension in {'direct:puff-sleeve','direct:balloon-sleeve'} for x in result):continue
        seen_dims.add(group);seen_values.add(e.value);result.append(e)
    return result

def analyze(article):
    """Traceable claims regardless of utility; used for family intersection."""
    desc=article.get('description') or '';raw=article.get('original_name',article.get('name',''))
    root=(article.get('path') or [''])[0]
    guard=pack_guard(raw,desc)
    if guard:return {'status':'abstain','reason':guard,'article_id':article['id'],'components':[],'noun':None}
    noun=_set_noun(desc) if root=='fresh_outfit_sets' else base.noun_match(desc,root,article.get('type') or '')
    if not noun:return {'status':'abstain','reason':'no_explicit_compatible_primary_noun','article_id':article['id'],'components':[],'noun':None}
    noun=_locale_plural(noun)
    # Mixed-component set title itself only; modifiers could apply to one piece.
    mods=[] if root=='fresh_outfit_sets' else base._facet_modifier(article,root,noun)+_direct_features(article,noun)
    # For plural countable primary nouns, avoid any component-only modifier
    # unless description begins with the explicit qualifying words. Source
    # plural merely means multiple named objects, not a specific pack count.
    if noun.value in {x[0] for x in _PLURALS.values()} and noun.value not in {'earrings','briefs'}:
        mods=[e for e in mods if e.end<=noun.start]
    # Consolidate duplicates of direct and facet evidence while preserving all
    # otherwise competing potential claims; family intersection compares values.
    by={}
    for e in mods:by.setdefault((e.dimension,e.value),e)
    return {'status':'supported','reason':None,'article_id':article['id'],'components':[noun]+list(by.values()),'noun':noun.value}

def _make_title(noun,mods):
    title=' '.join([e.value for e in mods]+[noun])
    return title[:1].upper()+title[1:]

def utility_guard(raw,candidate,source,mods):
    """High precision conservative proxy; NOT independently rated improvement."""
    if _IDENTITY.search(raw):return 'potential_identity_marker_preserved'
    old_features=_feature_labels(raw);new_features=_title_labels(candidate)
    # Never suppress an explicit meaningful old descriptor unnaturally, even
    # if its support is unclear; retain the original as fallback, not invent it.
    if old_features-new_features:return 'raw_specificity_loss:'+','.join(sorted(old_features-new_features))
    old_nouns=_noun_labels(raw);new_nouns=_expanded_noun_labels(candidate)
    if old_nouns-new_nouns:return 'raw_product_identity_loss:'+','.join(sorted(old_nouns-new_nouns))
    # Noun-only downgrade guard; opaque source code may improve from noun if
    # no existing recognizable category or feature was lost, but classifier
    # does not label this as actual improvement.
    new_noun_meaning=bool(_noun_labels(candidate)-_expanded_noun_labels(raw))
    lexical_addition=bool(new_features-old_features)
    if not mods and old_nouns and not new_noun_meaning:return 'noun_only_existing_informative_title'
    if candidate.casefold().strip()==raw.casefold().strip():return 'already_adequate_title'
    if not new_noun_meaning and not lexical_addition and not mods:
        return 'no_demonstrable_specificity_gain'
    if not new_noun_meaning and not lexical_addition and old_nouns:
        # Existing meaningful title with same evidence concepts -> no forced change.
        return 'no_demonstrable_specificity_gain'
    return None

def candidate_article(article):
    a=analyze(article);raw=article.get('original_name',article.get('name',''));fallback=article.get('name') or raw
    if a['status']=='abstain':return {**a,'title':None,'proposed_title':None,'display_fallback':fallback,'selected_components':[],'utility_proxy':None}
    noun=a['components'][0];mods=_rank(a['components'][1:],raw)[:2]
    title=_make_title(a['noun'],mods);guard=utility_guard(raw,title,article.get('description',''),mods)
    return {**a,'status':'abstain' if guard else 'proposed','reason':guard,'title':None if guard else title,'proposed_title':title,
            'display_fallback':fallback,'selected_components':[noun]+mods,'utility_proxy':None if guard else ('explicit_modifier_or_more_specific_noun' if mods or _noun_labels(raw) else 'opaque_name_to_explicit_noun')}

def candidate_family(articles,representative):
    # Re-run source analysis independent of individual utility gate. Family
    # consistency requires exact noun and intersected attributes across all
    # articles. Candidate never takes union of one color's attributes.
    variant=[candidate_article(a) for a in articles]
    allv=[analyze(a) for a in articles]
    raw_byid={a['id']:a.get('original_name',a.get('name','')) for a in articles}
    rep=next(x for x in allv if x['article_id']==representative)
    fallback=next(a.get('name') or raw_byid[a['id']] for a in articles if a['id']==representative)
    def abstain(reason,proposal=None,shared=None):
        return {'status':'abstain','reason':reason,'title':None,'proposed_title':proposal,'display_fallback':fallback,'shared_components':shared or [],'utility_proxy':None,'variants':variant}
    if any(x['status']!='supported' for x in allv):
        reasons=sorted({x['reason'] for x in allv if x['status']!='supported'})
        return abstain('variant_source_guard:'+','.join(reasons))
    if len({x['noun'] for x in allv})!=1:return abstain('variant_primary_noun_disagreement')
    # Exact semantic label must exist on each variant; allow direct/facet
    # aliases for same rendered value only when each has literal evidence.
    common=set.intersection(*({e.value for e in x['components'][1:]} for x in allv))
    rep_raw=raw_byid[representative];mods=_rank([e for e in rep['components'][1:] if e.value in common],rep_raw)[:2]
    title=_make_title(rep['noun'],mods);shared=[{'dimension':'noun','value':rep['noun']}]+[{'dimension':e.dimension,'value':e.value} for e in mods]
    # Decline family replacement if any raw variant would lose meaningful
    # information, even if selected representative improves. Some variants
    # may already be adequate without being degraded; permit that only when
    # at least one gains and no explicit information loss/identity guard.
    guards=[utility_guard(raw_byid[a['id']],title,a.get('description',''),mods) for a in articles]
    unsafe=[g for g in guards if g and ('loss:' in g or 'identity_marker' in g)]
    if unsafe:return abstain('variant_information_loss:'+','.join(sorted(set(unsafe))),title,shared)
    if all(g is not None for g in guards):return abstain('family_no_demonstrable_gain:'+','.join(sorted(set(guards))),title,shared)
    return {'status':'proposed','reason':None,'title':title,'proposed_title':title,'display_fallback':fallback,'shared_components':shared,
            'utility_proxy':'explicit_modifier_or_more_specific_noun' if mods else 'opaque_name_to_explicit_noun','variants':variant}

def json_family(f):
    """Convert trace dataclasses; preserve literal-span offsets."""
    out=dict(f)
    out['variants']=[{**x,'components':[asdict(e) for e in x['components']],'selected_components':[asdict(e) for e in x['selected_components']]} for x in f['variants']]
    return out
