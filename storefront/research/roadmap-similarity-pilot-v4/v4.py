"""V4 restrictive only for explicit specialist function, costume theme and bag capacity/use.
No user data, paid APIs or production changes. Source rules are deliberately incomplete.
"""
import sys,re,time,json,hashlib
from pathlib import Path
from collections import defaultdict,Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'similarity-pilot-v3'))
from v3 import V3,load,source_rows,proxy,fkey,quantile,write
from pilot import normalize
RULES={
 'dance':r'\b(?:dancewear|dance dress|dance leotard|ballet dress|ballet leotard|dance bodysuit|ballet skirt|dance skirt|ballet tutu)\b',
 'costume':r'\b(?:fancy dress|costumes?|santa claus|santa hat|christmas dress|halloween|dress up)\b',
 'christmas':r'\b(?:christmas|santa|father christmas|elf|reindeer)\b',
 'halloween':r'\b(?:halloween|witch|skeleton|vampire|ghost)\b',
 'princess':r'\b(?:princess|fairy|mermaid)\b',
 'pirate':r'\bpirate\b',
 'superhero':r'\b(?:superhero|super hero|spiderman|batman|superman)\b',
 'animal':r'\b(?:animal costume|animal onesie|animal fancy dress)\b',
 'rattle':r'\brattles?\b',
 'teether':r'\b(?:teether|teething ring|teething toy)\b',
 'comfort_blanket':r'\b(?:comfort blanket|security blanket|blanket with a padded head|comforter toy)\b',
 'plush':r'\b(?:soft toy|stuffed toy|plush toy|cuddly toy|teddy bear)\b',
 'mini':r'\b(?:mini|miniature|tiny|micro)\s*(?:hand|shoulder|crossbody|clutch|tote)?\s*(?:bag|handbag|purse)\b|\b(?:small|miniature)\s+(?:handbag|shoulder bag|clutch)\b',
 'travel_sport':r'\b(?:weekend(?:er)? bag|weekend luggage|gym bag|sports bag|sport bag|travel bag|duffel bag|duffle bag|overnight bag|holdall|suitcase)\b',
 'bag_hand':r'\b(?:handbag|shoulder bag|crossbody bag|clutch bag|purse)\b',
 'bag_backpack':r'\b(?:backpack|rucksack)\b'
}
PATTERNS={k:re.compile(v) for k,v in RULES.items()}
THEMES={'christmas','halloween','princess','pirate','superhero','animal'}
INFANT={'rattle','teether','comfort_blanket','plush'}
def traits(p):
    text=normalize(p.get('description','')); title=normalize(p.get('name','')); root=p['path'][0] if p['path'] else ''
    # Strong specialist indicators preferentially in descriptions; product title can clarify if explicit.
    t={k for k,rx in PATTERNS.items() if rx.search(text) or rx.search(title)}
    # Costume descriptors have precedence; theme presence alone not enough to label ordinary Christmas garments.
    costume=bool('costume' in t or (root=='fresh_costumes' and 'dance' not in t) or 'christmas' in t and re.search(r'\b(?:matching santa hat|santa claus costume)\b',text))
    dance=bool('dance' in t and not costume)
    # Rattle descriptions mentioning teddy bear often describe the shape, not plush function.
    infant=t&INFANT
    primary=infant-{'plush'}
    toy=next(iter(primary)) if len(primary)==1 else ('plush' if not primary and 'plush' in infant else 'ambiguous' if primary else None)
    if root not in {'fresh_toys','fresh_accessories','__uncategorized',''} and p['department']!='Baby':toy=None
    bag=root=='fresh_bags_cases' or p['type']=='Bag'
    return {'costume':costume,'dance':dance,'theme':t&THEMES if costume else set(),'toy':toy,'bag':bag,'mini':'mini' in t,'travel_sport':'travel_sport' in t,'bag_hand':'bag_hand' in t,'bag_backpack':'bag_backpack' in t}
