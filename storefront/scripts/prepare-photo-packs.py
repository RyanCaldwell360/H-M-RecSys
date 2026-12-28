"""Verify the official private export and create bounded, content-addressed R2 bundles.
No customer rows, external fetches, source ZIPs, or bundle bytes enter the Site repository.
"""
import argparse, gzip, hashlib, io, json, re, zipfile
from pathlib import Path
from PIL import Image

SOURCE = "Official Kaggle H&M competition images/"
ID_RE = re.compile(r"[0-9]{10}\Z")
SHA_RE = re.compile(r"[a-f0-9]{64}\Z")
PACK_RE = re.compile(r"hm-photo-[0-9]{3}\.zip\Z")
HEADER_MAGIC = b"HMIMG1!!"
HEADER_SIZE = len(HEADER_MAGIC) + 10 + 8 + 64
MAX_IMAGE = 1024 * 1024
MAX_BUNDLE = 4 * 1024 * 1024

def require(ok, msg):
    if not ok: raise ValueError(msg)

def unique_dict(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, f"duplicate JSON key: {k}")
        result[k] = v
    return result

def load_json(path):
    path = Path(path)
    with (gzip.open(path, "rt", encoding="utf-8") if path.suffix == ".gz" else path.open(encoding="utf-8")) as f:
        return json.load(f, object_pairs_hook=unique_dict)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def file_sha(path):
    with path.open("rb") as f: return hashlib.file_digest(f, "sha256").hexdigest()

def valid_id(s): return isinstance(s, str) and ID_RE.fullmatch(s) is not None

def valid_sha(s): return isinstance(s, str) and SHA_RE.fullmatch(s) is not None

def nat(n): return type(n) is int and n >= 0

def json_atomic(path, content):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(content, separators=(",",":"), sort_keys=True) + "\n")
    tmp.replace(path)

def verify_manifest(manifest, catalog_ids):
    require(manifest.get("source") == SOURCE, "unexpected source provenance")
    items, failures, missing = manifest["items"], manifest["failures"], manifest["missingImageIds"]
    require(isinstance(items, dict) and isinstance(failures, dict) and isinstance(missing, list), "invalid manifest groups")
    require(len(missing) == len(set(missing)), "duplicate missing IDs")
    sets = [set(items), set(failures), set(missing)]
    require(all(valid_id(i) for s in sets for i in s), "invalid article ID")
    require(not any(sets[i] & sets[j] for i in range(3) for j in range(i)), "overlap in source/missing/failure IDs")
    require(set.union(*sets) == catalog_ids, "manifest does not partition exact catalog IDs")
    require(manifest["catalogArticles"] == len(catalog_ids), "catalog count mismatch")
    require(manifest["sourceImages"] == len(items)+len(failures), "source image count mismatch")
    require(manifest["converted"] == len(items), "converted count mismatch")
    require(nat(manifest["recentWithPhotos"]) and manifest["recentWithPhotos"] <= len(items), "invalid recent count")
    packs = {}
    for pack in manifest["packs"]:
        name = pack["name"]
        require(isinstance(name, str) and PACK_RE.fullmatch(name) and name not in packs, "unsafe or duplicate ZIP name")
        require(nat(pack["count"]) and 0 <= pack["count"] <= 3500 and nat(pack["bytes"]) and pack["bytes"]>=22 and valid_sha(pack["sha256"]), "invalid ZIP manifest")
        packs[name] = pack
    expected = {p: set() for p in packs}
    for article, info in items.items():
        require(info["pack"] in packs, "unknown ZIP for article")
        require(nat(info["bytes"]) and 0 < info["bytes"] <= MAX_IMAGE and valid_sha(info["sha256"]), "invalid image metadata")
        expected[info["pack"]].add(article)
    require(all(len(expected[p]) == v["count"] for p,v in packs.items()), "ZIP count mismatch")
    return packs, expected

def verify_webp(data):
    require(len(data)>20 and data[:4]==b"RIFF" and data[8:12]==b"WEBP", "image is not WebP")
    with Image.open(io.BytesIO(data)) as im:
        require(im.format=="WEBP" and 0<im.width<=300 and 0<im.height<=400 and getattr(im,"n_frames",1)==1, "image dimensions/format invalid")
        im.load()

