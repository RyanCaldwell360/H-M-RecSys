import csv,json,hashlib,collections,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'independent-review-ready.csv'
# Independent row-by-row notes from visible source evidence, not candidate implementation.
# U=clear improvement, M=marginal improvement; P=polished primary/acceptable secondary, C=style still code-heavy/awkward.
# A=approve primary descriptor (distinct useful consumer label); S=approve only safe sleeve expansion or suppress redundant primary;
# H=hold on product-name UX, though semantic evidence is sound. No new style or quantity inference.
J={
2:('U','C','A','Literal shirt and long sleeves; adds missing product noun. Style still bd code; avoid duplicating sleeve detail visually.'),
3:('M','C','S','Long sleeves explicit; only expansion, readable noun already present, TVP remains.'),
4:('M','C','S','Long sleeves explicit; Haze Long-sleeve still lacks garment noun; expansion safe but not polished title.'),
5:('U','C','S','Long-sleeved cotton jersey top supports L/S expansion; Tee already informative; Price code remains.'),
6:('U','C','A','Shirt and long sleeves explicit; primary adds missing shirt noun; bd code retained secondary.'),
7:('M','C','S','Long-sleeved printed cotton jersey top; long-sleeve alone lacks noun.'),
8:('M','C','S','Explicit long sleeves; lacks garment noun and hides useful off-shoulder detail; expansion safe.'),
9:('U','P','A','Straight-cut shirt explicitly stated; primary supplies noun and fit; long sleeves explicit.'),
10:('M','C','S','Short puff sleeves explicitly stated. Short-sleeve expansion only, cropped top noun missing.'),
11:('M','C','S','Short sleeves explicitly stated; no garment noun in style after expansion.'),
12:('U','P','S','Both exact raw-name order variants retain identity; short-sleeved shirt stated, resort shirt noun already present.'),
13:('U','P','A','Long-sleeved top explicit; descriptor adds product noun; expansion repeats sleeve only in secondary.'),
15:('U','C','S','Short-sleeved shirt and muscle fit explicitly supported. All-caps merchandising style remains heavy.'),
16:('U','P','A','Cropped jumper explicit; sweater is regional synonym. Long sleeves explicit.'),
17:('U','P','S','Long sleeves explicitly stated; tee noun remains.'),
18:('U','P','S','Short sleeves explicitly stated; linen shirt style visible; no need to duplicate primary.'),
20:('U','C','A','Cropped fitted blouse is exact source wording; SS unexpanded despite source short sleeves, fine conservative abstention; opaque speed code remains.'),
21:('U','C','S','Long sleeves explicit in cold-shoulder blouse; clear expansion, caps remain.'),
22:('M','C','H','T-shirt literal and Tee already signals same thing. Price-like 14.99 remains in secondary and should not read as current price. SS lacks explicit short sleeve evidence; correct not to expand.'),
23:('U','P','S','Long-sleeved top is exact; expansion clarifies existing product noun.'),
24:('M','C','S','Long-sleeved top literal; expansion lacks noun.'),
25:('U','C','A','Fitted top with long puff sleeves supports long-sleeve top; adds noun; CSP code remains secondary.'),
26:('M','C','S','Long sleeves explicit; style lacks product noun and CSP code remains.'),
27:('U','C','A','Short-sleeved shirt exact; adds noun; misspelled linnen untouched in style.'),
28:('U','P','S','Long sleeves explicitly stated; tee noun already available.'),
29:('M','C','S','Long-sleeved top explicit; expansion without noun, caps remain.'),
32:('U','C','A','Brazilian briefs exact; adds briefs noun for cryptic style. 2p count preserved, not independently established.'),
34:('U','C','A','Shortie briefs exact; adds briefs noun. 3p raw count not verified.'),
35:('U','C','A','Hipster briefs exact; adds garment noun. 3p remains unverified raw token.'),
36:('U','C','A','Boxer briefs exact; helps variants named only Stina 5-p. Repetition for boxer variants acceptable with secondary subdued.'),
37:('U','C','A','Briefs source literal; style names vary but all share source description. No inferred Brazilian cut in primary. Raw 2p/2pk not quantity verified.'),
41:('M','C','H','Tights literal; most styles already say tights (one typo tghts); type-only label low novelty. No inferred pack count.'),
46:('U','C','A','Trunks literal; variants named only Robin 10 pk Basic benefit. No inferred quantity.'),
54:('U','C','A','Socks source literal; style lacks noun. 5 pk unverified, retained unchanged.'),
59:('U','C','A','Thong briefs exact; adds briefs noun for raw thong style. Pack count not established.'),
62:('U','C','A','Long-sleeved bodysuits explicit across variants; primary clear, expanded style body/pack codes secondary; quantity not inferred.'),
63:('U','C','A','Pyjamas supports American pajamas; primary clarifies PJ. LS refers to top only; leaving LS unchanged avoids ambiguity; 2PCS retained without inference.'),
64:('U','C','S','Long-sleeved tops explicit; safe LS expansion in existing T-shirt name. 3P not verified; keep raw.'),
65:('U','C','A','Long-sleeved bodysuits exact, clarifies BODY. Raw 3PACK and TVP retained; quantity not inferred.'),
66:('U','C','A','Long-sleeved bodysuits exact; all source variants consistent, some raw names omit LS; primary works across family. Pack count not inferred.'),
73:('U','P','A','Short A-line skirt directly stated; strong improvement from opaque Mim.'),
76:('U','C','A','Pyjamas literal; clear primary for cryptic Regina SL Rib set; no sleeve code expansion from SL.'),
77:('U','C','A','Bra literal; raw wireless padded Rio lacks noun. Type-only primary useful but less specific than supported wireless/padded facts.'),
80:('U','P','A','Cardigan directly stated, clear improvement over Dragon.'),
81:('U','P','A','Jeans literal. Raw style names fit and code but no garment noun; useful.'),
84:('U','C','A','Chinos literal, clarifies cryptic HW TRS.'),
85:('U','C','A','Hoop earrings exact; raw hoop pk lacks earrings noun; no pack quantity assertion.'),
87:('U','P','A','Trainers supports US synonym sneakers; raw Doris Runner could imply sport/runner, accurate primary avoids.'),
88:('U','P','A','Ankle-length dress in satin exact; strong descriptive primary.'),
95:('M','C','H','Vest top supports tank top; raw already tank and linnen misspelled; type-only modest clarity but no meaningful new feature.'),
96:('U','P','A','Long raglan sleeves and jacket description support label; raw has no noun. Sleeve length weak differentiator for jacket, padded knee-length more informative; no wrong claim.'),
98:('M','P','H','Jumper plus long sleeves support long-sleeve sweater; raw already sweater. Long sleeves routine, low-value descriptor.'),
102:('U','P','A','Long-sleeved top explicit; strong noun clarity over Adele LS.'),
103:('U','P','A','Short-sleeved shirt literal; clear improvement over Kent ss.'),
104:('U','C','S','Short sleeves explicit, dress noun already present; DIV code remains.'),
105:('U','C','A','Short-sleeved shirt literal, adds noun; bd/spacing and code retained secondary.'),
106:('U','C','S','Long-sleeved top literal; tee in raw; caps and PRICE retained secondary.'),
107:('U','C','A','Short-sleeved shirt literal; adds noun and decodes SS; aop code remains.'),
108:('U','C','S','Long-sleeved top exact; tee visible, style words/code retained.'),
110:('U','P','A','Long-sleeved dress in jersey exact; jersey supplies useful differentiator; primary and secondary repeat sleeve/dress, style still visible.'),
111:('M','C','S','Long sleeves explicit; Tobias Long-sleeve still lacks noun.'),
112:('U','C','S','Short-sleeved jumpsuit explicit; trailing Short-sleeve modifier awkward but identity preserved.'),
113:('U','P','S','Long-sleeved top literal; T-shirt in name; safe expansion.'),
114:('U','P','S','Long-sleeved top exact; tab/button sleeves do not contradict full length.'),
122:('U','C','A','Leggings directly stated. Raw style says Tights, potential naming mismatch resolved by source-backed primary, keep style subordinate; 2P not an asserted count.'),
127:('U','C','A','Hipster briefs exact; provides briefs noun despite cryptic style and unknown 2pk count.'),
131:('U','P','S','Long-sleeved tops exact; tee noun present; 2-pack not verified in source and raw retained only.'),
140:('U','P','A','Long-sleeved jumper supports sweater; raw Jenny Velour lacks noun. Sleeve weak as differentiator but adds garment noun, no inferred velour fabric.'),
141:('U','C','A','Trousers literal, clarifies TRS; style retains catalog collection identifiers.'),
142:('M','C','H','Long-sleeved cardigan literal, but raw cardigan already clear and sleeve typical; DIV+ code remains.'),
143:('U','P','A','Skinny-fit jeans literal, adds jeans noun and fit; opaque 79 stays secondary.'),
148:('M','P','H','Jumper means sweater in US, but raw already jumper; synonym improves regional terminology marginally, no new information.')
}
def main():
 rows=list(csv.DictReader(SRC.open()));proposals=[(i,x) for i,x in enumerate(rows) if x['status']=='proposed']
 assert len(proposals)==72 and set(J)=={i for i,_ in proposals}
 result=[];total_exp=0;issues=[]
 for i,x in proposals:
  utility,readability,decision,note=J[i];d=json.loads(x['all_source_and_variant_evidence']);src={a['id']:a for a in d['source']};variants=d['candidate']['variants']
  exact=True;identity=True;sleeves=0;pack=0
  for v in variants:
   a=src[v['article_id']];raw=v['raw_style'];expected=raw
   if raw!=a['name']:identity=False;issues.append([i,a['id'],'raw style differs from source name'])
   for e in sorted(v['expansions'],key=lambda e:e['start'],reverse=True):
    # independent integrity check of exact text offsets; manual review above judged semantic support.
    proof=e['evidence'];dim=proof['dimension']
    if raw[e['start']:e['end']]!=e['raw'] or a['description'][proof['start']:proof['end']]!=proof['text']:
     exact=False;issues.append([i,a['id'],'source span mismatch'])
    expected=expected[:e['start']]+e['replacement']+expected[e['end']:]
    if dim=='sleeve_length':
     sleeves+=1
     if not re.search(r'\b(?:long|short)[ -]',proof['text'],re.I):exact=False;issues.append([i,a['id'],'sleeve evidence missing explicit length'])
    else:pack+=1
   if expected!=v['expanded_style']:identity=False;issues.append([i,a['id'],'non-expansion style change'])
  total_exp+=sleeves
  result.append({'productCode':x['productCode'],'row_index':i,'scope':x['scope'],'kind':x['kind'],'descriptor_kind':x['descriptor_kind'],'raw_style':x['raw_style'],'expanded_style':x['expanded_style'],'primary_descriptor':x['primary_descriptor'],'variants_reviewed':len(src),'semantic_support':'supported','utility_dual_vs_raw':'clear' if utility=='U' else 'marginal','readability':'clear primary/usable secondary' if readability=='P' else 'secondary remains code-heavy/incomplete','style_identity_visible_preserved':'yes' if identity else 'no','sleeve_source_spans_exact':'yes' if exact else 'no','sleeve_expansions':sleeves,'other_expansions':pack,'conservative_decision':{'A':'approve primary description; keep exact style secondary','S':'approve sleeve expansion only; no primary or avoid redundancy','H':'hold low-value/redundant primary; preserve raw'}[decision],'notes':note})
 if issues:print(issues)
 with (HERE/'judgments.csv').open('w') as f:
  writer=csv.DictWriter(f,fieldnames=result[0].keys());writer.writeheader();writer.writerows(result)
 summary={'reviewed_proposals':len(result),'abstentions_not_reviewed':len(rows)-len(result),'semanticSupport':dict(collections.Counter(r['semantic_support'] for r in result)),'utility':dict(collections.Counter(r['utility_dual_vs_raw'] for r in result)),'readability':dict(collections.Counter(r['readability'] for r in result)),'identity':dict(collections.Counter(r['style_identity_visible_preserved'] for r in result)),'recommendations':dict(collections.Counter(r['conservative_decision'] for r in result)),'variant_rows':sum(r['variants_reviewed'] for r in result),'sleeve_expansion_families':sum(r['sleeve_expansions']>0 for r in result),'sleeve_expansions':total_exp,'other_expansions':sum(r['other_expansions'] for r in result),'span_or_identity_issues':issues,'input_sha256':hashlib.sha256(SRC.read_bytes()).hexdigest(),'judgment_sha256':hashlib.sha256((HERE/'judgments.csv').read_bytes()).hexdigest()}
 (HERE/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