def specialist_guard(a,b):
    # Dance function needs explicit dance evidence; generic costume is not a replacement.
    if a['costume'] or b['costume'] or a['dance'] or b['dance']:
        if a['costume']!=b['costume'] or a['dance']!=b['dance']:return 'costume-dance-function'
        if a['costume'] and b['costume']:
            # A known theme requirement cannot be replaced by an unknown or conflicting theme.
            if a['theme'] and not a['theme']<=b['theme']:return 'costume-theme'
            if b['theme'] and not a['theme']:return 'costume-theme-unconfirmed'
    if a['toy'] or b['toy']:
        if a['toy']=='ambiguous' or b['toy']=='ambiguous' or a['toy']!=b['toy']:return 'infant-object-function'
    if a['bag'] or b['bag']:
        if a['bag']!=b['bag']:return 'bag-function'
        if a['mini'] and (not b['mini'] or b['travel_sport']) or b['mini'] and (not a['mini'] or a['travel_sport']):return 'bag-capacity'
        if a['travel_sport']!=b['travel_sport']:return 'bag-special-use'
        if a['bag_hand'] and b['bag_backpack'] or b['bag_hand'] and a['bag_backpack']:return 'bag-carry-function'
    return None
class V4(V3):
    def __init__(self,p):
        super().__init__(p);self.special={i:traits(x) for i,x in p.items()}
    def rank(self,aid,scope,method='v4',k=12):
        choices={}
        for bid in self.candidates(aid,scope):
            b=self.p[bid];score,why=self.score(aid,bid);revised,decision=V3.gate(self,aid,bid,why,score)
            if revised is None:continue
            if method=='v4' and specialist_guard(self.special[aid],self.special[bid]):continue
            rank=(-revised,-int(bool(b.get('image'))),-b.get('recentPurchaseCount',0),bid);fam=fkey(b)
            why['sharedFunction']=self.functional[aid][1] if self.functional[aid][1]==self.functional[bid][1] else None
            if fam not in choices or choices[fam][0]>rank:choices[fam]=(rank,{'articleId':bid,'family':fam,'score':round(revised,5),'reasons':why})
        return [row for _,row in sorted(choices.values(),key=lambda x:x[0])[:k]]
def target_tests(products):
    # Synthetic positive/negative controls independently state expected function based on explicit records.
    def toy(txt):return {'name':'','description':txt,'type':'Other accessories','department':'Baby','path':['fresh_toys']}
    def costume(txt):return {'name':'','description':txt,'type':'Dress','department':'Kids','path':['fresh_costumes']}
    def bag(txt):return {'name':'','description':txt,'type':'Bag','department':'Women','path':['fresh_bags_cases']}
    tests=[
     ('baby rattle vs plush',toy('Rattle in the shape of a teddy bear'),toy('Soft toy teddy bear'),True),
     ('baby rattle vs teether',toy('Linen rattle'),toy('Teething ring'),True),
     ('rattle vs rattle positive',toy('Rattle in a soft knit'),toy('Padded rattle'),False),
     ('generic plush vs generic plush positive',toy('Padded soft toy'),toy('Stuffed toy with cotton filling'),False),
     ('Santa vs dance',costume('Velour dress with a matching Santa hat'),{'name':'Dance dress','description':'Dance dress in glossy jersey','type':'Dress','department':'Kids','path':['fresh_dresses_one_pieces']},True),
     ('Santa vs animal',costume('Santa Claus costume in velour'),costume('Animal onesie fancy dress costume'),True),
     ('Santa vs unknown costume',costume('Santa Claus costume in velour'),costume('Fancy dress costume in velour'),True),
     ('Santa vs Santa positive',costume('Santa Claus costume in velour'),costume('Christmas dress fancy dress costume'),False),
     ('mini handbag vs gym bag',bag('Mini shoulder bag with adjustable straps'),bag('Gym bag with shoulder straps'),True),
     ('mini handbag vs weekend bag',bag('Small handbag with shoulder straps'),bag('Weekend bag in woven fabric'),True),
     ('mini vs mini positive',bag('Mini handbag with chain'),bag('Small handbag in woven fabric'),False),
     ('gym vs gym positive',bag('Sports bag with handles'),bag('Gym bag with handles'),False),
     ('handbag vs backpack',bag('Handbag in woven fabric'),bag('Backpack in woven fabric'),True)
    ]
    report=[]
    for label,a,b,expected in tests:
        why=specialist_guard(traits(a),traits(b)); report.append({'case':label,'expectedBlocked':expected,'actualBlocked':bool(why),'reason':why,'pass':bool(why)==expected})
    # Development-only regression on actual earlier reviewer cases, selected by explicit cues, not product IDs.
    for version in ['v2','v3']:
        packet=json.loads((HERE.parent/f'similarity-pilot-{version}/blind-review-packet.json').read_text())
        for case in packet:
            a=products[case['seed']['id']];ta=traits(a)
            for side in ['A','B']:
                for rec in case[side]:
                    b=products[rec['id']];tb=traits(b)
                    # Explicit known failures, not a claim every prior incompatibility is covered.
                    label=None
                    if ta['costume'] and ta['theme'] and tb['dance']:label='theme costume vs dance'
                    elif ta['toy']=='rattle' and tb['toy']!='rattle':label='rattle vs non-rattle'
                    elif (ta['mini'] and tb['travel_sport']) or (tb['mini'] and ta['travel_sport']):label='mini vs gym/weekend'
                    if label:
                        reason=specialist_guard(ta,tb);report.append({'case':label,'sourceCase':case['case'],'article':a['id'],'candidate':b['id'],'expectedBlocked':True,'actualBlocked':bool(reason),'reason':reason,'pass':bool(reason)})
    return report