def prepare(manifest, catalog_ids, zip_dir, out):
    packs, expected = verify_manifest(manifest, catalog_ids)
    # Process one official ZIP at a time; peak bundle bytes bounded by MAX_BUNDLE.
    out=Path(out); out.mkdir(parents=True, exist_ok=True); bundle_dir=out/"bundles"; bundle_dir.mkdir(exist_ok=True)
    result, bundle_sizes, buf, entries = {}, {}, bytearray(), []
    def flush():
        nonlocal buf, entries
        if not entries: return
        digest=sha(buf); size=len(buf); bpath=bundle_dir/(digest+".bin")
        if bpath.exists():
            require(bpath.stat().st_size==size and file_sha(bpath)==digest, "existing bundle differs")
        else:
            tmp=bpath.with_suffix(".tmp"); tmp.write_bytes(buf); tmp.replace(bpath)
        require(digest not in bundle_sizes, "duplicate content-addressed bundle")
        bundle_sizes[digest]=size
        for aid, offset, length, image_sha in entries:
            result[aid]={"bundle":digest,"offset":offset,"bytes":length,"sha256":image_sha}
        buf=bytearray(); entries=[]
    for name, info in packs.items():
        path=Path(zip_dir)/name
        require(path.is_file(), f"missing ZIP: {name}")
        require(path.stat().st_size==info["bytes"] and file_sha(path)==info["sha256"], f"ZIP checksum mismatch {name}")
        with zipfile.ZipFile(path) as z:
            seen=set()
            for member in z.infolist():
                m=re.fullmatch(r"([0-9]{10})\.webp",member.filename)
                require(m is not None and not member.is_dir() and not (member.flag_bits&1), "unsafe ZIP member")
                aid=m.group(1); require(aid in expected[name] and aid not in seen, "unknown or duplicate image member")
                seen.add(aid); expected_image=manifest["items"][aid]
                require(member.file_size==expected_image["bytes"] and member.file_size<=MAX_IMAGE, "image byte count mismatch")
                data=z.read(member); digest=sha(data)
                require(digest==expected_image["sha256"], "image checksum mismatch")
                verify_webp(data)
                header=HEADER_MAGIC+aid.encode("ascii")+f"{len(data):08d}".encode("ascii")+digest.encode("ascii")
                require(len(header)==HEADER_SIZE, "bad record header")
                if len(buf)+len(header)+len(data)>MAX_BUNDLE: flush()
                entries.append((aid,len(buf),len(data),digest)); buf.extend(header); buf.extend(data)
            require(seen==expected[name], f"missing image in {name}")
        print(f"Verified {name}: {len(seen)} source images",flush=True)
    flush()
    require(set(result)==set(manifest["items"]), "prepared photo ID mismatch")
    allowlist={"schemaVersion":1,"allowUploads":True,"packs":bundle_sizes}
    index={"schemaVersion":1,"source":SOURCE,"catalogArticles":len(catalog_ids),"sourceImages":manifest["sourceImages"],"converted":len(result),"recentWithPhotos":manifest["recentWithPhotos"],"missingImageIds":manifest["missingImageIds"],"failures":manifest["failures"],"packs":bundle_sizes,"items":result}
    json_atomic(out/"photo-index.json",index);json_atomic(out/"photo-packs.generated.json",allowlist)
    print(f"Prepared {len(result)} exact images in {len(bundle_sizes)} bundles, {sum(bundle_sizes.values())} bytes; failures={len(manifest['failures'])}",flush=True)
    return index,allowlist

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--manifest",required=True,type=Path);p.add_argument("--catalog-ids",required=True,type=Path)
    p.add_argument("--zip-dir",required=True,type=Path);p.add_argument("--out",required=True,type=Path);p.add_argument("--recency",type=Path)
    a=p.parse_args();manifest=load_json(a.manifest); id_list=load_json(a.catalog_ids)
    require(isinstance(id_list,list) and len(id_list)==len(set(id_list))==105542 and all(valid_id(i) for i in id_list),"expected exact full canonical catalog ID list")
    require(manifest.get("sourceImages")==105100,"official source expected 105,100 photos")
    if a.recency:
        recent=load_json(a.recency)
        require(recent.get("source")=="Official Kaggle H&M competition transactions_train.csv" and recent.get("activeCount")==len(recent.get("items",{})),"invalid recency source")
        require(set(recent["items"])<=set(id_list) and len(set(recent["items"])&set(manifest["items"]))==manifest["recentWithPhotos"],"recent assortment/photo overlap mismatch")
    prepare(manifest,set(id_list),a.zip_dir,a.out)

if __name__=="__main__": main()
