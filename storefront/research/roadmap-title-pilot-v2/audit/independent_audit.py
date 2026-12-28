"""Frozen independent agent audit: manual judgments, source text and metadata only.
No prior candidate judgments used as accuracy labels.
"""
import csv,json,hashlib,collections,re
from pathlib import Path
here=Path(__file__).parent
r=list(csv.DictReader((here.parent/"holdout-review-ready.csv").open()))
p=[x for x in r if x["revised_status"]=="proposed"]
assert len(p)==105
# Short manual notes in exact proposal order; all rows inspected.
notes=[
"Patterned satin scarf; more descriptive than personal name.",
"Pleated weave explicit across variants; clearer than untranslated plisse.",
"Sunglasses supported; generic noun loses round/metal clue in alternate source name.",
"Sports headband described; hairband can imply different accessory and loses functional context.",
"Weekend bag explicitly named; original opaque and shared description corroborates.",
"Bumbag/waist-or-shoulder function is explicit; Bag loses useful type.",
"Fitted stretch jersey skirt supported; adjective order awkward.",
"Wide straight legs explicit; easy descriptor vs coded trousers.",
"High waist and fast-drying yoga tights explicit; ankle length omitted, still good.",
"Straight-leg extra-high waist denim jeans explicit; good shopper title.",
"High waist explicit; flare and crepe omitted, but clearer than code.",
"Regular waist and slim legs explicit; better than Primo slacks.",
"Long sleeves and jersey explicit; adjective order awkward.",
"Short dress and long sleeves explicit; juxtaposed short/long wording clunky.",
"Short jersey dress supported; adjective order awkward.",
"Printed jersey dress explicit in description and print-related metadata.",
"V-neck and jersey both stated; fit/slip details not essential here.",
"Short dress explicit; modest improvement over internal name.",
"Chiffon and long puff sleeves explicit; strong.",
"Front buttons stated; good clear dress description.",
"Printed jersey description explicit but some variants marked Solid: cannot attest family-wide print.",
"Fitted jersey dress explicit; order awkward.",
"Fitted sturdy jersey dress explicit; order awkward.",
"Calf-length jersey valid, but drops explicit slip-dress subtype from source name.",
"Coat explicitly described with fitted shape despite source type Outdoor Waistcoat; validate photo/category separately.",
"Front zip explicit; meaningful vs SOL; no unsupported waterproof claim.",
"Jacket explicit; generic but original opaque.",
"Set explicitly includes bodysuit and leggings; quantity/included pieces preserved.",
"Dog jumper explicit; source type capitalization difference harmless.",
"Wedge heels described; generic sandals loses the original wedge feature.",
"Trainers/sneakers ordinary synonym; more intelligible than code.",
"Sandals explicit; original sandalette equivalent; loses heeled specificity noted by source type.",
"Printed jersey two-piece pajamas explicit; variant Solid appearance conflicts with print claim.",
"Long sleeves and front buttons explicit; accurate nightshirt.",
"Velour all-in-one explicit; source names mention feet while description does not establish feet, retain as review nuance rather than infer.",
"Mid waist = regular-rise reasonable; loses explicitly described side ties also present in source name.",
"Triangle bikini top explicit; generic bikini top drops distinguishing subtype from name.",
"High waist explicitly described; clearer than HR abbreviation.",
"Phone case correct but loses iPhone context/selfie-light function, model compatibility in desc not title; no unsupported fit claim.",
"Long-sleeve jersey explicit; more useful than internal name.",
"Cable-knit V-neck jumper/sweater synonym; both features explicit.",
"Fine-knit explicit; original crewneck is useful but not independently explicit in description; mixed.",
"Jersey and vest/tank top explicit/common synonym; useful addition.",
"V-neck blouse explicit; good.",
"Fine-knit V-neck explicit; adds fine-knit to prior V neck.",
"V-neck and front buttons explicit; good.",
"Printed jersey T-shirt explicit, adjective order awkward; some variants Stripe metadata does not establish print method.",
"Fine-knit long-sleeved sweater explicit; cashmere omitted, more useful than code.",
"Top correct but overly broad; source tank shape verified by narrow adjustable straps.",
"Jersey T-shirt correct; minor useful addition.",
"Fine-knit long sleeves explicit; better vs generic name.",
"Button front and long sleeves explicit; good.",
"Long-sleeve blouse explicit, clearer than Shelltop code.",
"Short sleeves and button front explicit; adds closure.",
"Rib-knit and V-neck explicit; good.",
"V-neck top correct, but original strap top plus explicit spaghetti straps more informative; mixed.",
"Print motif and long sleeves explicit; some Application/3D metadata needs exact-variant review before shared printed label.",
"Fitted jersey T-shirt explicit; adjective order awkward; original baby tee short silhouette useful.",
"Jersey long sleeves correct, but original roller neck and explicitly polo-neck lost.",
"V-neck sleeveless blouse explicit; good.",
"Button front long sleeves explicit; clear vs opaque name.",
"Briefs correct but hipster subtype and low waist explicit and lost.",
"Balconette and underwire explicit, but strapless and padded design are important original/source concepts lost.",
"Aviator-style explicitly described; generic sunglasses loses source-name subtype.",
"Paper straw hat explicitly described; generic Hat loses source-name straw feature.",
"Bucket hat explicit, original pile also supported and lost; mixed.",
"Earrings accurate; original Stud not corroborated by description, generic safer but little semantic gain.",
"Pair of metal hoop earrings explicit; plural is correct, no pack claim.",
"Hobo bag explicitly described; Bag loses subtype from source name.",
"Shopper bag explicit; more clear than internal name.",
"Sports tights with fast-drying fabric explicit; functional claim source-backed.",
"Shorts correct and new useful noun; five-pocket pull-on features lost, mixed.",
"Imitation leather = faux leather, leggings exact; no genuine leather claim.",
"High waist and gentle flare explicit; good.",
"Short skirt explicit, better than internal name; denim omitted.",
"Slim-fit trousers explicit; adds garment noun vs abbreviation, minor.",
"High waist and calf length stated; good.",
"Puff sleeves and A-line dress explicitly stated; strong.",
"Fine rib knit and calf length explicit; good.",
"Knee length and chiffon explicit; good, wrap omitted.",
"Mesh embroidered explicit; adjective order awkward.",
"Short jersey dress explicit; adjective order awkward.",
"V-neck satin dress explicitly stated; strong.",
"Pleated jersey explicitly stated; good.",
"Short puff sleeves and short dress explicit, potentially clunky order.",
"Short dress correct and modest gain; halter neck omitted.",
"Long-sleeved cotton jersey bodysuit explicit; good.",
"Coat explicitly described, source type Jacket conflict; opaque name improved but only generic descriptor.",
"Jacket supported; Raincoat from original not substantiated as waterproof so cautious but functional distinction lost.",
"Pool shoes with foot strap = pool slides; water shoes implies aquatic footwear, unsupported functional class.",
"Fine-knit pajamas and printed top explicitly stated; print title generally reasonable.",
"One-shoulder bikini top explicitly described; generic bikini top loses key original subtype.",
"Balconette and front lacing explicit; good.",
"Puff sleeves and front buttons explicitly supported.",
"Jersey and text print on sleeves supported; adjective order awkward and print placement nonspecific.",
"Jersey T-shirt explicitly supported; modest improvement.",
"Short button-front top explicit; cami straps original/description lost; mixed.",
"Cotton jersey T-shirt explicit and useful vs internal name.",
"V-neck lace blouse explicit and useful.",
"Long-sleeve cardigan explicit; fluffy/hairy knit source clue lost; little net gain.",
"Button-front long sleeves clearly supported.",
"Sweater explicitly described; original Chain refers metal chain decoration but otherwise opaque, modest gain.",
"Lace briefs correct but Brazilian cut and high rise explicit and dropped.",
"Jersey bra explicit, clearer than opaque original; no support claim.",
"Lace tights correct, identical semantic terms to original."
]
assert len(notes)==105
# Utility categories: better includes modest gain; tradeoff/neutral not counted as better.
worse={3,5,29,36,38,48,58,61,62,63,64,68,89,91,102}
mixed={2,23,31,34,35,41,55,57,65,66,71,88,96,99,104}
awkward={6,12,13,14,15,20,21,22,32,39,46,57,80,81,84,86,94}
variant_uncertain={20,32,46,56}
support_ambiguous={3,20,32,46,56}
support_unsupported={89}
rows=[]
for i,x in enumerate(p):
    variants=json.loads(x["all_variant_source_and_evidence_json"])
    # Manual review considered all variant descriptions, source type and pattern differences.
    rows.append({"productCode":x["productCode"],"root":x["root"],"scope":x["scope"],"variantRisk":x["variant_risk_class"],"variants":len(variants),"uniqueDescriptions":len({v["description"] for v in variants}),"title":x["revised_family_title"],"originalNames":list(dict.fromkeys(v["original_name"] for v in variants)),"semanticSupport":"unsupported" if i in support_unsupported else "ambiguous" if i in support_ambiguous else "supported","utility":"worse" if i in worse else "mixed-or-equivalent" if i in mixed else "better","readability":"awkward" if i in awkward else "acceptable","variantConsistency":"uncertain-pattern-metadata" if i in variant_uncertain else "source-description-consistent","packIssues":False,"unsupportedSafetyOrCompatibilityClaim":i in support_unsupported,"notes":notes[i]})
