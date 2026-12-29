import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
const name='department-navigation-e93613751912e866-d7fcbcf6079d.json.gz';
const compressed=fs.readFileSync(new URL('../public/data/shop-bits/'+name,import.meta.url));
const raw=gunzipSync(compressed);
let stamp=0;
const module=()=>import('../app/shop/static-navigation.ts?test='+stamp++);
test('pinned gzip asset reads exact counts, aliases, saved scope and caches one fetch',async()=>{
 let requests=0;globalThis.fetch=async url=>{requests++;assert.ok(url.endsWith(name));return new Response(compressed)};
 const {loadStaticDepartmentNavigation:load}=await module();
 assert.equal((await load('Women','active')).total,8173);
 assert.equal((await load('Kids','assortment=observed')).assortment,'active');
 assert.equal((await load('Women','saved=1')).total,20373);
 assert.equal((await load('Women','assortment=pictured')).total,20303);
 assert.equal((await load('Men','?q=black&assortment=archive')).total,4429);
 assert.equal(requests,1);
 await assert.rejects(load('Unknown','active'),/Unknown department/);
});
test('already decompressed HTTP representation validates the same raw content hash',async()=>{
 globalThis.fetch=async()=>new Response(raw);
 const {loadStaticDepartmentNavigation:load}=await module();
 assert.equal((await load('Sport','active')).total,461);
});
test('tampered payload is rejected and failed cache retries',async()=>{
 let requests=0;globalThis.fetch=async()=>{requests++;return new Response(requests===1?Buffer.from(raw.toString().replace('"total":8173','"total":8172')):compressed)};
 const {loadStaticDepartmentNavigation:load}=await module();
 await assert.rejects(load('Women','active'),/digest mismatch/);
 assert.equal((await load('Women','active')).total,8173);assert.equal(requests,2);
});
test('aborted request rejects immediately, immutable asset can warm shared cache without stale return',async()=>{
 let resolve,requests=0;
 globalThis.fetch=()=>{requests++;return new Promise(r=>{resolve=r})};
 const {loadStaticDepartmentNavigation:load}=await module();const c=new AbortController();
 const pending=load('Women','active',c.signal);c.abort();
 await assert.rejects(pending,{name:'AbortError'});
 const live=load('Men','archive');resolve(new Response(compressed));
 assert.equal((await live).total,4429);assert.equal(requests,1);
 const stopped=new AbortController();stopped.abort();await assert.rejects(load('Sport','active',stopped.signal),{name:'AbortError'});
});

test('release pin matches exact compressed source and engine file hashes; no catalog drift is silent',async()=>{
 const {createHash}=await import('node:crypto');
 const sha=b=>createHash('sha256').update(b).digest('hex');
 const data=JSON.parse(raw.toString('utf8'));
 for(const [file,hash] of Object.entries(data.sourceHashes))assert.equal(sha(fs.readFileSync(new URL('../public/data/shop-bits/'+file,import.meta.url))),hash,file);
 const pinnedEngine={"bitset-search.ts":"fed855b9100b5dff3be5428e6e6274d28c0065ca0acc8943d93fe80f8f788040","model.ts":"aad64cb00d56f08dd0f5dd707fb4153115ced25487401b5badb52b1824a2e0df","navigation.ts":"5c22f298fbbeb4702f9c52cd31848cccaa0dc3ad343aef61afc47b210723dd2d","navigation-config.ts":"2c33de91db2f83f626b69d2f28e17a6838f289844273bd050c42ca2f2616f7e9","query-intent.ts":"2dabb566da8514b68a343c4ef98f4f691bedc3899b6898576622e4330778910e","title-shards.ts":"6e6912cc5463685931ee4966e80ff1940b99ad18a3a31a6ed676cf2ba35f97cc","title-overlay-data.ts":"948c229fb3430055be89e2162f6264d5e2b369c23197709cd21af7726828faaf","shard-key.ts":"f4d499d50ca3aae0b02ceea9acdad4673cea1776adade22035cdeb85ddb2f986"};
 for(const [file,hash] of Object.entries(pinnedEngine))assert.equal(sha(fs.readFileSync(new URL('../app/shop/'+file,import.meta.url))),hash,file);
 assert.equal(sha(raw),'32df1f309575d9a4b1955b038c3c0b0f2ac1484aaf5b347edeeccce20d09ff8c');
 assert.equal(sha(compressed),'c0d7f5e2b91d317a6ddc2d30940076fd3bfb2a3542f9f662d0747a9640ba7a01');
});
test('missing crypto digest support and oversized asset fail closed for fallback',async()=>{
 const descriptor=Object.getOwnPropertyDescriptor(globalThis,'crypto');
 try{Object.defineProperty(globalThis,'crypto',{value:undefined,configurable:true});globalThis.fetch=async()=>new Response(compressed);
 const {loadStaticDepartmentNavigation:load}=await module();await assert.rejects(load('Women','active'),/digest validation unavailable/)}
 finally{if(descriptor)Object.defineProperty(globalThis,'crypto',descriptor);else delete globalThis.crypto}
 globalThis.fetch=async()=>new Response(Buffer.alloc(512*1024+1));const {loadStaticDepartmentNavigation:oversized}=await module();
 await assert.rejects(oversized('Women','active'),/size bound/);
});

test('actual header uses preferred static then worker fallback and validates department plus canonical scope',()=>{
 const source=fs.readFileSync(new URL('../app/components/store-header.tsx',import.meta.url),'utf8');
 assert.match(source,/navigationWithFallback\(signal,\s*s=>loadStaticDepartmentNavigation\(menu,queryScope,s\),\s*s=>loader\.current\?/);
 assert.match(source,/d\.department===menu&&!!megaMenuResolvedScope\(context,d\)/);
 assert.match(source,/interaction\.current===menu&&queryScopeRef\.current===queryScope/);
});
