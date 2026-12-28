import json,gzip,re,random,hashlib,collections,math
from pathlib import Path
BASE=Path(__file__).resolve().parent
SRC=BASE.parent.parent/'v12-baseline/public/data/shop-bits'
def load():
 rows=[]
 for f in sorted(SRC.glob('products-*.json.gz')): rows.extend(json.load(gzip.open(f)))
 for r in rows:
  r.setdefault('recentPurchaseCount',0); r.setdefault('image',None); r['description']=r.get('description') or ''; r['name']=r.get('name') or ''
 assert len(rows)==105542 and len({r['id'] for r in rows})==len(rows)
 return rows
T,B,D,J,S,A,G=['fresh_'+x for x in ['tops','bottoms','dresses_one_pieces','jackets_coats','shoes','accessories','bags_cases']]
MAP={T:[B,S,J],B:[T,S,J],D:[S,J,G],J:[T,B,S],S:[B,T,D],A:[T,B,D],G:[T,B,D]}
ADULT={'Women','Men','Divided'}
# Explicit terms only, taken from title/description. Not learned tags or proof of compatibility.
RULES={'sport':r'\b(?:sports?|training|running|workout|gym|yoga|cycling|athletic|fast-drying|quick-drying)\b',
'formal':r'\b(?:tailored|tuxedo|tux|suit(?:ing)?|formal|dress shoes|evening dress|cocktail dress)\b',
'casual':r'\b(?:casual|denim|jeans|sweatshirt|hoodie|joggers|t-shirt)\b'}
def context(x):
 txt=x['name']+' '+x['description']
 return {k:m.group() for k,p in RULES.items() if (m:=re.search(p,txt,re.I))}
def root(x): return x['path'][0] if x['path'] else ''
def child(x): return x['path'][1] if len(x['path'])>1 else ''
def photo(x): return bool(x['image'] and x['image'].endswith('/'+x['id']+'.webp'))
def active(x): return x['recentPurchaseCount']>0
def family(x): return x['productCode']
def cat_safe(x):
 if root(x)==G:return child(x) in {'fresh_bags_cases_handbags','fresh_bags_cases_backpacks'}
 if root(x)==S:return child(x) not in {'','fresh_shoes_slippers','fresh_shoes_dance_shoes','fresh_shoes_water_shoes'}
 if root(x)==A:return child(x) in {'fresh_accessories_jewellery','fresh_accessories_belts','fresh_accessories_scarves_wraps','fresh_accessories_headwear','fresh_accessories_ties'}
 if root(x)==D:return child(x)!='' and not re.search(r'\b(?:bodysuit|playsuit|romper|onesie)\b',x['name'],re.I)
 if root(x) in {T,B,J}:return child(x)!=''
 return False
def conflict(x,y):
 c,d=context(x),context(y)
 # only flag when terms clearly diverge; mixed context is uncertain.
 if 'sport' in c and 'formal' in d and 'sport' not in d:return True
 if 'formal' in c and 'sport' in d and 'formal' not in d:return True
 if 'formal' in c and 'casual' in d and 'formal' not in d:return True
 if 'formal' in d and 'casual' in c and 'formal' not in c:return True
 return False
def compatibility(x,y):
 c,d=context(x),context(y)
 shared=set(c)&set(d)
 # explicit occasion/garment cues, not subjective fashion judgment.
 if shared:return 3, 'Shared wording: '+', '.join(f'{c[k]} / {d[k]}' for k in sorted(shared))
 if 'sport' in c and child(y)=='fresh_shoes_trainers':return 2,'Sport wording / Trainers category'
 if child(x)=='fresh_shoes_trainers' and 'sport' in d:return 2,'Trainers category / '+d['sport']
 if 'formal' in c and child(y) in {'fresh_shoes_pumps','fresh_shoes_loafers_moccasins','fresh_jackets_coats_blazers'}:return 2,'Formal wording / '+child(y)
 if 'formal' in d and child(x) in {'fresh_shoes_pumps','fresh_shoes_loafers_moccasins','fresh_jackets_coats_blazers'}:return 2,'Formal wording / '+child(x)
 return 0,''
