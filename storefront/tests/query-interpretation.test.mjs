import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {gunzipSync} from 'node:zlib';
import {createBitSearch} from '../app/shop/bitset-search.ts';
import {interpretQuery,normalizeShopQuery,completionCandidates,intentMatches} from '../app/shop/query-intent.ts';
import {blankFilters,parseFilters,serializeFilters,createIndex} from '../app/shop/model.ts';
const base=new URL('../public/data/shop-bits/',import.meta.url);
let files=[],bytes=0;
const load=async name=>{const b=await readFile(new URL(name+'.gz',base));files.push(name);bytes+=b.length;const x=gunzipSync(b);return x.buffer.slice(x.byteOffset,x.byteOffset+x.byteLength)};
const engine=createBitSearch(load);
const filters=q=>new URLSearchParams({q,assortment:'active'}).toString();
test('conservative parser handles audience possessives and safe swimsuit synonyms, leaves qualified and unknown terms',()=>{
 assert.equal(normalizeShopQuery("WOMEN’S red dress").normalized,'women red dress');
 assert.equal(normalizeShopQuery('mens t-shirts').normalized,'men t-shirts');
 assert.equal(normalizeShopQuery('bathing suits').normalized,'swimsuit');
 assert.equal(normalizeShopQuery('swimming costumes').normalized,'swimsuit');
 const typed=interpretQuery("men's black cardigan");assert.equal(typed.mode,'typed');assert.deepEqual(typed.constraints.map(c=>[c.kind,c.value]).sort(),[['colour','Black'],['department','Men'],['type','Cardigan']]);
 for(const q of ['puff sleeve dress','dark blue dress','navy hoodie','summer linen shirt','black red top','men and women jacket','baby blue bodysuit','non padded bra']){
  const x=interpretQuery(q);assert.equal(x.mode,'legacy',q);assert.equal(x.lexical,q,q);assert.equal(x.constraints.length,0,q)
 }
 const residual=interpretQuery('mens wool coat');assert.equal(residual.fullyTyped,false);assert.equal(residual.lexical,'men wool coat');assert.deepEqual(residual.constraints.map(c=>c.value),['Men']);
 assert.equal(interpretQuery("men's black cardigan",true).lexical,"men's black cardigan");
 assert.ok(completionCandidates('black h').some(q=>q==='black hoodies'));
 assert.ok(completionCandidates('mens ').some(q=>q.includes("men's")));
 assert.equal(completionCandidates('unfindablexyz').length,0);
});
test('typed constraints and exact explicit selections intersect article masks; every card option follows them',async()=>{
 const r=await engine.search(filters("men's black cardigan"));assert.ok(r.total>0);assert.equal(r.interpretation.mode,'typed');
 for(const p of r.results){assert.ok(intentMatches(p,r.interpretation));assert.equal(p.type,'Cardigan');assert.equal(p.department,'Men');assert.equal(p.colourFamily,'Black');assert.ok(p.recentPurchaseCount);for(const option of r.cardOptions[p.id])assert.ok(intentMatches(await engine.preview(option.ordinal),r.interpretation))}
 const conflict=await engine.search(filters("men's black cardigan")+'&department=Women');assert.equal(conflict.total,0);assert.equal(conflict.interpretation.constraints.find(c=>c.kind==='department').value,'Men');
 const colorConflict=await engine.search(filters("men's black cardigan")+'&colour=Red');assert.equal(colorConflict.total,0);
 const scopeArchive=await engine.search('assortment=archive&q=swimming+costume');assert.ok(scopeArchive.total>0);assert.ok(scopeArchive.results.every(p=>p.type==='Swimsuit'));
 const explicitMode=await engine.search(filters('swimming costume')+'&mode=text');assert.equal(explicitMode.total,0);assert.equal(explicitMode.interpretation,undefined);
 const meta=await engine.meta(),idx={...createIndex({...meta,products:[]}),fields:meta.fields};
 const f={...blankFilters(),q:'blue blouse',searchMode:'text',assortment:'archive'};
 assert.deepEqual(parseFilters(new URLSearchParams(serializeFilters(f)),idx),f);
});
test('unknown query fallback and conditional normalization preserve exact original supported results',async()=>{
 const legacy=await engine.search(filters('puff sleeve dress')),text=await engine.search(filters('puff sleeve dress')+'&mode=text');
 assert.deepEqual(legacy,text);assert.equal(legacy.interpretation,undefined);
 const padded=await engine.search(filters("women's padded bra")),original=await engine.search(filters("women's padded bra")+'&department=Women&mode=text');
 assert.deepEqual(padded.results,original.results);assert.equal(padded.interpretation.normalized,"women's padded bra");
 const recovered=await engine.search(filters('mens denim jacket'));assert.ok(recovered.total>0);assert.equal(recovered.interpretation.normalized,'men denim jacket');assert.ok(recovered.results.every(p=>p.department==='Men'));
});
test('bounded autocomplete counts are the exact submitted-query family counts and need no details/photos',async()=>{
 files=[];bytes=0;
 const context='department=Women&assortment=archive',r=await engine.suggest('black h',context);
 assert.ok(r.length>0&&r.length<=6);assert.ok(files.every(name=>!name.startsWith('products-')&&!name.startsWith('swatches')&&name!=='photos.json'));
 for(const s of r){const direct=await engine.search(context+'&q='+encodeURIComponent(s.query));assert.equal(s.count,direct.total);assert.ok(s.count>0)}
 for(const prefix of ['mens ','swim','linen ','polo sh','white b']){
  const rows=await engine.suggest(prefix,'assortment=active');assert.ok(rows.length<=6,prefix);
  for(const x of rows)assert.equal(x.count,(await engine.search('assortment=active&q='+encodeURIComponent(x.query))).total,x.query);
 }
 assert.deepEqual(await engine.suggest('unfindablexyz',context),[]);
 assert.deepEqual(await engine.suggest('mens ',context),[],'conflicting department suggestions are not offered');
 let checks=0;assert.deepEqual(await engine.suggest('blue ','assortment=pictured',()=>++checks>1),[],'cancelled request cannot return partial suggestions');
});
test('compiled worker exposes autocomplete with exact counts and stale request cancellation',async()=>{
 const events=[],prevFetch=globalThis.fetch;globalThis.self={postMessage:e=>events.push(e)};
 globalThis.fetch=async p=>{assert.ok(String(p).startsWith('/data/shop-bits/'));return new Response(await readFile(new URL(String(p).split('/').pop(),base)))};
 try{
  await import('../public/data/shop-bits/worker.js?m4-suggestions='+Date.now());
  const old=self.onmessage({data:{id:91,action:'suggest',prefix:'black ',context:'assortment=archive'}});
  await self.onmessage({data:{id:91,action:'cancel'}});
  await old;assert.ok(!events.some(e=>e.id===91));
  await self.onmessage({data:{id:92,action:'suggest',prefix:'black h',context:'assortment=active'}});
  const result=events.find(e=>e.id===92).result;assert.ok(result.length&&result.length<=6);
  await self.onmessage({data:{id:93,action:'search',query:'assortment=active&q='+encodeURIComponent(result[0].query)}});
  assert.equal(events.find(e=>e.id===93).result.total,result[0].count);
 }finally{globalThis.fetch=prevFetch;delete globalThis.self}
});
