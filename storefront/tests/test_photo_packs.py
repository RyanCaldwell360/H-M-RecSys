import importlib.util, io, json, tempfile, unittest, zipfile, hashlib
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
prep=load("prep","scripts/prepare-photo-packs.py")
apply=load("apply","scripts/apply-photo-index.py")
uploader=load("uploader","scripts/upload-photo-packs.py")
class TestPhotoPrep(unittest.TestCase):
    def test_verified_exact_partition_legacy_and_pack_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);ids=[f"{i:010d}" for i in range(23)];legacy=d/"legacy";legacy.mkdir()
            for aid in ids[:20]:(legacy/(aid+".jpg")).write_bytes(b"test")
            shot={}; zpath=d/"hm-photo-000.zip"
            with zipfile.ZipFile(zpath,"w",compression=zipfile.ZIP_STORED) as z:
                for i,aid in enumerate([ids[0],ids[20]]):
                    b=io.BytesIO();Image.new("RGB",(80,100),(i*70,128,200)).save(b,"WEBP");data=b.getvalue()
                    z.writestr(aid+".webp",data);shot[aid]={"pack":zpath.name,"bytes":len(data),"sha256":prep.sha(data)}
            man={"source":prep.SOURCE,"sourceImages":3,"catalogArticles":len(ids),"converted":2,"recentWithPhotos":1,"missingImageIds":ids[1:20]+[ids[22]],"failures":{ids[21]:"synthetic failure"},"packs":[{"name":zpath.name,"count":2,"bytes":zpath.stat().st_size,"sha256":prep.file_sha(zpath)}],"items":shot}
            index,allowlist=prep.prepare(man,set(ids),d,d/"result")
            self.assertEqual(len(index["items"]),2)
            for aid,item in index["items"].items():
                data=(d/"result/bundles"/(item["bundle"]+".bin")).read_bytes();offset=item["offset"]
                self.assertEqual(data[offset:offset+18],prep.HEADER_MAGIC+aid.encode())
                self.assertEqual(prep.sha(data[offset+90:offset+90+item["bytes"]]),shot[aid]["sha256"])
            catalog={"scope":{"catalogSize":len(ids)},"products":[{"id":aid,**({"image":"/products/"+aid+".jpg"} if aid in ids[:20] else {})} for aid in ids]}
            with self.assertRaisesRegex(ValueError,"not every expected private pack"):apply.apply_index(json.loads(json.dumps(catalog)),index,{"schemaVersion":1,"site":uploader.SITE,"verifiedPacks":{}},allowlist,legacy)
            result=apply.apply_index(catalog,index,{"schemaVersion":1,"site":uploader.SITE,"verifiedPacks":index["packs"]},allowlist,legacy)
            self.assertEqual(result["scope"]["photos"],21);self.assertEqual(result["products"][0]["image"],"/products/"+ids[0]+".jpg");self.assertTrue(result["products"][20]["image"].endswith("/"+ids[20]+".webp"))
            self.assertNotIn("image",result["products"][21]);self.assertNotIn("image",result["products"][22])
            bad=json.loads(json.dumps(man));bad["items"][ids[20]]["sha256"]="f"*64
            with self.assertRaisesRegex(ValueError,"image checksum mismatch"):prep.prepare(bad,set(ids),d,d/"bad")
            bad=json.loads(json.dumps(man));bad["missingImageIds"].append(ids[0])
            with self.assertRaisesRegex(ValueError,"overlap"):prep.prepare(bad,set(ids),d,d/"bad2")
            bad=json.loads(json.dumps(man));bad["packs"][0]["sha256"]="f"*64
            with self.assertRaisesRegex(ValueError,"ZIP checksum mismatch"):prep.prepare(bad,set(ids),d,d/"bad3")
    def test_uploader_checks_private_gate_then_hosted_exact_bytes(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);aid="0000000001";image=b"synthetic bytes";pack=b"synthetic pack";key=prep.sha(pack);(d/(key+".bin")).write_bytes(pack)
            item={"bundle":key,"offset":0,"bytes":len(image),"sha256":prep.sha(image)};index={"schemaVersion":1,"packs":{key:len(pack)},"items":{aid:item}};allowlist={"schemaVersion":1,"allowUploads":True,"packs":index["packs"]};seen=[];state={"uploaded":False}
            def fake(opener,route,method,token=None,data=None,retries=2):
                seen.append((route,method,token is not None,data))
                if token is None:return 401,{},b""
                if route.startswith("/_hm/photo-pack/"):
                    if method=="PUT":
                        self.assertEqual(data,pack);state["uploaded"]=True;return 201,{},b""
                    return (200,{"X-HM-Pack-SHA256":key,"X-HM-Pack-Bytes":str(len(pack))},b"") if state["uploaded"] else (404,{},b"")
                return 200,{"Content-Type":"image/webp"},image
            with patch.object(uploader,"call",side_effect=fake):
                receipt=uploader.upload(index,allowlist,d,d/"receipt.json","synthetic token",opener=object())
            self.assertEqual(receipt["verifiedPacks"],index["packs"]);self.assertEqual([x[1] for x in seen[:4]],["HEAD","HEAD","GET","PUT"]);self.assertTrue(all(not x[2] for x in seen[:4]));self.assertEqual(seen[3][3],b"")
            with patch.object(uploader,"call",return_value=(200,{},b"")) as unsafe:
                with self.assertRaisesRegex(ValueError,"signed-out private"):uploader.upload(index,allowlist,d,d/"other-receipt.json","synthetic token",opener=object())
                self.assertEqual(unsafe.call_count,1)
    def test_rejects_invalid_dimensions_and_wrong_format(self):
        with self.assertRaisesRegex(ValueError,"not WebP"):prep.verify_webp(b"not an image")
        b=io.BytesIO();Image.new("RGB",(301,200)).save(b,"WEBP")
        with self.assertRaisesRegex(ValueError,"dimensions"):prep.verify_webp(b.getvalue())
if __name__=="__main__":unittest.main()
