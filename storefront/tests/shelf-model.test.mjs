import test from 'node:test';
import assert from 'node:assert/strict';
import {gzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {CATALOG_ARTICLES,SHARD_SIZE,parseShelfManifest,shelfOrdinals,validateCandidates,verifyIDOrder,verifyShard} from '../app/product/shelf-model.ts';
import {createShelfLoader,SHELF_BASE} from '../app/product/shelf-loader.ts';
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
const encode=x=>Buffer.from(JSON.stringify(x));
const ids=Array.from({length:CATALOG_ARTICLES},(_,i)=>String(i+100000000).padStart(10,'0'));
const idRaw=gzipSync(encode(ids));
const photo=id=>'/_hm/photo/'+'a'.repeat(64)+'/123/456/'+id+'.webp';
const seed={id:ids[0],productCode:'seed-family',name:'Synthetic seed',description:'Fixture',type:'Dress',department:'Women',colour:'Black',colourFamily:'Black',appearance:'Solid',path:[],facetReviewed:false,facets:[],recentPurchaseCount:1,image:photo(ids[0])};
const p=(ordinal,family,active=true)=>({...seed,id:ids[ordinal],productCode:family,recentPurchaseCount:active?1:0,image:photo(ids[ordinal])});
const entries=Array.from({length:Math.ceil(CATALOG_ARTICLES/SHARD_SIZE)},(_,shard)=>({shard,name:'shelf-'+shard+'.json.gz',bytes:1,sha256:'0'.repeat(64),keysSHA256:'0'.repeat(64)}));
const data={'active:0':[1,2,3],'archive:0':[1,2,3]};
const raw=gzipSync(encode(data));entries[0]={...entries[0],bytes:raw.length,sha256:digest(raw),canonicalSHA256:digest(encode(data))};
const manifest={module:'similar',schemaVersion:1,ranker:'v6',provider:'exact-necessary-group-unbounded',limit:3,catalogArticles:CATALOG_ARTICLES,shelfSize:SHARD_SIZE,idOrderSHA256:digest(idRaw),idOrderCanonicalSHA256:digest(encode(ids)),scopes:['active','archive'],computedRows:77565,complete:true,publishable:true,shards:entries};
const fixtures=new Map([[SHELF_BASE+'/manifest.json.gz',gzipSync(encode(manifest))],['/data/shop-bits/ids.json.gz',idRaw],[SHELF_BASE+'/shards/shelf-0.json.gz',raw]]);
const fixtureRead=async url=>{if(!fixtures.has(url))throw Error('missing');return fixtures.get(url)};
test('publication gate rejects staging, partial, wrong provider, ranker, count and shard inventory',()=>{
 assert.ok(parseShelfManifest(manifest));
 for(const change of [{publishable:false},{complete:false},{ranker:'v5'},{provider:'eligible-group-bounded'},{limit:12},{catalogArticles:1},{computedRows:10},{shards:[]}])assert.equal(parseShelfManifest({...manifest,...change}),null);
});
test('ID digest binds exact order including transparent decompression; corruption rejected',async()=>{
 assert.deepEqual((await verifyIDOrder(manifest,idRaw)).slice(0,2),ids.slice(0,2));
 assert.ok(await verifyIDOrder(manifest,encode(ids)));
 const reversed=[...ids].reverse();assert.equal(await verifyIDOrder(manifest,encode(reversed)),null);
});
test('top3 only, no invalid, negative, seed or oversized ordinal row',()=>{
 assert.deepEqual(shelfOrdinals(data,'active',0,CATALOG_ARTICLES),[1,2,3]);
 assert.deepEqual(shelfOrdinals({'active:0':[1,2,3,4]},'active',0,CATALOG_ARTICLES),[]);
 for(const row of [[0,1],[-1],[CATALOG_ARTICLES],['1']])assert.deepEqual(shelfOrdinals({'active:0':row},'active',0,CATALOG_ARTICLES),[]);
 assert.deepEqual(shelfOrdinals(data,'active',4,CATALOG_ARTICLES),[]);
});
test('verify raw and canonical shards; altered payload fails',async()=>{
 assert.deepEqual(await verifyShard(entries[0],raw),data);
 assert.deepEqual(await verifyShard(entries[0],encode(data)),data);
 assert.equal(await verifyShard(entries[0],encode({'active:0':[4]})),null);
});
test('candidate identity/scope/family checks fail closed with no filler',()=>{
 assert.deepEqual(validateCandidates(seed,'active',ids,[1,2,3],[p(1,'new'),p(2,'seed-family'),p(3,'another',false)]).map(x=>x.id),[ids[1]]);
 assert.deepEqual(validateCandidates(seed,'archive',ids,[1,2,3],[p(1,'new'),p(2,'new'),p(4,'wrong-id')]).map(x=>x.id),[ids[1]]);
 assert.deepEqual(validateCandidates(seed,'active',ids,[1,2,3],[{...p(1,'new'),department:'Men'},{...p(2,'other'),image:photo(ids[3])},{...p(3,'third'),image:'/foreign.png'}]),[]);
 assert.deepEqual(validateCandidates(seed,'active',ids,[1,2],[{...p(1,'new'),image:undefined},{...p(2,'other'),image:'/products/'+ids[2]+'.jpg'}]).map(x=>x.id),[ids[1],ids[2]]);
 assert.deepEqual(validateCandidates(seed,'active',ids,[1],[{...p(1,'new'),image:'/products/'+ids[2]+'.jpg'}]),[]);
 assert.deepEqual(validateCandidates({...seed,recentPurchaseCount:0},'active',ids,[1],[p(1,'new')]),[]);
});
test('load approved synthetic top3 shard lazily, use only exact ordinal preview, archive scope and cache',async()=>{
 const urls=[],ordinals=[];const read=async url=>{urls.push(url);return fixtureRead(url)};const shelf=createShelfLoader(read),signal=new AbortController().signal;
 const preview=async i=>{ordinals.push(i);return p(i,'candidate-'+i,i!==3)};
 assert.deepEqual(await shelf(seed,'pictured',preview,signal),[]);assert.deepEqual(urls,[]);
 assert.deepEqual((await shelf(seed,'active',preview,signal)).map(x=>x.id),[ids[1],ids[2]]);
 assert.deepEqual(ordinals,[1,2,3]);assert.equal(urls.length,3);
 assert.deepEqual((await shelf(seed,'archive',preview,signal)).map(x=>x.id),[ids[1],ids[2],ids[3]]);
 assert.equal(urls.length,3);
});
test('missing/unapproved manifest, corrupt shard, and cancelled requests hide without fallback',async()=>{
 const ctrl=new AbortController(),preview=async()=>{throw Error('Unexpected preview')};
 const unapproved=createShelfLoader(async()=>gzipSync(encode({...manifest,publishable:false})));
 assert.deepEqual(await unapproved(seed,'active',preview,ctrl.signal),[]);
 const missing=createShelfLoader(async()=>{throw Error('missing')});assert.deepEqual(await missing(seed,'active',preview,ctrl.signal),[]);
 const corrupt=createShelfLoader(async url=>url.includes('/shards/')?gzipSync(encode({'active:0':[4]})):fixtureRead(url));
 assert.deepEqual(await corrupt(seed,'active',preview,ctrl.signal),[]);
 const shelf=createShelfLoader(async url=>{ctrl.abort();return fixtureRead(url)});
 assert.deepEqual(await shelf(seed,'active',preview,ctrl.signal),[]);
});
