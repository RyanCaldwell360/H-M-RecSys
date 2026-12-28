"""Package missing official photos as small owner-private Sites static assets.
Does not issue network requests or assert hosted verification. Preserves R2 receipts.
Source media must remain outside Git; deployment artifact includes validated assets.
"""
import os
import argparse, json, hashlib, collections
from pathlib import Path
MAX=96*1024
HDR=90
SITE=os.environ["HM_PRIVATE_SITE_ORIGIN"].rstrip("/")
def sha(data):return hashlib.sha256(data).hexdigest()
def load(path):return json.loads(path.read_text())
def run(index,receipts,previous_dir,output_dir,out_index,out_allow):
    assert index["schemaVersion"]==1 and index["converted"]==105100
    verified={}
    for p in receipts:
        r=load(p); assert r["schemaVersion"]==1 and r["site"]==SITE
        for key,size in r["verifiedPacks"].items():
            assert index["packs"].get(key)==size and key not in verified
            verified[key]=size
    assert verified
    custodian=collections.defaultdict(list)
    for aid,item in index["items"].items():custodian[item["bundle"]].append((aid,item))
    assert set(custodian)==set(index["packs"])
    output_dir.mkdir(parents=True,exist_ok=True)
    assert not list(output_dir.iterdir()),"output directory must be empty"
    final={}; embedded={}; pending=[]; data=bytearray()
    def flush():
        nonlocal data,pending
        if not pending:return
        b=bytes(data); key=sha(b); assert key not in embedded and key not in verified and len(b)<=MAX
        (output_dir/(key+".bin")).write_bytes(b)
        embedded[key]=len(b)
        for aid,item,offset in pending:
            final[aid]={**item,"bundle":key,"offset":offset}
        data=bytearray();pending=[]
    for key,entries in custodian.items():
        source=(previous_dir/(key+".bin")).read_bytes()
        assert len(source)==index["packs"][key] and sha(source)==key
        for aid,item in sorted(entries,key=lambda x:x[1]["offset"]):
            off=item["offset"]; n=item["bytes"]; record=source[off:off+HDR+n]
            expected=("HMIMG1!!"+aid+str(n).zfill(8)+item["sha256"]).encode()
            assert record[:HDR]==expected and len(record)==HDR+n and sha(record[HDR:])==item["sha256"]
            if key in verified:
                final[aid]=item;continue
            assert len(record)<=MAX
            if len(data)+len(record)>MAX:flush()
            pending.append((aid,item,len(data)));data.extend(record)
    flush()
    assert set(final)==set(index["items"]) and len(final)==105100
    assert all(final[aid]["sha256"]==v["sha256"] for aid,v in index["items"].items())
    assert sum(embedded.values())+sum(verified.values())==sum(index["packs"].values())
    out_index.write_text(json.dumps({**index,"items":final,"packs":{**verified,**embedded},"embeddedPacks":embedded},separators=(",",":"))+"\n")
    out_allow.write_text(json.dumps({"schemaVersion":1,"allowUploads":False,"packs":verified,"embeddedPacks":embedded},separators=(",",":"))+"\n")
    print("Verified retained R2:",len(verified),sum(verified.values()),"embedded assets:",len(embedded),sum(embedded.values()),"max:",max(embedded.values()))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--index",type=Path,required=True);a.add_argument("--receipts",nargs="+",type=Path,required=True);a.add_argument("--previous-dir",type=Path,required=True);a.add_argument("--out-dir",type=Path,required=True);a.add_argument("--out-index",type=Path,required=True);a.add_argument("--out-allow",type=Path,required=True);x=a.parse_args()
    run(load(x.index),x.receipts,x.previous_dir,x.out_dir,x.out_index,x.out_allow)
