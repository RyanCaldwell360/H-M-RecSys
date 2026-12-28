import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {gunzipSync,gzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {catalog,profiles} from '../app/data/catalog.ts';
import {rank} from '../app/data/agentic.ts';
import {homeCatalog,homeCard,homeRepresentative,distinctHomeFamilies,homePreview,homeProductHref} from '../app/data/home-family.ts';
import {createBitSearch} from '../app/shop/bitset-search.ts';
const idx=new URL('../public/data/shop-bits/',import.meta.url);
const load=async n=>{const b=gunzipSync(await fs.readFile(new URL(n+'.gz',idx)));return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)};
const engine=createBitSearch(load);
const ids=JSON.parse(new TextDecoder().decode(await load('ids.json')));
const signal=()=>new AbortController().signal;
test('bottom curated shelf groups 20 articles into 18 exact families and preserves first curated order',()=>{
 const rows=distinctHomeFamilies(catalog,p=>p.id);assert.equal(catalog.length,20);assert.equal(rows.length,18);
 assert.equal(new Set(rows.map(r=>r.card.family)).size,18);
 const seen=new Set(),expected=[];for(const p of catalog){const c=homeCard(p.id);assert.ok(c);if(!seen.has(c.family)){seen.add(c.family);expected.push(p.id)}}
 assert.deepEqual(rows.map(r=>r.row.id),expected);
 assert.equal(rows.filter(r=>r.card.family==='product:0924243').length,1);
 assert.equal(rows.filter(r=>r.card.family==='product:0915529').length,1);
});
test('Ohlsson one card, real pictured Beige and Black exact article selection, images, links and save identities',async()=>{
 const card=homeCard('0924243001');assert.ok(card);assert.equal(card.family,'product:0924243');assert.equal(card.optionCount,2);assert.equal(card.swatches.length,2);
 const beige=await homePreview(card,card.swatches[0].ordinal,signal()),black=await homePreview(card,card.swatches[1].ordinal,signal());
 assert.equal(beige.id,'0924243001');assert.equal(black.id,'0924243002');assert.equal(beige.colour,'Beige');assert.equal(black.colour,'Black');
 assert.equal(beige.image,'/products/0924243001.jpg');assert.equal(black.image,'/products/0924243002.jpg');
 assert.deepEqual(beige,await engine.item(beige.id));assert.deepEqual(black,await engine.item(black.id));
 assert.equal(homeProductHref(beige),'/product/0924243001?assortment=pictured');assert.equal(homeProductHref(black),'/product/0924243002?assortment=pictured');
 assert.deepEqual((await engine.variants(beige.id,'assortment=pictured')).map(p=>p.id).sort(),[beige.id,black.id].sort());
 const other=homeCard('0915529003');await assert.rejects(homePreview(card,other.swatches[0].ordinal,signal()),/not in the pictured family/);
 const aborted=new AbortController();aborted.abort();await assert.rejects(homePreview(card,card.swatches[1].ordinal,aborted.signal),/cancelled/);
});
test('all bundled exact article records, pictured family counts, and swatches agree with the live-index snapshot',async()=>{
 assert.equal(homeCatalog.scope,'pictured');assert.equal(homeCatalog.schemaVersion,1);
 assert.equal(homeCatalog.idsSha256,createHash('sha256').update(await fs.readFile(new URL('ids.json.gz',idx))).digest('hex'));
 assert.deepEqual(Object.keys(homeCatalog.cards).sort(),catalog.map(p=>p.id).sort());
 const checked=new Set();
 for(const seed of catalog){
  const c=homeCard(seed.id),rep=homeRepresentative(c);assert.equal(rep.id,seed.id);assert.equal(rep.image,seed.image);assert.deepEqual(rep,await engine.item(seed.id));
  const actual=(await engine.variants(seed.id,'assortment=pictured')).filter(p=>p.image&&'product:'+p.productCode===c.family);
  assert.equal(c.optionCount,actual.length);assert.equal(c.swatches.length,Math.min(c.optionCount,4));assert.equal(new Set(c.swatches.map(s=>s.ordinal)).size,c.swatches.length);
  assert.equal(ids[c.swatches[0].ordinal],rep.id);
  for(const s of c.swatches){const p=await homePreview(c,s.ordinal,signal());assert.equal(ids[s.ordinal],p.id);assert.ok(p.image);assert.equal('product:'+p.productCode,c.family);assert.deepEqual(p,actual.find(x=>x.id===p.id));checked.add(p.id)}
 }
 assert.equal(checked.size,Object.keys(homeCatalog.articles).length);
 const liliana=homeCard('0915529003');assert.equal(liliana.optionCount,3);assert.deepEqual(liliana.swatches.map(x=>ids[x.ordinal]).sort(),['0915529001','0915529003','0915529005']);
 const bytes=await fs.readFile(new URL('../app/data/home-family-cards.json',import.meta.url));assert.ok(gzipSync(bytes).length<16*1024);
});
test('each demo profile and both ranking modes dedupe before limiting, first highest-ranked representative preserved',()=>{
 for(const profile of Object.keys(profiles))for(const mode of ['baseline','agentic']){
  const raw=rank(profile,mode),actual=distinctHomeFamilies(raw,r=>r.product.id,8),seen=new Set(),want=[];
  for(const r of raw){const c=homeCard(r.product.id);if(!c||seen.has(c.family))continue;seen.add(c.family);want.push(r.product.id);if(want.length===8)break}
  assert.equal(actual.length,8);assert.equal(new Set(actual.map(r=>r.card.family)).size,8);
  assert.deepEqual(actual.map(r=>r.row.product.id),want);assert.deepEqual(actual.map(r=>homeRepresentative(r.card).id),want);
 }
});
test('home uses shared exact ProductCard with static scoped previews and normal scroll/deep links, not full catalog worker',async()=>{
 const page=await fs.readFile(new URL('../app/page.tsx',import.meta.url),'utf8');
 assert.match(page,/dailyFamilies\.map/);assert.match(page,/picturedFamilies\.map/);assert.match(page,/ProductCard representative=\{homeRepresentative\(card\)\}/);
 assert.match(page,/onSave=\{toggle\}/);assert.match(page,/productHref=\{homeProductHref\}/);assert.doesNotMatch(page,/openSearchWorker|createBitSearch|\.slice\(0,8\)\.map|catalog\.map\(p=><PhotoCard/);
 assert.match(page,/href="\/shop\?assortment=pictured"/);
});