def main():
    p=load(Path(sys.argv[1]));src=source_rows(Path(sys.argv[2]));assert len(p)==105542 and set(p)==set(src)
    seeds=json.loads((HERE/'holdout.json').read_text())
    print('holdout',hashlib.sha256((HERE/'holdout.json').read_bytes()).hexdigest(),flush=True)
    target=target_tests(p);write(HERE/'targeted-regression.json',target); assert all(t['pass'] for t in target)
    print('targeted cases passed',len(target),flush=True)
    idx=V4(p);rows=[];faults=[]
    for method in ['v3','v4']:
        for task in seeds:
            a=task['seed'];scope=task['scope'];begin=time.perf_counter();recs=idx.rank(a,scope,method);elapsed=(time.perf_counter()-begin)*1000
            ids=[r['articleId'] for r in recs];families=[r['family'] for r in recs]
            if task['family'] in families or len(families)!=len(set(families)) or any(p[i]['department']!=p[a]['department'] for i in ids) or (scope=='active' and any(p[i].get('recentPurchaseCount',0)<=0 for i in ids)):faults.append({'task':task,'method':method})
            if any(p[i].get('image') and not p[i]['image'].endswith('/'+i+'.webp') for i in ids):faults.append({'task':task,'method':method,'fault':'photo path'})
            guard=[specialist_guard(idx.special[a],idx.special[i]) for i in ids];counts=dict(Counter(g for g in guard if g))
            if method=='v4' and counts:faults.append({'task':task,'method':method,'fault':'specialist guard failed'})
            judged=[proxy(src[a],src[i]) for i in ids];totals={k:sum(x[k] for x in judged) for k in ['type','section','garment','heldoutBoth','heldoutEither','strong']}
            rows.append({**task,'method':method,'returned':len(ids),'elapsedMs':elapsed,'proxyCounts':totals,'specialistFlags':counts,'recommendations':recs})
        print(method,'complete',flush=True)
    def aggregate(rs):
        n=len(rs);returned=sum(r['returned'] for r in rs);viol=Counter()
        for r in rs:viol.update(r['specialistFlags'])
        return {'seeds':n,'returned':returned,'slotFill':returned/(12*n),'seedCoverage':sum(r['returned']>0 for r in rs)/n,'medianReturned':quantile([r['returned'] for r in rs],.5),'specialistFlags':dict(viol),'proxyPrecisionReturned':{k:sum(r['proxyCounts'][k] for r in rs)/max(1,returned) for k in ['type','section','garment','heldoutBoth','heldoutEither','strong']},'proxyPerRequestedSlot':{k:sum(r['proxyCounts'][k] for r in rs)/(12*n) for k in ['type','section','garment','heldoutBoth','heldoutEither','strong']},'msP50':quantile([r['elapsedMs'] for r in rs],.5),'msP95':quantile([r['elapsedMs'] for r in rs],.95)}
    metrics={}
    for method in ['v3','v4']:
        rs=[r for r in rows if r['method']==method]
        metrics[method]={'overall':aggregate(rs),**{s:aggregate([r for r in rs if r['scope']==s]) for s in ['active','archive']},**{s:aggregate([r for r in rs if r['cohort']==s]) for s in ['function-challenge','root-balanced']}}
    write(HERE/'results.json',{'violations':faults,'metrics':metrics});write(HERE/'recommendations.json',rows)
    print(json.dumps(metrics,indent=2))
if __name__=='__main__':main()