# Abstention cohort frozen by 2 per distinct reason, SHA-ordered, all inspected.
a=[x for x in r if x["revised_status"]!="proposed"]
a.sort(key=lambda x:hashlib.sha256(("audit-title-v2:"+x["productCode"]).encode()).hexdigest())
seen=collections.Counter();selected=[]
for x in a:
    k=x["revised_reason"]
    if seen[k]>=2:continue
    seen[k]+=1;selected.append(x)
# Each manually judged from original name + source, not assumed correct because guard fired.
ab={
"0403994":("missed-opportunity","Shorts explicit even with leading CONSCIOUS; source supports short drawstring shorts."),
"0728156":("reasonable","Blazer identity is useful; generic jacket loses it."),
"0831252":("mixed","Mini original and 4-cm size useful; alternate Hair clips at least clarifies item; could be mini metal hair clips."),
"0895762":("missed-opportunity","Culottes and calf length explicit; source-backed title could improve."),
"0687092":("reasonable","Existing Lip balm Lisa identifies product; generic Lip balm gains little."),
"0655252":("missed-opportunity","Two pairs of hooks and eyes are fasteners, not item quantity; guard falsely triggers."),
"0859743":("reasonable","2p pack indicator must not disappear."),
"0739509":("reasonable","Rain jacket already describes intended function; no value from same noun."),
"0708358":("reasonable","2pk must be preserved; not clear to derive alternate without pack."),
"0703805":("mixed","Mules more specific than sandal, both supported; title could combine slip-on sandals if desired."),
"0692836":("mixed","Source says knee-length shorts; original clamdiggers not precise pants class; improve with explicit knee length."),
"0814015":("reasonable","Multiple items and pairs explicitly stated; no simple noun substitution."),
"0899967":("mixed","Tapered joggers would clarify fit; loses pull-on construction from original, could combine."),
"0590387":("reasonable","Bikini already descriptive; generic Bikini little gain."),
"0806800":("reasonable","Maternity use explicit via Mama and tummy fit; cannot omit from functional title."),
"0699667":("reasonable","Headphones already adequate; could add on-ear, but no need for generic replacement."),
"0445419":("reasonable","Original tee identity useful, proposed top loses detail."),
"0619720":("reasonable","Tee vs sports top distinction; generic top not clearly better."),
"0689814":("reasonable","Source lace trim explicit; title loses distinctive lace."),
"0709985":("reasonable","Nursing bra identity must be retained; regular sports bra misleading."),
"0809590":("reasonable","Headphones title already adequate; child-specific compatibility claims need care."),
"0685011":("reasonable","Cropped length supported, candidate drops useful detail."),
"0649331":("mixed","Description says short shorts, original Joggers conflict; source name vs description requires validation rather than confident rewrite."),
"0894762":("missed-opportunity","Capri is a style name here, not pants; exact coat explicit; wrong raw-token classification."),
"0867461":("mixed","Check in name may conflict with unstated pattern; exact metadata/photo verify, no shared check label without evidence."),
"0619280":("reasonable","Lace explicit; generic Briefs loses it."),
"0914414":("reasonable","Padded/removable inserts are relevant; lace-only loses source specificity."),
"0517961":("reasonable","Set of top AND shorts; Pajama top misrepresents included pieces."),
"0582480":("mixed","Source bikini top more specific; original Bra refers construction; preserve both function and padding where supported."),
"0788139":("reasonable","Crop and maternity information matter; proposed ankle-length jeans lose maternity."),
"0577179":("reasonable","Bra top with lace yoke/cap sleeves; proposed regular bra loses top functionality.")
}
# The actual hash-derived cohort must match notes.
assert set(ab)=={x["productCode"] for x in selected},(set(ab)-{x["productCode"] for x in selected},{x["productCode"] for x in selected}-set(ab))
abrows=[{"productCode":x["productCode"],"reason":x["revised_reason"],"scope":x["scope"],"original":x["representative_original_name"],"preGuard":x["revised_pre_guard_title"],"judgment":ab[x["productCode"]][0],"notes":ab[x["productCode"]][1]} for x in selected]
def write(name,obj): (here/name).write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")
write("proposal-judgments.json",rows);write("abstention-judgments.json",abrows)
summary={"proposalsJudged":len(rows),"abstentionsJudged":len(abrows),"totalFamilies":len(r),"variantsInspected":sum(x["variants"] for x in rows),"proposalSemanticSupport":dict(collections.Counter(x["semanticSupport"] for x in rows)),"utility":dict(collections.Counter(x["utility"] for x in rows)),"readability":dict(collections.Counter(x["readability"] for x in rows)),"variantConsistency":dict(collections.Counter(x["variantConsistency"] for x in rows)),"abstentions":dict(collections.Counter(x["judgment"] for x in abrows)),"inputSHA256":hashlib.sha256((here.parent/"holdout-review-ready.csv").read_bytes()).hexdigest()}
write("summary.json",summary);print(json.dumps(summary,indent=2))
