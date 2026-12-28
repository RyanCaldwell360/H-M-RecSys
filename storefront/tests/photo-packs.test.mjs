import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {photoPackRoute} from '../worker/photo-packs.ts';
const hash=x=>createHash('sha256').update(x).digest('hex');
const id='0000000001',id2='0000000002';
// Test only: valid magic and byte shape; Python verifier independently decodes real WebP.
const pic=Buffer.concat([Buffer.from('RIFF0000WEBP'),Buffer.alloc(16,2)]);
const photo2=Buffer.concat([Buffer.from('RIFF0000WEBP'),Buffer.alloc(20,3)]);
const record=(id,b)=>Buffer.concat([Buffer.from('HMIMG1!!'+id+String(b.length).padStart(8,'0')+hash(b)),b]);
const r1=record(id,pic),r2=record(id2,photo2),bundle=Buffer.concat([r1,r2]),key=hash(bundle),size=bundle.length;
const allowlist={schemaVersion:1,allowUploads:true,packs:{[key]:size}};
class Bucket {
 constructor(){this.objects=new Map();this.puts=0;this.gets=0}
 async head(k){const x=this.objects.get(k);return x?{size:x.data.length,customMetadata:x.customMetadata}:null}
 async put(k,b,opts){this.puts++;this.objects.set(k,{data:Buffer.from(b),customMetadata:opts.customMetadata})}
 async get(k,{range}){this.gets++;const x=this.objects.get(k);if(!x)return null;const b=x.data.subarray(range.offset,range.offset+range.length);return {size:x.data.length,customMetadata:x.customMetadata,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)}}
}
const req=(path,method='GET',data)=>new Request('https://private.test'+path,{method,...(data?{body:data,headers:{'Content-Type':'application/octet-stream'}}:{})});
const pp='/_hm/photo-pack/'+key,path=(off,len,aid)=>'/_hm/photo/'+key+'/'+off+'/'+len+'/'+aid+'.webp';
test('exact upload allowlist, digest, immutable and bounded body',async()=>{
 const BUCKET=new Bucket(),env={BUCKET};
 assert.equal((await photoPackRoute(req('/shop'),env,allowlist)),null);
 assert.equal((await photoPackRoute(req(pp,'HEAD'),env,allowlist)).status,404);
 assert.equal((await photoPackRoute(req(pp,'PUT',Buffer.alloc(size)),env,allowlist)).status,400);
 assert.equal((await photoPackRoute(req(pp,'PUT',Buffer.alloc(size+1)),env,allowlist)).status,400);
 assert.equal((await photoPackRoute(req(pp,'PUT',bundle),env,allowlist)).status,201);
 const head=await photoPackRoute(req(pp,'HEAD'),env,allowlist);
 assert.equal(head.headers.get('X-HM-Pack-SHA256'),key);assert.equal(head.headers.get('X-HM-Pack-Bytes'),String(size));
 assert.equal((await photoPackRoute(req(pp,'PUT',Buffer.alloc(size)),env,allowlist)).status,400);
 assert.equal((await photoPackRoute(req(pp,'PUT',bundle),env,allowlist)).status,204);assert.equal(BUCKET.puts,1);
 assert.equal((await photoPackRoute(req(pp,'PUT',bundle),env,{...allowlist,allowUploads:false})).status,405);
 assert.equal((await photoPackRoute(req(pp,'GET'),env,allowlist)).status,405);
 assert.equal((await photoPackRoute(req('/_hm/photo-pack/'+'f'.repeat(64),'PUT',bundle),env,allowlist)).status,404);
});
test('actual image route returns exact byte range, rejects wrong ID/offset/length and does not expose arbitrary ranges',async()=>{
 const BUCKET=new Bucket(),env={BUCKET};await photoPackRoute(req(pp,'PUT',bundle),env,allowlist);
 for(const [offset,bytes,aid] of [[0,pic,id],[r1.length,photo2,id2]]){
  const r=await photoPackRoute(req(path(offset,bytes.length,aid)),env,allowlist);
  assert.equal(r.status,200);assert.equal(r.headers.get('Content-Type'),'image/webp');assert.equal(r.headers.get('Cache-Control'),'private, no-store');assert.equal(r.headers.get('Cross-Origin-Resource-Policy'),'same-origin');assert.deepEqual(Buffer.from(await r.arrayBuffer()),bytes);
 }
 for(const p of [path(0,pic.length,id2),path(1,pic.length,id),path(0,pic.length-1,id),path(0,size,id),path(r1.length,photo2.length,id),path(0,pic.length,'9999999999'),path(0,9999999,id),path(0,pic.length,id)+'/extra']){
  assert.equal((await photoPackRoute(req(p),env,allowlist)).status,404,p)
 }
 const head=await photoPackRoute(req(path(0,pic.length,id),'HEAD'),env,allowlist);assert.equal(head.status,200);assert.equal(head.headers.get('Content-Length'),String(pic.length));assert.equal((await head.arrayBuffer()).byteLength,0);
 const obj=BUCKET.objects.values().next().value;obj.data[90+15]^=1;
 assert.equal((await photoPackRoute(req(path(0,pic.length,id)),env,allowlist)).status,404);
});
test('native static asset packs use bounded exact content and preserve article evidence',async()=>{
 const manifest={schemaVersion:1,allowUploads:false,packs:{},embeddedPacks:{[key]:size}};
 let calls=0;
 const env={ASSETS:{fetch:async(req)=>{calls++;assert.equal(new URL(req.url).pathname,'/_hm/embedded/'+key+'.bin');return new Response(bundle,{headers:{'Content-Length':String(size)}})}}};
 let res=await photoPackRoute(req(path(r1.length,photo2.length,id2)),env,manifest);
 assert.equal(res.status,200);assert.deepEqual(Buffer.from(await res.arrayBuffer()),photo2);
 assert.equal((await photoPackRoute(req(path(0,pic.length,id2)),env,manifest)).status,404);
 assert.equal(calls,2);
 const corrupt={ASSETS:{fetch:async()=>new Response(Buffer.alloc(size))}};
 assert.equal((await photoPackRoute(req(path(0,pic.length,id)),corrupt,manifest)).status,404);
});