NEUTRAL={'Black','White','Grey','Beige','Brown','Mole'}
def palette(x,y):
 a,b=x['colourFamily'],y['colourFamily']
 if a in ('Unknown','undefined',None,'') or b in ('Unknown','undefined',None,''):return 0
 if a==b:return 2
 if a in NEUTRAL or b in NEUTRAL:return 1
 return 0
def specialty(x):
 txt=x['name']+' '+x['description']
 return bool(re.search(r'\b(?:mama|maternity|nursing|pregnancy|pregnant|breastfeeding)\b',txt,re.I))
def pair_safe(x,y):
 # Protect consumers from specialist garment suggestions without affirmative seed context.
 if specialty(y) and not specialty(x):return False
 if conflict(x,y):return False
 a,b=child(x),child(y); c,d=context(x),context(y)
 if 'sport' in d and not ('sport' in c or a=='fresh_shoes_trainers'):return False
 if 'sport' in c and not ('sport' in d or b=='fresh_shoes_trainers'):return False
 if 'formal' in c and b in {'fresh_bottoms_joggers','fresh_tops_sweatshirts_hoodies','fresh_shoes_trainers','fresh_shoes_sandals'}:return False
 if 'formal' in d and a in {'fresh_bottoms_joggers','fresh_tops_sweatshirts_hoodies','fresh_shoes_trainers','fresh_shoes_sandals'}:return False
 # A bag/ accessory should serve as a complementary accessory, not a fashion garment substitute.
 if root(x)==D and root(y)==J and b=='fresh_jackets_coats_gilets':return False
 if a=='fresh_shoes_trainers' and root(y)==D and 'sport' not in d:return False
 return True
def eligible(x,y,scope):return x['department']==y['department'] and family(x)!=family(y) and photo(y) and (scope=='archive' or active(y)) and root(y) in MAP.get(root(x),[])
def seed(rows):
 r=random.Random(20261229); result=[]
 old_ids={t['id'] for t in json.load(open(BASE.parent/'seed-tasks.json'))}; old_families={family(a) for a in rows if a['id'] in old_ids}; rows=[a for a in rows if family(a) not in old_families]
 # 70 expected adult tasks across 7 roots + 10 deliberately unsupported tasks.
 for cat in MAP:
  for scope in ('historical','archive'):
   pool=sorted((a for a in rows if root(a)==cat and a['department'] in ADULT and photo(a) and cat_safe(a) and (active(a) if scope=='historical' else not active(a))),key=lambda a:a['id'])
   fam=set()
   for a in r.sample(pool,min(len(pool),len(pool))):
    if family(a) not in fam:
     result.append({'id':a['id'],'scope':scope,'stratum':cat}); fam.add(family(a))
    if len(fam)==5:break
 for cat in ['fresh_sleepwear','fresh_swimwear','fresh_underwear_socks','fresh_tech_accessories','fresh_pet_wear']:
  for scope in ('historical','archive'):
   pool=sorted((a for a in rows if root(a)==cat and photo(a) and (active(a) if scope=='historical' else not active(a))),key=lambda a:a['id'])
   if pool:result.append({'id':r.choice(pool)['id'],'scope':scope,'stratum':'unsupported:'+cat})
 return result
def compact(a):
 return {k:a[k] for k in ('id','productCode','name','description','department','colourFamily','type','path','image','recentPurchaseCount')}
