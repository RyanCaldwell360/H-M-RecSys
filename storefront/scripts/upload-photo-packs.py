"""Owner-private native Sites service upload; token is read through hidden stdin only.
Requires confirmed owner-only deployment and actual generated data; no third-party hosts.
"""
import os
import argparse, getpass, hashlib, json, re, sys, time, urllib.error, urllib.request
from pathlib import Path

SITE=os.environ["HM_PRIVATE_SITE_ORIGIN"].rstrip("/")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None

def require(ok,msg):
    if not ok:raise ValueError(msg)

def atomic(path, obj):
    tmp=path.with_suffix(path.suffix+".tmp");tmp.write_text(json.dumps(obj,separators=(",",":"),sort_keys=True)+"\n");tmp.replace(path)

def file_sha(data):return hashlib.sha256(data).hexdigest()

def call(opener,route,method,token=None,data=None,retries=2):
    require(route.startswith("/_hm/photo") and not route.startswith("//"), "unsupported route")
    headers={}
    if token:headers["OAI-Sites-Authorization"]="Bearer "+token
    if data is not None:headers["Content-Type"]="application/octet-stream"
    for attempt in range(retries+1):
        try:
            with opener.open(urllib.request.Request(SITE+route,data=data,headers=headers,method=method),timeout=90) as res:
                return res.status,res.headers,res.read()
        except urllib.error.HTTPError as exc:
            status=exc.code
            if status in (429,500,502,503,504) and attempt<retries:
                wait=exc.headers.get("Retry-After")
                # Respect explicit long delays instead of silently retrying early.
                if wait and not wait.isdigit():raise RuntimeError(f"HTTP {status}: retry later")
                seconds=int(wait) if wait else 2**(attempt+1)
                if seconds>60:raise RuntimeError(f"HTTP {status}: retry after {seconds}s")
                time.sleep(seconds);continue
            return status,exc.headers,b""
        except (TimeoutError, urllib.error.URLError) as exc:
            if attempt==retries:raise RuntimeError("Private Site request failed; preserve verified receipt and retry later") from None
            time.sleep(2**(attempt+1))
    raise RuntimeError("unreachable")

def verify_head(response,key,size):
    status,headers,_=response
    return status==200 and headers.get("X-HM-Pack-SHA256")==key and headers.get("X-HM-Pack-Bytes")==str(size)

def photo_route(aid,item):
    return f"/_hm/photo/{item['bundle']}/{item['offset']}/{item['bytes']}/{aid}.webp"

def upload(index, allowlist, directory, receipt_path, token, max_new=None, opener=None):
    require(index["packs"]==allowlist["packs"] and allowlist["allowUploads"] is True and index["schemaVersion"]==1,"index must match staging allowlist")
    packs=index["packs"]; items=index["items"]; require(packs and items,"no photos to upload")
    samples={k:[] for k in packs}
    # Verify first/last item of every bundle after hosted upload.
    for aid,item in items.items():
        samples[item["bundle"]].append((aid,item))
    for key in samples:
        require(re.fullmatch(r"[a-f0-9]{64}",key) and samples[key],"invalid/empty bundle")
        samples[key].sort(key=lambda p:p[1]["offset"])
    if opener is None:opener=urllib.request.build_opener(NoRedirect())
    receipt={"schemaVersion":1,"site":SITE,"verifiedPacks":{}}
    if receipt_path.exists():
        prior=json.loads(receipt_path.read_text())
        require(prior.get("schemaVersion")==1 and prior.get("site")==SITE,"wrong receipt")
        require(all(packs.get(k)==v for k,v in prior["verifiedPacks"].items()),"prior receipt does not match index")
        receipt=prior
    # Fail closed before any authorized transfer.
    first_key=next(iter(packs)); first_aid, first_item=samples[first_key][0]
    pack_path=f"/_hm/photo-pack/{first_key}"; image_path=photo_route(first_aid,first_item)
    for path,method,data in ((pack_path,"HEAD",None),(image_path,"HEAD",None),(image_path,"GET",None),(pack_path,"PUT",b"")):
        status,_,_=call(opener,path,method,None,data,retries=0)
        require(status in (401,403),f"signed-out private access gate did not deny {method} ({status})")
    new=0
    for key,size in packs.items():
        if key not in receipt["verifiedPacks"] and max_new is not None and new>=max_new:break
        route="/_hm/photo-pack/"+key
        head=call(opener,route,"HEAD",token)
        was_valid=verify_head(head,key,size)
        if not was_valid:
            require(head[0]==404,f"unexpected pack HEAD {head[0]}; stop")
            path=directory/(key+".bin")
            require(path.is_file() and path.stat().st_size==size,"local bundle absent/wrong size")
            data=path.read_bytes();require(file_sha(data)==key,"local SHA mismatch")
            result=call(opener,route,"PUT",token,data)
            require(result[0] in (201,204),f"pack upload HTTP {result[0]}")
            require(verify_head(call(opener,route,"HEAD",token),key,size),"hosted pack SHA/size not confirmed")
        if key in receipt["verifiedPacks"] and was_valid:continue
        endpoints=[samples[key][0]]
        if len(samples[key])>1:endpoints.append(samples[key][-1])
        for aid,item in endpoints:
            status,headers,body=call(opener,photo_route(aid,item),"GET",token)
            require(status==200 and headers.get("Content-Type")=="image/webp" and len(body)==item["bytes"] and file_sha(body)==item["sha256"],"hosted range photo mismatch")
        receipt["verifiedPacks"][key]=size;atomic(receipt_path,receipt);new+=1
        print(f"Verified {len(receipt['verifiedPacks'])}/{len(packs)} private photo bundles",flush=True)
    print("Verified total bytes:",sum(receipt["verifiedPacks"].values()),"of",sum(packs.values()),flush=True)
    return receipt

def main():
    p=argparse.ArgumentParser();p.add_argument("--photo-index",required=True,type=Path);p.add_argument("--allowlist",required=True,type=Path);p.add_argument("--directory",required=True,type=Path);p.add_argument("--receipt",required=True,type=Path);p.add_argument("--max-new",type=int)
    a=p.parse_args();require(a.max_new is None or a.max_new>0,"max-new must be positive")
    print("Native Site service authorization token on stdin (hidden)",flush=True)
    token=getpass.getpass("") if sys.stdin.isatty() else sys.stdin.readline().strip()
    require(bool(token) and "\n" not in token,"missing token")
    try:upload(json.loads(a.photo_index.read_text()),json.loads(a.allowlist.read_text()),a.directory,a.receipt,token,a.max_new)
    finally:token=None

if __name__=="__main__":main()
