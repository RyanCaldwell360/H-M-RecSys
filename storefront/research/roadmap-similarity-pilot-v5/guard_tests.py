"""Synthetic negative and positive controls for eligibility + exact-pair gates."""
from v5 import V5,eligibility
def article(id,typ,path,desc,name="",facets=None,department="Women",recent=1):
    return {"id":id,"productCode":id[:-2],"type":typ,"path":path,"department":department,"description":desc,"name":name,"facets":facets or [],"appearance":"Solid","colourFamily":"Black","recentPurchaseCount":recent,"image":f"/fake/{id}.webp"}
def facet(dim,val,evidence):return {"dimension":dim,"value":val,"evidence":evidence}
top=["fresh_tops","fresh_tops_tees_polos"]
shoe=["fresh_shoes","fresh_shoes_pumps"]
costume=["fresh_costumes","theme"]
coat=["fresh_jackets_coats","fresh_jackets_coats_coats"]
p={}
for a in [
 article("1001","T-shirt",top,"T-shirt in cotton jersey with short sleeves.",facets=[facet("sleeve_length","short","short sleeves")]),
 article("1101","T-shirt",top,"T-shirt in soft cotton jersey with short sleeves.",facets=[facet("sleeve_length","short","short sleeves")]),
 article("1201","T-shirt",top,"T-shirt in cotton jersey with long sleeves.",facets=[facet("sleeve_length","long","long sleeves")]),
 article("1301","T-shirt",top,"T-shirt in cotton jersey with short sleeves.","DIV+ black tee"),
 article("1401","T-shirt",top,"T-shirt in cotton jersey with short sleeves.",department="Kids"),
 article("1501","T-shirt",top,"T-shirt in cotton jersey with short sleeves.",recent=0),
 article("1002","T-shirt",top,"T-shirt in cotton jersey with short sleeves."),
 article("2001","Pumps",shoe,"Court shoes in imitation leather. Heel 7 cm."),
 article("2101","Pumps",shoe,"Court shoes in imitation leather. Heel 12 cm."),
 article("2201","Pumps",shoe,"Court shoes in imitation leather."),
 article("2301","Pumps",shoe,"Court shoes in imitation leather. Heel 8 cm."),
 article("3001","Dress",costume,"Fancy dress costume in shiny fabric."),
 article("3101","T-shirt",top,"Sports top in fast-drying fabric."),
 article("3201","T-shirt",top,"Soft cotton with decorative trim."),
 article("4001","Coat",coat,"Coat in cotton twill made with waterproof fabric.",facets=[facet("performance","waterproof","waterproof")]),
 article("4101","Coat",coat,"Coat in cotton twill with a zip."),
 article("5001","Sandals",["fresh_shoes","fresh_shoes_sandals"],"Sandals with a wide strap. Size 36-39."),
 article("5101","Sandals",["fresh_shoes","fresh_shoes_sandals"],"Sandals with a wide strap. Size 40-42."),
 article("5201","Sandals",["fresh_shoes","fresh_shoes_sandals"],"Sandals with a wide strap."),
]:p[a["id"]]=a
m=V5(p)
tests=[
 ("ordinary positive",m.pair_gate("1001","1101"),None),
 ("sleeve clash",m.pair_gate("1001","1201"),"explicit-sleeve_length-conflict"),
 ("special size marker",eligibility(p["1301"]),"explicit-special-sizing"),
 ("department mismatch",m.pair_gate("1001","1401"),"exact-category-type-conflict"),
 ("self family",m.pair_gate("1001","1002"),"same-family"),
 ("large heel difference",m.pair_gate("2001","2101"),"heel-height-conflict"),
 ("unknown heel",m.pair_gate("2001","2201"),"heel-height-not-corroborated"),
 ("near heel",m.pair_gate("2001","2301"),None),
 ("costume abstention",m.rank("3001","archive"),[]),
 ("sports exclusion",eligibility(p["3101"]),"specialist-use"),
 ("missing title identity",eligibility(p["3201"]),"missing-primary-identity-evidence"),
 ("weather construction",m.pair_gate("4001","4101"),"weather-thermal-evidence-conflict"),
 ("size range conflict",m.pair_gate("5001","5101"),"size-range-not-corroborated"),
 ("size range unknown",m.pair_gate("5001","5201"),"size-range-not-corroborated"),
 ("recent scope excludes archive candidate",any(x["articleId"]=="1501" for x in m.rank("1001","active")),False),
]
for name,got,want in tests:
    assert got==want,(name,got,want)
print(len(tests),"synthetic controls passed")
