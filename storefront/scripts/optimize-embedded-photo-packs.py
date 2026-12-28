"""Native publication size remedy: source-verified 200x267 WebP thumbnails.
Original Kaggle-derived exact WebPs retained in private checkpoints. No network.
"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from PIL import Image
import os
import argparse,io,hashlib,json,collections
MAX=96*1024; HDR=90; SITE=os.environ["HM_PRIVATE_SITE_ORIGIN"].rstrip("/")
def sha(x):return hashlib.sha256(x).hexdigest()
def work(task):
    key,entries,source_dir,output_dir,width,height,quality=task
    src=(source_dir/(key+".bin")).read_bytes();assert sha(src)==key
    pending=[];data=bytearray();out={};packs={}
    def flush():
        nonlocal pending,data
        if not pending:return
        raw=bytes(data);digest=sha(raw);assert len(raw)<=MAX and digest not in packs
        path=output_dir/(digest+".bin");assert not path.exists()
        path.write_bytes(raw);packs[digest]=len(raw)
        for aid,item,offset in pending:out[aid]={**item,"bundle":digest,"offset":offset}
        pending=[];data=bytearray()
    for aid,item in entries:
        offset=item["offset"]; count=item["bytes"]
        h=src[offset:offset+HDR]; source=src[offset+HDR:offset+HDR+count]
        assert h==("HMIMG1!!"+aid+str(count).zfill(8)+item["sha256"]).encode() and sha(source)==item["sha256"]
        with Image.open(io.BytesIO(source)) as im:
            assert im.format=="WEBP"; im.load(); im.thumbnail((width,height),Image.Resampling.LANCZOS)
            box=im.size; o=io.BytesIO();im.save(o,format="WEBP",quality=quality,method=4); b=o.getvalue()
        digest=sha(b)
        with Image.open(io.BytesIO(b)) as out_im:
            assert out_im.format=="WEBP" and out_im.size==box
            out_im.verify()
        record=("HMIMG1!!"+aid+str(len(b)).zfill(8)+digest).encode()+b
        assert len(record)<=MAX
        if len(data)+len(record)>MAX:flush()
        pending.append((aid,{"bytes":len(b),"sha256":digest,"sourceSha256":item["sha256"],"width":box[0],"height":box[1]},len(data)));data.extend(record)
    flush();return key,out,packs
def main(a):
    index=json.loads(a.index.read_text()); receipt=json.loads(a.receipt.read_text())
    verified=receipt["verifiedPacks"];assert receipt["site"]==SITE and len(verified)==28
    assert all(index["packs"].get(k)==v for k,v in verified.items())
    output=a.out_dir;output.mkdir(parents=True,exist_ok=True);assert not list(output.iterdir())
    groups=collections.defaultdict(list);final={}
    for aid,item in index["items"].items():
        if item["bundle"] in verified: final[aid]=item
        else:groups[item["bundle"]].append((aid,item))
    original_count=len(final);packs={};done=0
    tasks=[(k,sorted(g,key=lambda x:x[1]["offset"]),a.source_dir,output,a.width,a.height,a.quality) for k,g in groups.items()]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        fs=[pool.submit(work,t) for t in tasks]
        for f in as_completed(fs):
            k,items,pk=f.result();assert not set(final)&set(items) and not set(pk)&set(packs) and not set(pk)&set(verified)
            final.update(items);packs.update(pk);done+=1
            if done%5==0 or done==len(tasks): print("Optimized source packs",done,"/",len(tasks),"; exact products",len(final),flush=True)
    assert set(final)==set(index["items"]) and len(final)==105100
    for id,item in final.items():
        assert item.get("sourceSha256",item["sha256"])==index["items"][id]["sha256"]
    assert original_count==20933
    a.out_index.write_text(json.dumps({**index,"items":final,"packs":{**verified,**packs},"embeddedPacks":packs,"derivativePolicy":{"maxWidth":a.width,"maxHeight":a.height,"quality":a.quality,"sourceImagesRetained":True}},separators=(",",":"))+"\n")
    a.out_allow.write_text(json.dumps({"schemaVersion":1,"allowUploads":False,"packs":verified,"embeddedPacks":packs},separators=(",",":"))+"\n")
    print("All",len(final),"exact article photos; native media",len(packs),"assets,",sum(packs.values()),"bytes; high-res originals retained for",original_count,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--index",required=True,type=Path);p.add_argument("--receipt",required=True,type=Path);p.add_argument("--source-dir",required=True,type=Path);p.add_argument("--out-dir",required=True,type=Path);p.add_argument("--out-index",required=True,type=Path);p.add_argument("--out-allow",required=True,type=Path);p.add_argument("--width",type=int,default=200);p.add_argument("--height",type=int,default=267);p.add_argument("--quality",type=int,default=65);p.add_argument("--workers",type=int,default=8);main(p.parse_args())
