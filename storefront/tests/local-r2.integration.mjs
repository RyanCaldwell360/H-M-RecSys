/** Explicit local Cloudflare R2 emulator check; no external host or real photos. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {build} from 'esbuild';
import {Miniflare} from 'miniflare';
const hash=x=>createHash('sha256').update(x).digest('hex');
const aid='0000000001';
const bytes=Buffer.concat([Buffer.from('RIFF0000WEBP'),Buffer.alloc(24,7)]);
const data=Buffer.concat([Buffer.from('HMIMG1!!'+aid+String(bytes.length).padStart(8,'0')+hash(bytes)),bytes]);
const digest=hash(data);
const allowlist={schemaVersion:1,allowUploads:true,packs:{[digest]:data.length}};
const packed=await build({stdin:{contents:`import {photoPackRoute} from './worker/photo-packs.ts';export default {async fetch(req,env){return (await photoPackRoute(req,env,${JSON.stringify(allowlist)}))||new Response('missing',{status:404})}}`,resolveDir:process.cwd()},bundle:true,write:false,format:'esm',target:'es2022',platform:'browser'});
const mf=new Miniflare({modules:true,script:packed.outputFiles[0].text,r2Buckets:['BUCKET'],compatibilityDate:'2026-05-15'});
try{
 const prefix='http://localhost',pack=prefix+'/_hm/photo-pack/'+digest;
 const put=await mf.dispatchFetch(pack,{method:'PUT',headers:{'Content-Type':'application/octet-stream'},body:data});
 assert.equal(put.status,201,await put.text());
 const head=await mf.dispatchFetch(pack,{method:'HEAD'});assert.equal(head.status,200);assert.equal(head.headers.get('X-HM-Pack-SHA256'),digest);
 const image=prefix+'/_hm/photo/'+digest+'/0/'+bytes.length+'/'+aid+'.webp';
 const get=await mf.dispatchFetch(image);assert.equal(get.status,200);assert.deepEqual(Buffer.from(await get.arrayBuffer()),bytes);
 assert.equal((await mf.dispatchFetch(image.replace(aid+'.webp','0000000002.webp'))).status,404);
 console.log('Local Cloudflare R2 emulator confirms exact ranged photo, upload and metadata contract');
}finally{await mf.dispose()}
