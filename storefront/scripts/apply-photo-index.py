"""Apply verified exact photo routes to an exported storefront JSON before bitset build."""
import os
import argparse, json, re, hashlib
from pathlib import Path

def require(ok,msg):
    if not ok: raise ValueError(msg)

def apply_index(catalog,index,receipt,allowlist,legacy_dir,embedded_dir=None):
    require(index.get("source")=="Official Kaggle H&M competition images/","unexpected photo source")
    require(index.get("schemaVersion")==allowlist.get("schemaVersion")==receipt.get("schemaVersion")==1,"invalid versions")
    items=index["items"]; packs=index["packs"]; records=catalog["products"]; ids={p["id"] for p in records}
    require(len(ids)==len(records)==index["catalogArticles"]==catalog["scope"]["catalogSize"],"catalog ID/count mismatch")
    groups=[set(items),set(index["missingImageIds"]),set(index["failures"])]
    require(set.union(*groups)==ids and sum(map(len,groups))==len(ids) and len(index["missingImageIds"])==len(groups[1]),"photo index does not partition catalog")
    require(len(items)==index["converted"] and index["sourceImages"]==len(items)+len(index["failures"]),"photo totals mismatch")
    embedded=allowlist.get("embeddedPacks",{})
    uploaded=receipt.get("verifiedPacks")
    require(allowlist["packs"]==uploaded,"not every expected private pack is verified in upload receipt")
    require(not (set(uploaded)&set(embedded)) and packs=={**uploaded,**embedded},"photo pack coverage mismatch")
    if embedded:
        require(allowlist["allowUploads"] is False and index.get("embeddedPacks")==embedded and embedded_dir is not None,"embedded assets must be packaged with uploads closed")
        directory=Path(embedded_dir)
        assets={p.stem:p for p in directory.glob("*.bin")}
        require(set(assets)==set(embedded),"embedded files do not match declared manifest")
        for key,size in embedded.items():
            file=assets[key]
            require(size<=96*1024 and file.stat().st_size==size and hashlib.file_digest(file.open("rb"),"sha256").hexdigest()==key,"embedded file size or hash mismatch")
    require(receipt.get("site")==os.environ["HM_PRIVATE_SITE_ORIGIN"].rstrip("/"),"receipt not for the intended private Site")
    old=set()
    for p in records:
        aid=p["id"]; existing=p.get("image")
        require(re.fullmatch(r"\d{10}",aid),"invalid ID")
        if existing:
            require(existing==f"/products/{aid}.jpg" and (Path(legacy_dir)/(aid+".jpg")).is_file(),"unexpected original photo path")
            old.add(aid);continue
        if aid not in items:continue
        item=items[aid]; key=item["bundle"]; offset=item["offset"];length=item["bytes"]
        require(re.fullmatch(r"[a-f0-9]{64}",key) and key in packs and type(offset) is int and offset>=0 and type(length) is int and 0<length<=1048576 and offset+90+length<=packs[key] and re.fullmatch(r"[a-f0-9]{64}",item["sha256"]),"invalid photo bundle record")
        p["image"]=f"/_hm/photo/{key}/{offset}/{length}/{aid}.webp"
    require(len(old)==20,"all original 20 JPEG photos must be preserved")
    catalog["scope"]["photos"]=sum(bool(p.get("image")) for p in records)
    require(catalog["scope"]["photos"]==len(old|set(items)),"actual image coverage mismatch")
    return catalog

def main():
    p=argparse.ArgumentParser();p.add_argument("--catalog",required=True,type=Path);p.add_argument("--photo-index",required=True,type=Path);p.add_argument("--receipt",required=True,type=Path);p.add_argument("--allowlist",required=True,type=Path);p.add_argument("--out",required=True,type=Path);p.add_argument("--legacy-dir",required=True,type=Path);p.add_argument("--embedded-dir",type=Path)
    a=p.parse_args();load=lambda path:json.loads(path.read_text())
    c=apply_index(load(a.catalog),load(a.photo_index),load(a.receipt),load(a.allowlist),a.legacy_dir,a.embedded_dir)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(c,ensure_ascii=False,separators=(",",":"))+"\n")
    print("Validated photo index routes (embedded assets pending live deployment):",c["scope"]["photos"])
if __name__=="__main__":main()
