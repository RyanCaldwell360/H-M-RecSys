import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {gunzipSync} from 'node:zlib';
import {createBitSearch} from '../app/shop/bitset-search.ts';
import {colourPaint,patternSymbol,swatchLabel} from '../app/shop/card-visuals.ts';
import {createSwatchIndex} from '../scripts/build-card-swatches.mjs';
const base=new URL('../public/data/shop-bits/',import.meta.url);
const load=async n=>{const raw=gunzipSync(await readFile(new URL(n+'.gz',base)));return raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength)};
const engine=createBitSearch(load);
test('swatch index stores exact canonical labels without merging article identity',()=>{
 const sample=[{id:'1',colour:'Light Pink',colourFamily:'Pink',appearance:'Stripe'},{id:'2',colour:'Light Pink',colourFamily:'Pink',appearance:'Stripe'},{id:'3',colour:'Red',colourFamily:'Red',appearance:'Solid'}];
 const a=createSwatchIndex(sample);assert.equal(a.codes.length,3);assert.equal(a.codes[0],a.codes[1]);assert.notEqual(a.codes[0],a.codes[2]);
 assert.deepEqual(a.dictionary[a.codes[0]],['Light Pink','Pink','Stripe']);
 assert.equal(patternSymbol({ordinal:0,...sample[0]}),'stripe');
 assert.notEqual(colourPaint('Light Pink','Pink'),colourPaint('Dark Pink','Pink'));
 assert.equal(swatchLabel({ordinal:0,...sample[0]},0),'Light Pink · Stripe · option 1');
});
test('real four-colour family offers exact previews; Red restriction does not show other colours on card',async()=>{
 const found=await engine.search('q=0892823'),p=found.results[0],options=found.cardOptions[p.id];
 assert.equal(found.total,1);assert.equal(options.length,4);assert.equal(found.variantCounts[p.id],4);
 const actual=await Promise.all(options.map(o=>engine.preview(o.ordinal)));
 assert.deepEqual(actual.map(v=>v.id).sort(),['0892823001','0892823003','0892823004','0892823005']);
 assert.equal(actual[0].id,p.id,'first swatch must be the representative');
 assert.equal(new Set(actual.map(v=>v.image)).size,4);
 for(let i=0;i<options.length;i++){const v=actual[i],o=options[i];assert.equal(v.productCode,p.productCode);assert.equal(o.colour,v.colour);assert.equal(o.colourFamily,v.colourFamily);assert.equal(o.appearance,v.appearance);assert.ok(v.recentPurchaseCount>0)}
 const red=await engine.search('q=0892823&colour=Red'),rp=red.results[0],redOptions=red.cardOptions[rp.id];
 assert.equal(rp.id,'0892823004');assert.equal(redOptions.length,1);assert.equal(redOptions[0].colourFamily,'Red');assert.equal(red.variantCounts[rp.id],4);
 assert.equal((await engine.preview(redOptions[0].ordinal)).id,rp.id);
 assert.equal((await engine.variants(rp.id,'q=0892823&colour=Red')).length,4,'+3 leads to all available options in detail');
 const saved=await engine.search('q=0892823&assortment=archive',0,['0892823003']);
 assert.equal(saved.results[0].id,'0892823003');assert.equal(saved.cardOptions['0892823003'].length,1,'saved view cannot silently switch to a non-saved variant');
});
test('card swatches respect every active constraint on the same actual article',async()=>{
 const r=await engine.search('q=black+jeans&department=Women&colour=Black&material=cotton');
 assert.ok(r.total>0);assert.equal(new Set(r.results.map(p=>p.productCode)).size,r.results.length);
 for(const p of r.results){
  const options=r.cardOptions[p.id];assert.ok(options.length>=1&&options.length<=4);
  for(const o of options){const v=await engine.preview(o.ordinal);assert.equal(v.productCode,p.productCode);assert.equal(v.department,'Women');assert.equal(v.colourFamily,'Black');assert.ok(v.facets.some(f=>f.dimension==='material'&&f.value==='cotton'));assert.ok(v.recentPurchaseCount>0)}
 }
});
test('preview protocols reject invalid ordinal and expose exact article, including worker',async()=>{
 await assert.rejects(engine.preview(-1),/Invalid/);
 await assert.rejects(engine.preview(1.5),/Invalid/);
 const m=await engine.meta();await assert.rejects(engine.preview(m.N),/Invalid/);
 const prevFetch=globalThis.fetch;globalThis.self={postMessage:()=>{}};globalThis.fetch=async p=>new Response(await readFile(new URL(String(p).split('/').at(-1),base)));
 try{
  const events=[];self.postMessage=e=>events.push(e);
  await import('../public/data/shop-bits/worker.js?preview='+Date.now());
  await self.onmessage({data:{id:1,action:'search',query:'q=0892823&colour=Red',offset:0}});
  const article=events[0].result.results[0].id,ordinal=events[0].result.cardOptions[article][0].ordinal;
  await self.onmessage({data:{id:2,action:'preview',ordinal}});
  assert.equal(events[1].result.id,article);
  await self.onmessage({data:{id:3,action:'preview',ordinal:-2}});assert.match(events[2].error,/Invalid/);
 }finally{globalThis.fetch=prevFetch;delete globalThis.self}
});
