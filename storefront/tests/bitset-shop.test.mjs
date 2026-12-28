import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir,stat} from 'node:fs/promises';
import {gunzipSync} from 'node:zlib';
import {createBitSearch} from '../app/shop/bitset-search.ts';
import {createIndex,evaluate,blankFilters,serializeFilters} from '../app/shop/model.ts';
const root=new URL('../public/data/shop-bits/',import.meta.url);
let bytes=0,requests=0;
const load=async n=>{const raw=await readFile(new URL(n+'.gz',root));bytes+=raw.length;requests++;const b=gunzipSync(raw);return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)};
const engine=createBitSearch(load);
test('bitset index payload budget, metadata, cold/warm response',async()=>{
 const files=await readdir(root);assert.ok(files.length<10000);
 const sizes=await Promise.all(files.map(f=>stat(new URL(f,root))));assert.ok(sizes.every(s=>s.size<1024*1024));assert.ok(sizes.reduce((a,b)=>a+b.size,0)<25*1024*1024);
 const m=await engine.meta();assert.ok(m.scope.products>=100517);assert.equal(m.scope.catalogSize,105542);assert.ok(m.scope.photos>=20&&m.scope.photos<=m.scope.catalogSize);
 const shortcut=JSON.parse(gunzipSync(await readFile(new URL("photos.json.gz",root))).toString("utf8"));assert.equal(Object.keys(shortcut).length,20);assert.ok(Object.values(shortcut).every(p=>p.image==="/products/"+p.id+".jpg"));
 const t=performance.now(),r=await engine.search('');assert.equal(r.total,m.assortment?.status==='complete'?(m.productScope?.active??m.assortment.observedArticleCount):(m.productScope?.archive??m.scope.products));assert.equal(r.results.length,Math.min(36,r.total));if(m.assortment?.status!=='complete')assert.ok(r.results.slice(0,Math.min(36,m.scope.photos)).every(p=>p.image));assert.ok(bytes<1024*1024);console.log('cold initial',{ms:Math.round(performance.now()-t),bytes,requests});
 const pre=bytes,pt=performance.now();const repeat=await engine.search('');assert.deepEqual(repeat,r);assert.equal(bytes,pre);console.log('warm initial',{ms:Math.round(performance.now()-pt),extraBytes:bytes-pre});const archive=await engine.search('assortment=archive');assert.equal(archive.total,m.productScope?.archive??m.scope.products);
});
test('preserves exact search, ranking, full counts, photo and observed scope, pagination, saved and item',async()=>{
 const products=[];for(const name of (await readdir(root)).filter(x=>x.startsWith('products-'))){products.push(...JSON.parse(gunzipSync(await readFile(new URL(name,root))).toString('utf8')))}
 const data={...await engine.meta(),products};
 const index=createIndex(data);
 for(const f of [blankFilters(),{...blankFilters(),q:'black high-waist jeans'},{...blankFilters(),q:'linen trousers'},{...blankFilters(),category:'fresh_tops',values:{department:['Women'],material:['cotton','wool']}},{...blankFilters(),sort:'name',assortment:'pictured'},{...blankFilters(),assortment:'observed'},{...blankFilters(),assortment:'active'},{...blankFilters(),category:'__uncategorized'}]){
  const a=evaluate(index,f),b=await engine.search(serializeFilters(f));assert.deepEqual(b.results.map(({displayLabel,...source})=>source),a.results.slice(0,36));assert.equal(b.total,a.results.length);assert.equal(b.categoryTotal,a.categoryTotal);assert.deepEqual(b.categoryCounts,a.categoryCounts);assert.deepEqual(b.facetCounts,a.facetCounts);assert.deepEqual(b.facetKnown,a.facetKnown);assert.equal(b.reviewed,a.reviewed);
 }
 const first=await engine.search(''),second=await engine.search('',36);assert.equal(new Set([...first.results,...second.results].map(p=>p.productCode??p.id)).size,72);
 const p=first.results[0];assert.deepEqual(await engine.item(p.id),p);
 const saved=await engine.search('',0,[p.id]);assert.equal(saved.total,1);assert.deepEqual(saved.results,[p]);
 assert.deepEqual(await engine.search('q=linen+pants'),await engine.search('q=linen+trousers'));
 assert.deepEqual((await engine.variants(p.id,'')).find(v=>v.id===p.id),p);
});
test('compiled browser module processes message protocol and fetches static compressed assets only',async()=>{
 const events=[];globalThis.self={postMessage:r=>events.push(r)};
 const original=globalThis.fetch;globalThis.fetch=async path=>{assert.ok(String(path).startsWith('/data/shop-bits/'));return new Response(await readFile(new URL(String(path).split('/').at(-1),root)))};
 try{
  await import('../public/data/shop-bits/worker.js?test='+Date.now());
  await globalThis.self.onmessage({data:{id:1,action:'meta'}});
  assert.equal(events[0].id,1);assert.ok(events[0].result.scope.products>=100517);
  await globalThis.self.onmessage({data:{id:2,action:'search',query:'q=linen+trousers',offset:0}});
  assert.equal(events[1].id,2);assert.ok(events[1].result.total>0);assert.ok(events[1].result.results.length<=36);
  await globalThis.self.onmessage({data:{id:3,action:'item',article:events[1].result.results[0].id}});
  assert.equal(events[2].result.id,events[1].result.results[0].id);
 }finally{globalThis.fetch=original;delete globalThis.self}
});
test('compiled worker supports browsers without native gzip DecompressionStream',async()=>{
 const events=[],originalFetch=globalThis.fetch,originalDecompression=globalThis.DecompressionStream;globalThis.self={postMessage:r=>events.push(r)};globalThis.DecompressionStream=undefined;
 globalThis.fetch=async p=>new Response(await readFile(new URL(String(p).split('/').at(-1),root)));
 try{
  await import('../public/data/shop-bits/worker.js?fallback='+Date.now());
  await globalThis.self.onmessage({data:{id:9,action:'search',query:'assortment=pictured'}});
  assert.equal(events[0].id,9);assert.equal(events[0].result.total,((await engine.meta()).productScope?.pictured??(await engine.meta()).scope.photos));assert.ok(events[0].result.results.every(p=>p.image));
 }finally{globalThis.fetch=originalFetch;globalThis.DecompressionStream=originalDecompression;delete globalThis.self}
});
test('client request IDs ignore canceled stale queries and fall back to static browser computation without Worker',async()=>{
 const {openSearchWorker}=await import('../app/shop/worker-client.ts');
 const previous=globalThis.Worker,previousFetch=globalThis.fetch;
 class MockWorker{constructor(){globalThis.mockWorker=this}postMessage(x){this.last=x}terminate(){}}
 globalThis.Worker=MockWorker;
 const client=openSearchWorker(),abort=new AbortController();
 try{
  const old=client.call('search',{query:'q=old'},abort.signal);const oldId=mockWorker.last.id;
  abort.abort();await assert.rejects(old,/cancel/);
  const newer=client.call('search',{query:'q=new'});const newId=mockWorker.last.id;
  mockWorker.onmessage({data:{id:oldId,result:'stale'}});mockWorker.onmessage({data:{id:newId,result:'current'}});
  assert.equal(await newer,'current');
 }finally{client.close()}
 globalThis.Worker=undefined;globalThis.fetch=async p=>new Response(await readFile(new URL(String(p).split('/').at(-1),root)));
 const fallback=openSearchWorker();
 try{const r=await fallback.call('search',{query:'assortment=pictured'});assert.equal(r.total,((await engine.meta()).productScope?.pictured??(await engine.meta()).scope.photos))}
 finally{fallback.close();globalThis.Worker=previous;globalThis.fetch=previousFetch;delete globalThis.mockWorker}
});
test('static asset decoder tolerates HTTP auto-decoded gzip content',async()=>{
 const {staticLoad}=await import('../app/shop/bitset-search.ts');const prev=globalThis.fetch;const raw=gunzipSync(await readFile(new URL('meta.json.gz',root)));
 globalThis.fetch=async (p,init)=>{assert.equal(init.credentials,'same-origin');assert.equal(p,'/data/shop-bits/meta.json.gz');return new Response(raw)};
 try{assert.equal(JSON.parse(new TextDecoder().decode(await staticLoad('meta.json'))).scope.products,(await engine.meta()).scope.products)}finally{globalThis.fetch=prev}
});
