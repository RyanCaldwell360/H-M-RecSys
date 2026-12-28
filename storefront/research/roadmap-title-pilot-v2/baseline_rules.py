"""Research-only v12 shopper title candidate.

Evidence-first deterministic rules. No model/API calls, no deployment. Category
and facet labels are only routing/allow-list signals; all emitted claims are
supported by literal source description snippets for the exact article.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import re
from collections import Counter
from typing import Iterable

# Noun candidates are ordered specific->general; root guards prevent choosing a
# secondary object mentioned in the opening sentence (mostly product types).
# Pattern priority is used only among candidates with equal match start.
_NOUNS = {
    'fresh_tops': [
        ('sports tank top',r'sports\s+(?:vest\s+tops?|tank\s+tops?|vests?)'),
        ('sports T-shirt',r'sports\s+t[ -]?shirts?'),('sports top',r'sports\s+tops?'),
        ('polo shirt',r'polo\s+shirts?'),('Henley shirt',r'henley\s+(?:shirts?|tops?)'),
        ('T-shirt',r't[ -]?shirts?|tee\s+shirts?'),('tank top',r'tank\s+tops?|vest\s+tops?|strap\s+tops?'),
        ('camisole',r'camisoles?'),('halter top',r'halter(?:neck|[ -]neck)?\s+tops?'),
        ('blouse',r'blouses?'),('cardigan',r'cardigans?'),
        ('hoodie',r'hoodies?|hooded\s+sweatshirts?'),('sweatshirt',r'sweatshirts?'),
        ('sweater',r'jumpers?|pullovers?|sweaters?'),('tunic',r'tunics?'),('kimono',r'kimonos?'),
        ('bolero',r'boleros?|shrugs?'),('shirt',r'shirts?'),('top',r'tops?'),
    ],
    'fresh_bottoms': [
        ('denim shorts',r'denim\s+shorts'),('sports shorts',r'sports\s+shorts'),
        ('cycling shorts',r'cycling\s+shorts'),('cargo shorts',r'cargo\s+shorts'),
        ('chino shorts',r'chino\s+shorts'),('shorts',r'shorts'),
        ('jeggings',r'jeggings'),('treggings',r'treggings'),
        ('jeans',r'jeans'),('joggers',r'joggers?|sweatpants'),('leggings',r'leggings'),
        ('sports tights',r'sports\s+tights'),('tights',r'tights'),
        ('chinos',r'chinos'),('cargo trousers',r'cargo\s+(?:trousers|pants)'),
        ('trousers',r'trousers|pants'),('skirt',r'skirts?'),
    ],
    'fresh_dresses_one_pieces': [
        ('shirt dress',r'shirt[ -]?dress(?:es)?'),('sweater dress',r'(?:knitted|sweater)\s+dress(?:es)?'),
        ('T-shirt dress',r't[ -]?shirt\s+dress(?:es)?'),('pinafore dress',r'pinafore\s+dress(?:es)?'),
        ('dungaree dress',r'dungaree\s+dress(?:es)?'),('kaftan',r'kaftans?|caftans?'),
        ('dress',r'dress(?:es)?'),('dungarees',r'dungarees'),
        ('jumpsuit',r'jumpsuits?'),('playsuit',r'playsuits?'),('babygrow',r'romper\s+suits?|rompers?'),
        ('onesie',r'onesies?'),('bodysuit',r'body\s*suits?|bodies'),('leotard',r'leotards?'),
    ],
    'fresh_jackets_coats': [
        ('denim jacket',r'denim\s+jackets?'),('bomber jacket',r'bomber\s+jackets?'),
        ('biker jacket',r'biker\s+jackets?'),('shirt jacket',r'shirt\s+jackets?'),
        ('rain jacket',r'rain\s+jackets?'),('raincoat',r'raincoats?'),
        ('padded jacket',r'padded\s+jackets?'),('puffer jacket',r'puffer\s+jackets?'),
        ('fleece jacket',r'fleece\s+jackets?'),('sports jacket',r'(?:sports|running|track)\s+jackets?'),
        ('windbreaker',r'windbreakers?|windcheaters?'),('blazer',r'blazers?'),
        ('parka',r'parkas?'),('trench coat',r'trench\s+coats?'),
        ('pea coat',r'pea\s+coats?'),('coat',r'coats?'),
        ('gilet',r'gilets?|padded\s+vests?|waistcoats?'),('jacket',r'jackets?'),
    ],
    'fresh_shoes': [
        ('Chelsea boots',r'chelsea\s+boots'),('ankle boots',r'ankle\s+boots'),('rain boots',r'rain\s*boots|wellies'),
        ('boots',r'boots'),('booties',r'booties'),('heeled sandals',r'heeled\s+sandals'),
        ('flip-flops',r'flip[ -]?flops'),('sandals',r'sandals'),('slippers',r'slippers'),
        ('loafers',r'loafers'),('moccasins',r'moccasins'),('ballet flats',r'ballet\s+flats|ballet\s+pumps|ballerinas?'),
        ('pumps',r'pumps|court\s+shoes'),('espadrilles',r'espadrilles'),('mules',r'mules'),
        ('trainers',r'trainers|sneakers'),('shoes',r'shoes'),
    ],
    'fresh_accessories': [
        ('sunglasses',r'sunglasses'),('glasses',r'glasses|spectacles'),('hair clip',r'hair\s+clips?|hairslides?|hair\s+grips?'),
        ('hair tie',r'hair\s+ties?|hair\s+elastics?|ponytail\s+holders?'),('scrunchie',r'scrunchies?'),
        ('hairband',r'hair\s*bands?|alice\s+bands?|head\s*bands?'),
        ('hoop earrings',r'hoop\s+earrings'),('stud earrings',r'stud\s+earrings'),
        ('earrings',r'earrings?'),('necklace',r'necklaces?'),('bracelet',r'bracelets?'),
        ('anklet',r'anklets?'),('ring',r'rings?'),('watch',r'watches|watch'),
        ('scarf',r'scarves|scarf'),('bandana',r'bandanas?'),('snood',r'snoods?'),
        ('beanie',r'beanies?'),('bucket hat',r'bucket\s+hats?'),('straw hat',r'straw\s+hats?'),
        ('sun hat',r'sun\s+hats?'),('hat',r'hats?'),('cap',r'caps?'),('beret',r'berets?'),
        ('belt',r'belts?'),('bow tie',r'bow\s+ties?'),('tie',r'ties?'),('gloves',r'gloves'),
        ('mittens',r'mittens'),('keyring',r'key\s*rings?|key\s*chains?'),('umbrella',r'umbrellas?'),
    ],
    'fresh_underwear_socks': [
        ('sports bra',r'sports\s+bras?'),('nursing bra',r'nursing\s+bras?'),
        ('bralette',r'bralettes?'),('bra',r'bras?'),('boxer shorts',r'boxer\s+shorts'),
        ('boxer briefs',r'boxer\s+briefs'),('trunks',r'trunks'),('briefs',r'(?:briefs|knickers|panties)'),('thong',r'thongs?'),
        ('socks',r'socks'),('stockings',r'stockings'),('tights',r'tights'),('bodysuit',r'body\s*suits?|bodies'),
        ('slip',r'slips?'),('undershirt',r'undershirts?|vest\s+tops?'),('corset',r'corsets?'),
        ('underwear set',r'underwear\s+sets?'),('underwear',r'underwear'),
    ],
    'fresh_sleepwear': [
        ('pyjama shorts',r'pyjama\s+shorts|pajama\s+shorts'),('pyjama trousers',r'pyjama\s+(?:trousers|bottoms)|pajama\s+(?:pants|bottoms)'),
        ('pyjama top',r'pyjama\s+tops?|pajama\s+tops?'),('pyjamas',r'pyjamas|pajamas'),
        ('nightdress',r'nightdress(?:es)?|nightgowns?|night\s+dress(?:es)?'),('nightshirt',r'nightshirts?'),
        ('robe',r'robes?|dressing\s+gowns?|bathrobes?'),('sleeping bag',r'sleep\s*bags?|sleeping\s+bags?'),
    ],
    'fresh_swimwear': [
        ('bikini top',r'bikini\s+tops?'),('bikini bottom',r'bikini\s+(?:bottoms|briefs)'),
        ('bikini set',r'bikini\s+set'),('bikini',r'bikinis?'),
        ('swim shorts',r'swim\s+shorts|swimming\s+shorts'),('swim trunks',r'swim\s+trunks|swimming\s+trunks'),
        ('swimsuit',r'swim\s*suits?|swimming\s+costumes?'),('swim top',r'swim\s+tops?'),('swimwear',r'swimwear'),
    ],
    'fresh_bags_cases': [
        ('backpack',r'backpacks?|rucksacks?'),('crossbody bag',r'cross[ -]?body\s+bags?'),
        ('shoulder bag',r'shoulder\s+bags?'),('tote bag',r'tote\s+bags?'),('shopper bag',r'shoppers?|shopping\s+bags?'),
        ('waist bag',r'waist\s+bags?|bum\s*bags?'),('weekend bag',r'weekend\s+bags?'),('gym bag',r'gym\s+bags?'),
        ('phone case',r'mobile\s+(?:phone\s+)?cases?|phone\s+cases?'),('wallet',r'wallets?'),('pouch',r'pouches?'),('bag',r'bags?'),
    ],
    'fresh_outfit_sets': [('clothing set',r'(?:\d+[ -]piece\s+)?sets?\s+(?:with|of|consisting\s+of|in)')],
    'fresh_costumes': [('fancy dress costume',r'fancy\s+dress\s+costumes?'),('costume',r'costumes?'),('dress-up outfit',r'dress[ -]up\s+outfits?')],
    'fresh_pet_wear': [('dog coat',r'dog\s+coats?|coats?\s+for\s+dogs?'),('dog jacket',r'dog\s+jackets?|jackets?\s+for\s+dogs?'),
                      ('dog jumper',r'dog\s+jumpers?|jumpers?\s+for\s+dogs?|sweaters?\s+for\s+dogs?'),('dog harness',r'harnesses?\s+for\s+dogs?|dog\s+harness')],
    'fresh_clothing_care': [('washing bag',r'washing\s+bags?'),('sewing kit',r'sewing\s+kits?'),('stain remover',r'stain\s+removers?'),('clothing mist',r'clothing\s+mists?')],
    'fresh_toys': [('soft toy',r'soft\s+toys?|stuffed\s+(?:toys?|animals?)'),('toy',r'toys?'),('marker pen',r'marker\s+pens?')],
    'fresh_personal_care': [('lipstick',r'lipsticks?'),('lip balm',r'lip\s+balms?'),('nail polish',r'nail\s+(?:polish|varnish)'),('face mask',r'face\s+masks?')],
    'fresh_tech_accessories': [('earphone case',r'(?:wireless\s+)?earphone\s+cases?|earbud\s+cases?'),('phone case',r'phone\s+cases?|mobile\s+(?:phone\s+)?cases?')],
}
# Ambiguous type/path disagreements are handled conservatively: a plausible noun
# must be explicitly in the opening description, and it should agree with the
# catalog's broad product type except in known noisy families. We do not infer
# garments from their source title.
_TYPE_CLASS = {
    'Trousers':{'jeans','joggers','jeggings','treggings','leggings','chinos','cargo trousers','trousers','sports tights','tights'},
    'Leggings/Tights':{'leggings','tights','sports tights','trousers','jeggings','treggings'},
    'T-shirt':{'T-shirt','sports T-shirt','top','polo shirt','Henley shirt'},
    'Vest top':{'tank top','sports tank top','top','camisole','halter top','sports top'},
    'Sweater':{'sweater','top','sweatshirt','hoodie'},'Top':{'top','sweater','sports top','sports tank top','T-shirt','tank top','sports T-shirt','blouse','sweatshirt','halter top','camisole'},
    'Shorts':{'shorts','denim shorts','sports shorts','cycling shorts','cargo shorts','chino shorts','jeans'},
    'Shirt':{'shirt','polo shirt','Henley shirt','blouse','top','T-shirt'},
    'Dress':{'dress','shirt dress','sweater dress','T-shirt dress','pinafore dress','dungaree dress','kaftan','jumpsuit'},
    'Blouse':{'blouse','shirt','top','tunic','dress','shirt dress','halter top'},
    'Jacket':{'jacket','denim jacket','bomber jacket','biker jacket','shirt jacket','rain jacket','padded jacket','puffer jacket','fleece jacket','sports jacket','windbreaker','blazer','coat','parka','hoodie'},
    'Hoodie':{'hoodie','sweatshirt','fleece jacket','jacket','sports jacket','padded jacket'},
    'Bra':{'bra','bralette','sports bra','nursing bra'},
    'Underwear bottom':{'briefs','thong','boxer shorts','boxer briefs','trunks','underwear'},
    'Skirt':{'skirt','shorts'},'Socks':{'socks','stockings','tights'},
    'Sneakers':{'trainers','shoes'},'Garment Set':{'clothing set','pyjamas','underwear set','swimwear','bikini set'},
}
@dataclass(frozen=True)
class Evidence:
    dimension:str
    value:str
    text:str
    start:int
    end:int

@dataclass
class Candidate:
    article_id:str
    status:str
    noun:str|None
    components:list[Evidence]
    title:str|None
    reason:str|None=None

# Ordered modifiers grouped to select <=2. These values are selected only if
# learned facets exist AND literal evidence independently matches allowlisted
# lexical patterns (no free-form generated words).
# Values avoid unsupported pure material, named brand, fit from name or generic
# category. A coarse material or fit from a noisy tag alone is insufficient.
_MODS={
    'rise':{
        'high':('high-waisted',r'high[ -](?:waist(?:ed)?|rise)|extra[ -]high\s+waist'),
        'low':('low-rise',r'low[ -](?:waist(?:ed)?|rise)'),
        'regular':('regular-rise',r'(?:mid|regular)[ -](?:waist(?:ed)?|rise)')},
    'leg_shape':{
        'skinny':('skinny-leg',r'skinny\s+legs?|skinny[ -]leg'),
        'straight':('straight-leg',r'straight\s+legs?|straight[ -]leg'),
        'wide':('wide-leg',r'wide\s+legs?|wide[ -]leg'),
        'slim':('slim-leg',r'slim\s+legs?|slim[ -]leg'),
        'flared':('flared-leg',r'flared\s+legs?|flared[ -]leg|legs\s+that\s+flare'),
        'tapered':('tapered-leg',r'tapered\s+legs?|tapered[ -]leg')},
    'fit':{
        'fitted':('fitted',r'\bfitted\b|close[ -]fitting'),
        'relaxed':('relaxed-fit',r'relaxed\s+fit|relaxed[ -]fit'),
        'slim':('slim-fit',r'slim\s+fit|slim[ -]fit'),
        'skinny':('skinny-fit',r'skinny\s+fit|skinny[ -]fit'),
        'muscle':('muscle-fit',r'muscle\s+fit|muscle[ -]fit'),
        'boxy':('boxy',r'boxy\s+(?:fit|cut|style|top|shirt)'),
        'a_line':('A-line',r'a[ -]line'),
    },
    'neckline':{
        'v_neck':('V-neck',r'v[ -]neck'),
        'round':('crew-neck',r'crew[ -]neck'),
        'boat':('boat-neck',r'boat[ -]neck'),
        'turtleneck':('turtleneck',r'turtleneck|roll[ -]neck'),
        'off_shoulder':('off-the-shoulder',r'off[ -]the[ -]shoulder'),
        'one_shoulder':('one-shoulder',r'one[ -]shoulder'),
    },
    'sleeve_length':{
        'sleeveless':('sleeveless',r'\bsleeveless\b'),
        'short':('short-sleeve',r'short[ -]sleeve(?:d|s)?'),
        'long':('long-sleeve',r'long[ -]sleeve(?:d|s)?'),
        'three_quarter':('3/4-sleeve',r'(?:3/4|three[ -]quarter)[ -]sleeve(?:d|s)?'),
    },
    'hem_length':{
        'cropped':('cropped',r'\bcropped\b'),
        'knee':('knee-length',r'knee[ -]length'),
        'calf':('calf-length',r'calf[ -]length'),
        'ankle':('ankle-length',r'ankle[ -]length'),
    },
    'performance':{
        'quick_dry':('quick-drying',r'(?:quick|fast)[ -]dry(?:ing)?'),
        'water_repellent':('water-repellent',r'water[ -]repellent'),
        'windproof':('windproof',r'wind[ -]?proof'),
        'seamless':('seamless',r'\bseamless\b'),
        'waterproof':('waterproof',r'water[ -]?proof'),
    },
    'pattern_detail':{
        'stripe':('striped',r'\bstriped\b|\bstripes\b'),
        'check':('checked',r'\bchecked\b|\bchecks\b'),
        'quilted':('quilted',r'\bquilted\b'),
        'print':('printed',r'\bprinted\b|\bprint\b'),
        'embroidery':('embroidered',r'\bembroidered\b|\bembroidery\b'),
        'distressed':('distressed',r'\bdistressed\b|hard[ -]worn'),
    },
    'fabric':{
        'denim':('denim',r'\bdenim\b'), 'jersey':('jersey',r'\bjersey\b'),
        'corduroy':('corduroy',r'\bcorduroy\b'), 'satin':('satin',r'\bsatin\b'),
        'chiffon':('chiffon',r'\bchiffon\b'), 'lace':('lace',r'\blace\b'),
        'fleece':('fleece',r'\bfleece\b'),'velvet_velour':('velvet',r'\bvelvet\b'),
        'cable_knit':('cable-knit',r'cable[ -]knit(?:ted)?'),
        'knit':('knitted',r'\bknitted\b'), 'mesh':('mesh',r'\bmesh\b'),
    }
}
# Only use modifiers likely to describe the whole garment. Excluding
# attachments/sections and negative evidence conservatively sacrifices recall.
_LOCAL_TRIMS=re.compile(r'\b(?:linings?|lined|trim|trims|details?|panel|panels|edge|edges|insert|inserts|at\s+the|gusset|sole|soles|strap|straps)\b',re.I)
_NEG=re.compile(r'\b(?:not|without|non|imitation|faux|look|like)\b',re.I)
_ALLOWED_MODS={
 'fresh_tops':('fit','performance','neckline','sleeve_length','hem_length','pattern_detail','fabric'),
 'fresh_bottoms':('rise','leg_shape','fit','hem_length','performance','pattern_detail','fabric'),
 'fresh_dresses_one_pieces':('fit','hem_length','neckline','sleeve_length','pattern_detail','fabric'),
 'fresh_jackets_coats':('performance','pattern_detail','fabric','fit','hem_length'),
 'fresh_underwear_socks':('performance','fabric','pattern_detail'),
 'fresh_swimwear':('rise','performance','pattern_detail'),
 'fresh_sleepwear':('pattern_detail','fabric','sleeve_length'),
 'fresh_accessories':('fabric','pattern_detail'),
}
def _whole_pattern(pattern:str)->re.Pattern:
    return re.compile(r'(?<![\w])(?:'+pattern+r')(?![\w])',re.I)

def noun_match(description:str, root:str, product_type:str) -> Evidence|None:
    """Find first supported noun in opening clause. Description noun evidence is
    required; source type is not accepted as standalone textual proof."""
    desc=description or ''
    # A title should describe the primary object, not a pocket, print, lining,
    # or an unrelated object mentioned later in a detail. Description prefix
    # is at most 145 chars and not after the first sentence/list separator.
    head=re.split(r'[.;\n]',desc,maxsplit=1)[0][:145]
    choices=_NOUNS.get(root,[])
    allowed=_TYPE_CLASS.get(product_type)
    hits=[]
    for order,(noun,pattern) in enumerate(choices):
        if allowed and noun not in allowed:continue
        for m in _whole_pattern(pattern).finditer(head):
            # Generic primary noun may occur after descriptors; reject a noun
            # after an attachment or secondary-component cue.
            before=head[:m.start()]
            if re.match(r'\s+(?:fabric|material|print|pattern)\b',head[m.end():],re.I):continue
            if re.search(r'\b(?:with|decorated\s+with|featuring|including|such\s+as|print\s+of)\b',before,re.I) and root!='fresh_outfit_sets':continue
            hits.append((m.start(),order,-len(m.group()),noun,m))
    if not hits:return None
    _,_,_,noun,m=min(hits)
    return Evidence('noun',noun,m.group(),m.start(),m.end())

def _facet_modifier(article:dict,root:str,noun:Evidence) -> list[Evidence]:
    desc=article.get('description') or ''
    by_dim={}
    for f in article.get('facets',[]):
        d=f.get('dimension');v=f.get('value')
        if d not in _ALLOWED_MODS.get(root,()) or v not in _MODS.get(d,{}):continue
        label,pat=_MODS[d][v]
        raw=f.get('evidence','')
        if not raw:continue
        # Require source-verbatim learned evidence and exact independent lexical
        # pattern within that same excerpt (not a separate matching word).
        for source in re.finditer(re.escape(raw),desc,re.I):
            local=desc[max(0,source.start()-25):min(len(desc),source.end()+20)]
            match=_whole_pattern(pat).search(source.group())
            if not match:continue
            start=source.start()+match.start();end=source.start()+match.end()
            # Some descriptors can be independent sentences (e.g. "High waist").
            if _NEG.search(desc[max(0,start-12):min(len(desc),end+10)]):continue
            if d in {'fabric','pattern_detail'} and _LOCAL_TRIMS.search(local):continue
            if d == 'pattern_detail' and re.search(r'\b(?:contrast|contrasting|down\s+the\s+sides?|across\s+the|on\s+the\s+front)\b',local,re.I):continue
            # A set's component-specific fabric should not characterize all pieces.
            if root=='fresh_sleepwear' and noun.value=='pyjamas' and re.search(r'\b(?:top|bottoms|trousers|shorts)\b',desc[:145],re.I) and d in {'fabric','pattern_detail','sleeve_length'}:continue
            # Exclude a modifier duplicating noun words (e.g. denim denim jacket).
            if label.lower().split('-')[0] in noun.value.lower().split():continue
            ev=Evidence(d,label,desc[start:end],start,end)
            by_dim.setdefault(d,[]).append(ev)
            break
    # Conflicting values in a dimension: stop on dimension rather than choose.
    out=[]
    for d in _ALLOWED_MODS.get(root,()):
        vals=by_dim.get(d,[])
        if len({e.value for e in vals})==1:out.append(vals[0])
    # Avoid overlapping fit/leg-shape descriptors and contradictory redundancies.
    if any(e.dimension=='leg_shape' for e in out):out=[e for e in out if e.dimension!='fit']
    if noun.value in {'shorts','denim shorts','sports shorts','cycling shorts','chino shorts','cargo shorts'}:out=[e for e in out if e.dimension not in {'leg_shape','hem_length'}]
    if noun.value in {'tank top','sports tank top','halter top','camisole'}:out=[e for e in out if e.dimension not in {'sleeve_length'}]
    if noun.value in {'bra','sports bra','nursing bra','bralette'}:out=[e for e in out if e.dimension not in {'sleeve_length','hem_length'}]
    return out

def _format(noun:str, modifiers:Iterable[Evidence])->str:
    text=' '.join([e.value for e in modifiers]+[noun])
    return text[:1].upper()+text[1:]

def candidate_article(article:dict) -> Candidate:
    root=(article.get('path') or [''])[0]
    noun=noun_match(article.get('description') or '',root,article.get('type') or '')
    if not noun:
        return Candidate(article['id'],'abstain',None,[],None,'no explicit compatible primary noun in opening description')
    mods=_facet_modifier(article,root,noun)
    components=[noun]+mods
    return Candidate(article['id'],'proposed',noun.value,components,_format(noun.value,mods[:2]))

def candidate_family(articles:list[dict], representative:str) -> dict:
    """Propose shared base only if every variant independently supports noun and
    modifiers. Every variant retains its own evidence and proposed title.
    Catalog filters/group identity continue to be article ID/productCode.
    """
    cs=[candidate_article(a) for a in articles]
    rep=next(c for c in cs if c.article_id==representative)
    if any(c.status!='proposed' for c in cs):
        return {'status':'abstain','reason':'at least one variant lacks an explicit compatible noun','title':None,'shared_components':[],'variants':[asdict(c) for c in cs]}
    nouns={c.noun for c in cs}
    if len(nouns)!=1:
        return {'status':'abstain','reason':'variants have different explicit primary nouns','title':None,'shared_components':[],'variants':[asdict(c) for c in cs]}
    common=set.intersection(*({(e.dimension,e.value) for e in c.components[1:]} for c in cs))
    selected=[e for e in rep.components[1:] if (e.dimension,e.value) in common][:2]
    return {'status':'proposed','reason':None,'title':_format(rep.noun,selected),
            'shared_components':[{'dimension':'noun','value':rep.noun}]+[{'dimension':e.dimension,'value':e.value} for e in selected],
            'variants':[asdict(c) for c in cs]}
