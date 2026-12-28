import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir,stat} from 'node:fs/promises';
import {gunzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {parseReviewedTitles,withReviewedTitle,productDisplay} from '../app/shop/title-labels.ts';
import {createReviewedTitleShards} from '../app/shop/title-shards.ts';
import {TITLE_OVERLAY_PREFIX,TITLE_PRESENCE_FILE,TITLE_MANIFEST_FILE,TITLE_SNAPSHOT,TITLE_CANDIDATE,TITLE_AUDIT,TITLE_ARTICLE_N,TITLE_SHARD_SIZE,TITLE_SHARD_COUNT,TITLE_ARTICLE_COUNT,TITLE_PRESENCE_SHA,TITLE_MANIFEST_SHA} from '../app/shop/title-overlay-data.ts';
import {createBitSearch} from '../app/shop/bitset-search.ts';
const root=new URL('../public/data/shop-bits/',import.meta.url);
const base=async n=>{const b=gunzipSync(await readFile(new URL(n+'.gz',root)));return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)};
const json=async n=>JSON.parse(new TextDecoder().decode(await base(n)));
const ids=await json('ids.json'),presence=new Uint8Array(await base(TITLE_PRESENCE_FILE)),manifest=new Uint8Array(await base(TITLE_MANIFEST_FILE));
const sha=b=>createHash('sha256').update(b).digest('hex'),hex=x=>Buffer.from(x).toString('hex');
const strip=p=>{const {displayLabel,...rest}=p;return rest};
const map=new Map();
for(let i=0;i<TITLE_SHARD_COUNT;i++){
 const h=manifest.subarray(i*32,(i+1)*32);
 if(h.every(v=>v===0))continue;
 const b=await base(TITLE_OVERLAY_PREFIX+'-'+i+'.json');assert.equal(sha(Buffer.from(b)),hex(h));
 for(const [id,v] of parseReviewedTitles(JSON.parse(new TextDecoder().decode(b)))){
  assert.ok(!map.has(id));map.set(id,v);
 }
}
const payloadOf=entries=>({schemaVersion:1,sourceSnapshotSha256:TITLE_SNAPSHOT,candidateVersion:TITLE_CANDIDATE,auditSha256:TITLE_AUDIT,entries});
const eligible=i=>(presence[i>>>3]&(1<<(i&7)))!==0;
const disabled=async n=>{if(n.startsWith(TITLE_OVERLAY_PREFIX))throw Error('title asset absent');return base(n)};
test('sparse V6 manifest/presence cover exact article ordinals; no V4 withdrawn ambiguity',()=>{
 assert.equal(sha(presence),TITLE_PRESENCE_SHA);assert.equal(sha(manifest),TITLE_MANIFEST_SHA);
 assert.equal(ids.length,TITLE_ARTICLE_N);assert.equal(map.size,TITLE_ARTICLE_COUNT);assert.equal([...map.values()].filter(e=>e.descriptor).length,22070);assert.equal([...map.values()].filter(e=>e.sleeve).length,312);
 const withdrawn=new Set(['0533261','0900670','0694298','0584282','0909071','0678968','0810832']);
 for(let i=0;i<ids.length;i++){const v=map.get(ids[i]);assert.equal(Boolean(v),eligible(i));if(v){assert.equal(v.productCode,ids[i].slice(0,7));assert.ok(!withdrawn.has(v.productCode));assert.notEqual(!!v.descriptor,!!v.sleeve);assert.equal('quantity'in v,false);}}
});
test('all 105542 exact article hydration checks match source/type and eligible ID; no cross-family titles or source mutation',async()=>{
 const loader=createReviewedTitleShards(base);
 const files=(await readdir(root)).filter(f=>/^products-\d+\.json\.gz$/.test(f)).sort((a,b)=>Number(a.split('-')[1].split('.')[0])-Number(b.split('-')[1].split('.')[0]));
 let n=0,seen=0;
 for(let offset=0;offset<files.length;offset+=16){
  const pages=await Promise.all(files.slice(offset,offset+16).map(f=>json(f.slice(0,-3))));
  const products=pages.flat(),ordinals=products.map((_,j)=>offset*32+j);
  const actual=await loader.hydrate(products,ordinals,TITLE_ARTICLE_N);
  for(let j=0;j<products.length;j++){
   const p=products[j],a=actual[j],i=ordinals[j];assert.equal(ids[i],p.id);assert.deepEqual(strip(a),p);assert.equal('displayLabel'in p,false);
   const e=map.get(p.id);
   if(e){assert.equal(a.displayLabel.descriptor,e.descriptor);assert.equal(a.displayLabel.sleeve,e.sleeve);assert.equal(a.displayLabel.readableStyle,e.readableStyle);assert.equal(productDisplay(a).sourceStyle,e.sourceStyle);seen++;}
   else assert.equal(a.displayLabel,undefined);
   n++;
  }
 }
 assert.equal(n,TITLE_ARTICLE_N);assert.equal(seen,TITLE_ARTICLE_COUNT);
});
test('invalid/stale manifest, missing/corrupt title shard, or mismatched catalog N fail closed',async()=>{
 const [id,entry]=[...map][0],ord=ids.indexOf(id),shard=Math.floor(ord/TITLE_SHARD_SIZE);
 const page=await json('products-'+Math.floor(ord/32)+'.json'),p=page[ord%32];
 const encoded=()=>new Uint8Array(16).buffer;
 for(const corrupt of [TITLE_PRESENCE_FILE,TITLE_MANIFEST_FILE,TITLE_OVERLAY_PREFIX+'-'+shard+'.json']){
  const loader=createReviewedTitleShards(async n=>n===corrupt?encoded():base(n));
  assert.equal((await loader.hydrate([p],[ord],TITLE_ARTICLE_N))[0],p);
 }
 const missing=createReviewedTitleShards(async n=>{if(n===TITLE_PRESENCE_FILE)throw Error('missing');return base(n)});
 assert.equal((await missing.hydrate([p],[ord],TITLE_ARTICLE_N))[0],p);
 const good=createReviewedTitleShards(base);assert.equal((await good.hydrate([p],[ord],TITLE_ARTICLE_N+1))[0],p);
 // Variant identity mismatch cannot borrow descriptor even at an eligible ordinal.
 const altered={...p,name:'Different source identity',sourceName:undefined};assert.equal((await good.hydrate([altered],[ord],TITLE_ARTICLE_N))[0],altered);
 const synthetic={...p,id:'9999999999',productCode:'9999999'};assert.equal((await good.hydrate([synthetic],[ord],TITLE_ARTICLE_N))[0],synthetic);
});
test('malformed header and records fail closed and never override exact source identity',()=>{
 const id='0123456001',p={id,productCode:'0123456',name:'Jane LS',type:'Dress',description:'Long-sleeved dress'};
 const valid={productCode:p.productCode,sourceStyle:p.name,sourceType:p.type,descriptor:'Long-sleeve dress'};
 const m=parseReviewedTitles(payloadOf({[id]:valid}));assert.equal(m.size,1);
 assert.deepEqual(withReviewedTitle(p,m),{...p,displayLabel:{descriptor:'Long-sleeve dress'}});assert.equal('displayLabel'in p,false);
 assert.equal(withReviewedTitle({...p,id:'0123456002'},m).displayLabel,undefined);
 assert.equal(withReviewedTitle({...p,name:'Jane SS'},m).displayLabel,undefined);
 assert.equal(withReviewedTitle({...p,type:'Top'},m).displayLabel,undefined);
 for(const bad of [null,{},payloadOf({[id]:{...valid,descriptor:'<script>'}}),payloadOf({[id]:{...valid,image:'fake'}}),payloadOf({[id]:{...valid,productCode:'7654321'}}),payloadOf({[id]:{...valid,descriptor:'x'.repeat(101)}}),payloadOf({[id]:{...valid,sleeve:'long',readableStyle:'Jane Long-sleeve'}}),{...payloadOf({[id]:valid}),sourceSnapshotSha256:'wrong'}])assert.equal(parseReviewedTitles(bad).size,0);
});
test('default cold index + worker + title bytes stay under 1MiB, warm no extra title fetch; no eager all-catalog map',async()=>{
 let bytes=0,requests=[];
 const engine=createBitSearch(async n=>{const b=await readFile(new URL(n+'.gz',root));bytes+=b.length;requests.push(n);const f=gunzipSync(b);return f.buffer.slice(f.byteOffset,f.byteOffset+f.byteLength)});
 const r=await engine.search(''),worker=(await stat(new URL('worker.js',root))).size;
 assert.equal(r.results.length,36);assert.equal(requests.filter(x=>x===TITLE_PRESENCE_FILE).length,1);
 assert.ok(!requests.includes(TITLE_MANIFEST_FILE),'default results have zero title-eligible items');
 assert.ok(bytes+worker<1024*1024,JSON.stringify({bytes,worker}));
 const before=bytes;assert.deepEqual(await engine.search(''),r);assert.equal(before,bytes);
 console.log('cold default including worker/title',JSON.stringify({bytes,worker,total:bytes+worker,requests:requests.length}));
});
test('search and filter outputs unchanged without title data; exact item, preview, variants, save and worker routes',async()=>{
 const engine=createBitSearch(base),noOverlay=createBitSearch(disabled);
 for(const q of ['q=black+high+waist+jeans','q=linen+trousers','q=mens+hoodie','q=0533261&assortment=archive','assortment=active','assortment=pictured&colour=Red','assortment=archive&sort=name']){
  const a=await engine.search(q),b=await noOverlay.search(q);assert.deepEqual({...a,results:a.results.map(strip)},b);
 }
 const chosen=[...map.keys()].filter((_,i)=>i%500===0).slice(0,30);
 for(const id of chosen){const item=await engine.item(id),plain=await noOverlay.item(id),ord=ids.indexOf(id);assert.ok(item.displayLabel);assert.deepEqual(strip(item),plain);assert.deepEqual(await engine.preview(ord),item);for(const v of await engine.variants(id,'assortment=archive'))assert.equal(!!v.displayLabel,map.has(v.id));}
 const id=chosen[0],a=await engine.search('assortment=archive',0,[id]),b=await noOverlay.search('assortment=archive',0,[id]);assert.equal(a.results[0].id,id);assert.ok(a.results[0].displayLabel);assert.deepEqual({...a,results:a.results.map(strip)},b);
 const events=[],prior=globalThis.fetch,previous=globalThis.self;
 globalThis.fetch=async p=>new Response(await readFile(new URL(String(p).split('/').at(-1),root)));globalThis.self={postMessage:x=>events.push(x)};
 try{await import('../public/data/shop-bits/worker.js?titles-v6='+Date.now());await self.onmessage({data:{id:1,action:'item',article:id}});assert.equal(events[0].result.id,id);assert.ok(events[0].result.displayLabel);}
 finally{globalThis.fetch=prior;globalThis.self=previous;}
});
