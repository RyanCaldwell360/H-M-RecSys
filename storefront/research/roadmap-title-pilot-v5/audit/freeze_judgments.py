import csv,json,hashlib,collections,pathlib
P=pathlib.Path(__file__).parent.parent
r=list(csv.DictReader((P/'independent-review-ready.csv').open()))
proposals=[x for x in r if x['status']=='proposed']; assert len(proposals)==141
# Independent human-like agent judgments recorded from evidence review; primary
# display line assessed separately from preserved secondary raw style identity.
# Sleeve-only expansions exact, but incomplete opaque titles fail readability.
opaque={3,5,6,11,12,14,17,18,19,20,23,26,37,39,42,44,45,48,67,74,96,102,109,114,115,117,119,130,131}
# Singular product descriptor can imply one article where source explicitly
# describes plural garments; source never establishes pack count.
pack_ambiguous={62,66,69,72,126}
specific={
30:'Description includes separate bow tie; primary shirt is true but incomplete as offer label; do not infer set quantity.',
50:'Source describes socks; raw 1p is not evidence of quantity; no quantity expanded.',
56:'One variant raw name omits 3PACK; plural category only is supported; do not infer family-wide quantity.',
58:'Different style identifiers Orlando/Peachy are preserved per variant; type supported.',
61:'One variant omits 3-pack; plural briefs supported, quantity not established.',
62:'Primary Bra singular, description Bra tops plural and raw 3-pack; quantity ambiguity, avoid singular as offer title.',
64:'Four pairs of knee highs explicitly in description; 4-pair expansion true and intelligible; keep raw reference.',
66:'Primary singular bodysuit, source explicitly plural bodysuits; do not imply single unit.',
68:'Plural one-piece pajamas supported; 3P/3PACK only raw identity (no count added).',
69:'Primary singular bodysuit, description explicitly plural; quantity ambiguity.',
72:'Primary singular bodysuit, source explicitly plural; keep raw 2P tokens not interpreted.',
75:'Pajamas supported; raw variant sleeve tokens disagree and are untouched.',
84:'MANGO in raw identity not established as brand; source only shoulder bag supported.',
95:'Top supported but less specific than raw tank; useful as secondary only, neutral overall.',
96:'Literal sleeve expansion supported but raw price-like token 19.99:- retained in visible title; misleading/unclear as shopper title.',
101:'Romper suit source agrees with broad one-piece; type metadata Top not reliable; no added type.',
114:'Long-sleeve token supported; plus sign ambiguous, no size inferred; incomplete customer title.',
120:'Pajamas plural source supported; s/l and 2-p raw not interpreted.',
126:'Singular bodysuit vs source plural bodysuits; pack quantity ambiguous.',
130:'Sleeve length supported, but polo-shirt type not present in visible style and opaque pack token; insufficient title.',
}
# Fix quote typo by source edit before run if needed.
neutral={50,51,52,54,55,57,59,63,77,79,82,90,95,118,121,122,124,128,134,137}
# These primary descriptors restate an already clear style or add no meaningful
# detail; formatting is readable and factually supported nonetheless.
ambiguous=pack_ambiguous
out=[]
for i,x in enumerate(proposals,1):
 s=json.loads(x['all_source_and_variant_evidence'])
 desc=s['source'][0]['description'];assert all(a['description']==desc for a in s['source'])
 # Verify original style always stored per variant; each literal expansion has exact source span.
 raw={a['id']:a['original_name'] for a in s['source']}
 for v in s['candidate']['variants']:
  assert v['raw_style']==raw[v['article_id']]
  for e in v['expansions']:
   ev=e['evidence'];assert desc[ev['start']:ev['end']]==ev['text']
 support='ambiguous' if i in ambiguous else 'supported'
 readable='no' if i in opaque else 'yes'
 if i in opaque: utility='hold'
 elif i in ambiguous:utility='hold'
 elif i in neutral:utility='neutral'
 elif i==30:utility='neutral'
 elif not x['primary_descriptor']:utility='sleeve_only' if i!=64 else 'quantity_expansion'
 else:utility='primary'
 note=specific.get(i)
 if not note:
  if i in opaque: note='Sleeve expansion literal and true but visible style does not clearly identify the garment or retains opaque merchandising tokens; insufficient customer title.'
  elif not x['primary_descriptor']:note='Literal sleeve term supported by source; existing recognizable garment noun remains visible; mechanical improvement only.'
  elif i in neutral:note='Primary descriptor supported and readable but largely restates already recognizable raw name; no unsupported attribute or count added.'
  else:note='Primary descriptor corresponds to literal source product noun/feature; no unsupported material, brand, fit, or quantity introduced.'
 out.append(dict(index=i,productCode=x['productCode'],descriptor_kind=x['descriptor_kind'] or 'expansion_only',raw_style=x['raw_style'],expanded_style=x['expanded_style'],primary_descriptor=x['primary_descriptor'],semantic_support=support,readability=readable,utility=utility,style_identity_visible_preserved='yes_as_secondary_source_alias',joint_gate='yes' if support=='supported' and readable=='yes' else 'no',notes=note))