def evaluate():
 rows=load(); byid={r['id']:r for r in rows}
 seedfile=BASE/'seed-tasks.json'
 tasks=json.load(open(seedfile))
 # Group by root + dept; cache ranking. Candidate chooses one article per complementary category.
 groups=collections.defaultdict(list)
 for r in rows: groups[(root(r),r['department'])].append(r)
 result=[]; blind=[]; key=[]; rng=random.Random(72691)
 for task in tasks:
  x=byid[task['id']]; scope=task['scope']; base=[]; cand=[]
  for cat in MAP.get(root(x),[]):
   pool=[y for y in groups[cat,x['department']] if eligible(x,y,scope)]
   if pool:
    b=max(pool,key=lambda y:(y['recentPurchaseCount'],y['id'])); base.append((b,'Complementary root only'))
   if not cat_safe(x) or x['department'] not in ADULT:continue
   options=[]
   for y in pool:
    if not cat_safe(y) or not pair_safe(x,y):continue
    ev,why=compatibility(x,y)
    if ev==0:why='Complementary category pairing; occasion unknown'
    # Evidence dominates; palette is a secondary heuristic. Deterministic seed-specific tie-break avoids overexposure.
    tie=int(hashlib.sha256((x['id']+y['id']).encode()).hexdigest()[:8],16)
    options.append((ev,palette(x,y),tie,y['id'],y,why))
   if options:
    z=max(options,key=lambda a:a[:4]);cand.append((z[4],z[5]))
  def recs(lst):return [{**compact(y),'reason':why,'sharedExplicit':compatibility(x,y)[0]>0,'conflictingWords':conflict(x,y),'unsafeCategory':not cat_safe(y),'pairConstraintViolation':not pair_safe(x,y),'paletteHeuristic':palette(x,y)} for y,why in lst]
  out={'seed':compact(x),'scope':scope,'stratum':task['stratum'],'baseline':recs(base),'candidate':recs(cand)}
  result.append(out)
  l=[('baseline',base),('candidate',cand)];rng.shuffle(l)
  taskno=len(result)
  key.append({'task':taskno,'A':l[0][0],'B':l[1][0]})
  # no rationale/heuristic, reviewer sees exact source cues plus corresponding photo paths
  blind.append({'task':taskno,'scope':scope,'seed':compact(x),'A':[compact(y) for y,_ in l[0][1]],'B':[compact(y) for y,_ in l[1][1]]})
 json.dump(result,open(BASE/'results.json','w'),indent=2)
 json.dump(blind,open(BASE/'blind-packet.json','w'),indent=2)
 json.dump(key,open(BASE/'blind-key.json','w'),indent=2)
 stats={}
 for mode in ['baseline','candidate']:
  n=sum(len(a[mode]) for a in result)
  rec=[r for a in result for r in a[mode]]
  stats[mode]={'tasks':len(result),'nonempty':sum(bool(a[mode]) for a in result),'recommendations':n,'mean_categories_per_task':n/len(result),'mean_categories_when_nonempty':n/max(1,sum(bool(a[mode]) for a in result)),'word_conflicts':sum(a['conflictingWords'] for a in rec),'unsafe_categories':sum(a['unsafeCategory'] for a in rec),'pair_constraint_violations':sum(a['pairConstraintViolation'] for a in rec),'explicit_context_support':sum(a['sharedExplicit'] for a in rec),'neutral_or_same_color_heuristic':sum(a['paletteHeuristic']>0 for a in rec),'same_family':sum(y['productCode']==a['seed']['productCode'] for a in result for y in a[mode]),'wrong_department':sum(y['department']!=a['seed']['department'] for a in result for y in a[mode]),'no_exact_image':sum(not y['image'].endswith('/'+y['id']+'.webp') for y in rec),'not_recent_in_historical':sum(y['recentPurchaseCount']<=0 for a in result if a['scope']=='historical' for y in a[mode]),'distinct_recommended_families':len(set(y['productCode'] for y in rec))}
 json.dump(stats,open(BASE/'metrics.json','w'),indent=2);print(json.dumps(stats,indent=2))
if __name__=='__main__':
 import sys
 if sys.argv[1]=='freeze':
  p=BASE/'seed-tasks.json';assert not p.exists();p.write_text(json.dumps(seed(load()),indent=2));print('Frozen',len(json.loads(p.read_text())),hashlib.sha256(p.read_bytes()).hexdigest())
 else:evaluate()
