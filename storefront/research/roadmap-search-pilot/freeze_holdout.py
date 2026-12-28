# Before candidate design/run: independent manually specified article-level support.
import pathlib,json,hashlib
p=pathlib.Path(__file__).parent
rows=[
("men's black blazer","Blazer","Black","Menswear",""),
("mens blue cardigan","Cardigan","Blue","Menswear",""),
("women's grey jeans","Trousers","Grey","Ladieswear",r"\b(?:jeans|denim)\b"),
("women's white blouse","Blouse","White","Ladieswear",""),
("children's red boots","Boots","Red","Baby/Children",""),
("kids yellow raincoat","Jacket|Coat","Yellow","Baby/Children",r"\b(?:raincoat|rain[- ]?jacket|waterproof)\b"),
("navy men's chinos","Trousers","Blue","Menswear",r"\bchinos?\b"),
("ladies black cardigan","Cardigan","Black","Ladieswear",""),
("black running tights","Leggings/Tights","Black","Sport",""),
("sports white bra","Bra","White","Sport",""),
("striped long sleeve blouse","Blouse","","",r"(?=.*\bstrip(?:e[ds]?|y)\b)(?=.*\blong sleeves?\b)"),
("red v-neck dress","Dress","Red","",r"\bv[- ]neck(?:ed)?\b"),
("green high rise jeans","Trousers","Green","",r"(?=.*\b(?:jeans|denim)\b)(?=.*\bhigh[- ](?:rise|waist(?:ed)?)\b)"),
("straight leg black jeans","Trousers","Black","",r"(?=.*\b(?:jeans|denim)\b)(?=.*\bstraight (?:legs?|cut)\b)"),
("blue wide-leg trousers","Trousers","Blue","",r"\bwide[- ]legs?\b"),
("white padded bra","Bra","White","",r"\bpadded (?:cups?|bra)\b"),
("black underwired bra","Bra","Black","",r"\bunderwir(?:ed|e)\b"),
("pink unpadded bra","Bra","Pink","",r"\b(?:unpadded|non[- ]padded)\b"),
("brown suede boots","Boots","Brown","",r"(?<!imitation )\bsuede\b"),
("black leather jacket","Jacket","Black","",r"(?<!imitation )\bleather\b"),
("blue cotton cardigan","Cardigan","Blue","",r"\bcotton\b"),
("white linen blouse","Blouse","White","",r"\blinen\b"),
("green wool jumper","Sweater","Green","",r"\bwool\b"),
("pink jersey tee","T-shirt","Pink","",r"\bjersey\b"),
("black corduroy pants","Trousers","Black","",r"\bcorduroy\b"),
("trainers for men","Sneakers","","Menswear",""),
("ladies swimming costume","Swimsuit","","Ladieswear",""),
("bathing suit for kids","Swimsuit","","Baby/Children",""),
("purple pyjamas","Pyjama set|Pyjama jumpsuit/playsuit","Lilac Purple","",""),
("gray trousers","Trousers","Grey","",""),
("navy hoodie","Hoodie","Blue","",r"\bnavy\b"),
("crossbody handbag","Bag|Cross-body bag|Shoulder bag|Tote bag","","",r"\bcross[- ]?body\b"),
("gold coloured necklace","Necklace","Metal","",r"\bgold[- ]colou?red\b"),
("white lace camisole","Vest top|Top","White","",r"\blace\b"),
("cropped black trousers","Trousers","Black","",r"\bcropped\b"),
("warm winter coat","Coat","","",r"\b(?:padded|warm[- ]lined|thermal)\b"),
("summer linen blouse","Blouse","","",r"\blinen\b"),
("water-repellent outdoor jacket","Jacket","","",r"\bwater[- ]repellent\b"),
("floral print skirt","Skirt","","",r"\b(?:floral|flower(?:ed|s)?)\b"),
("ankle boots","Boots|Bootie","","",r"\bankle[- ](?:high|boots?)\b"),
("baby swimwear","Swimsuit|Swimwear bottom|Swimwear set|Swimwear top","","Baby/Children",""),
("nonexistent lunar suit xyz","Unknown","","",r"\blunar suit xyz\b"),
]
tests=[]
for i,(q,t,col,dep,regex) in enumerate(rows,1):
 c={'types':t.split('|')}
 if col:c['colour_master']=[col]
 if dep:c['source_index_group']=[dep]
 if regex:c['text_regex']=regex
 tests.append({'id':f'H{i:03}','query':q,'scope':'active','source_criteria':c})
old=json.load(open(p.parent/'baseline/tasks.json'))['relevance_tasks']
assert not {x['query'].casefold() for x in old}&{x['query'].casefold() for x in tests}
f=p/'holdout.json'
assert not f.exists()
f.write_text(json.dumps({'notes':'Frozen before candidate tuning. Binary literal source-support proxy; summer/warm/running/navy/baby criteria are imperfect. H41 baby source group includes older children; separately require source Baby section in scoring. No observed shopper judgments.', 'relevance_tasks': tests},indent=2)+'\n')
print(hashlib.file_digest(f.open('rb'),'sha256').hexdigest())