a={x['productCode']:x for x in r}
ids=json.load((P/'independent-abstention-pin.json').open())
# Independent 30-case qualitative review; these are candidate opportunities,
# not verified new rules and not release decisions.
missed={
1:('yes','Imitation leather loafers (exact and not claiming leather).'),
2:('yes','Long-sleeve Henley; conflicting source type sweater vs explicit Henley, preserve raw; sleeve expansion alone supported.'),
3:('yes','Sneakers; trainers source, raw Runner does not prove running performance.'),
4:('yes','Long-sleeve tops plural, no quantity claim; source type T-shirt vs top ambiguity; at least sleeve expansion supported.'),
5:('yes','Oversized coat explicitly sourced.'),
6:('uncertain','Blouse vs raw tee conflict; preserve name rather than overwrite; source type broad top.'),
7:('yes','Stretch-twill treggings literal; no inferred fabric material.'),
8:('yes','Hobo bag literal; raw same, detachable shoulder strap gives useful secondary detail.'),
9:('no','Already identifies 3/4-length microfiber leggings; quantity raw unchanged.'),
10:('yes','Long-sleeve top source; safe sleeve expansion in raw even though type conflict.'),
11:('yes','Leggings literal; label already recognizable but all-over print only one pair, never generalize.'),
12:('yes','Platform sandals explicit, compatible broadly with Heels; do not infer height unless exact.'),
13:('yes','T-shirts source explicit; short sleeves not said, do not expand SS; no quantity inference.'),
14:('yes','Padded dog jacket literal; product type Dog Wear, never human clothing.'),
15:('yes','Ankle-length dungarees; space for growing tummy literal but no unsupported maternity label.'),
16:('yes','Long-sleeve top literal; type conflict broad, avoid tee claim.'),
17:('yes','Round sunglasses explicit useful shape.'),
18:('yes','Long-sleeve top or raw sleeve expansion; source T-shirt vs top uncertainty; no added unsupported type.'),
19:('yes','Hair elastics without metal clips; raw 10p count unverified.'),
20:('yes','Shorts explicit source, trousers broad discrepancy; keep source and variant guard.'),
21:('no','Interactive tee already clear; straight fit detail possible but low incremental value.'),
22:('yes','Polo shirt explicit source, T-shirt metadata conflict; safe sleeve expansion.'),
23:('yes','Cycling shorts source literal, no performance claim or quantity inference.'),
24:('uncertain','Hat vs raw cap and Beanie; explicit jersey hats, no unsupported cap/beanie subtype.'),
25:('yes','Denim leggings literal; source broad trousers, do not infer jeans.'),
26:('yes','Long-sleeve top exact; sleeve expansion safe despite type conflict.'),
27:('no','Jacquard socks already explicit, pack count not confirmed.'),
28:('yes','Sarong literal; scarf type disagreement, do not relabel as scarf.'),
29:('yes','Fleece jacket and trousers set explicitly supported.'),
30:('yes','Fleece jacket source literal; broad Top type conflict; thermal mid layer literal but no performance assertion.')
}
ab=[]
for i,k in enumerate(ids,1):
 x=a[k];j,n=missed[i]
 ab.append(dict(index=i,productCode=k,risk=x['risk'],raw_style=x['raw_style'],reason=x['reason'],missed_value=j,notes=n))
for name,rows in [('proposal-judgments.tsv',out),('abstention-judgments.tsv',ab)]:
 with (P/'audit'/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t');w.writeheader();w.writerows(rows)
