"""Make exact H&M product families and customer-facing names without altering article facts.
Input: full audited catalog and source articles.csv, output: catalog with productCode and optional original display name.
"""
import argparse,collections,csv,json,hashlib
from pathlib import Path
from normalize_display_names import clean_display_name
SOURCE_SHA="25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b"
def transform(catalog,source):
    rows={r["article_id"].zfill(10):r for r in csv.DictReader(source.open(encoding="utf-8"))}
    items=catalog["products"]
    assert len(rows)==len(items)==catalog["scope"]["products"]==105542
    assert set(rows)=={x["id"] for x in items}
    changed=0
    for p in items:
        raw=rows[p["id"]]
        assert p.get("sourceName",p["name"])==raw["prod_name"]
        code=raw["product_code"]
        assert code and code.isdecimal()
        p["productCode"]=code
        name=clean_display_name(raw["prod_name"],raw["product_type_name"])
        assert isinstance(name,str) and name.strip()
        if name!=raw["prod_name"]:
            p["sourceName"]=raw["prod_name"];p["name"]=name;changed+=1
    groups={p["productCode"] for p in items};recent={p["productCode"] for p in items if p.get("recentPurchaseCount")}
    assert len(groups)==47224 and len(recent)==15040
    assert sum(bool(p.get("image")) for p in items)==105100 and sum(bool(p.get("recentPurchaseCount")) for p in items)==28889
    print("Article records",len(items),"style families",len(groups),"recent families",len(recent),"normalized names",changed)
    return catalog
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("catalog",type=Path);a.add_argument("source",type=Path);a.add_argument("output",type=Path);v=a.parse_args()
    assert hashlib.file_digest(v.source.open("rb"),"sha256").hexdigest()==SOURCE_SHA
    d=transform(json.loads(v.catalog.read_text()),v.source)
    v.output.write_text(json.dumps(d,ensure_ascii=False,separators=(",",":"))+"\n")
