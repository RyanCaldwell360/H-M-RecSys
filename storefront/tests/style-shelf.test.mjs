import test from 'node:test';
import assert from 'node:assert/strict';
import {gzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {CATALOG_ARTICLES} from '../app/product/shelf-model.ts';
import {parseStyleManifest,styleOrdinals,eligibleStyleSeed,validateStyleCandidates,packedExactPhoto,styleScope} from '../app/product/style-shelf-model.ts';
import {createStyleShelfLoader,STYLE_BASE} from '../app/product/style-shelf-loader.ts';
const digest=x=>createHash('sha256').update(x).digest('hex'),encode=x=>Buffer.from(JSON.stringify(x));
const ids=Array.from({length:CATALOG_ARTICLES},(_,i)=>String(i+100000000).padStart(10,'0')),idRaw=gzipSync(encode(ids));
const photo=id=>'/_hm/photo/'+'b'.repeat(64)+'/123/456/'+id+'.webp';
const seed={id:ids[0],productCode:'seed-family',name:'Synthetic seed',description:'Cotton jersey top. Fixture only.',type:'Top',department:'Women',colour:'Black',colourFamily:'Black',appearance:'Solid',path:['fresh_tops','fresh_tops_tees_polos'],facetReviewed:false,facets:[],recentPurchaseCount:1,image:photo(ids[0])};
const roles={tops:['fresh_tops_tees_polos','Cotton jersey top.'],bottoms:['fresh_bottoms_trousers','Cotton trousers.'],shoes:['fresh_shoes_trainers','Trainers in canvas.'],jackets_coats:['fresh_jackets_coats_jackets','Shacket in twill.'],dresses_one_pieces:['fresh_dresses_one_pieces_dresses','Sleeveless dress in cotton.'],bags_cases:['fresh_bags_cases_handbags','Shoulder bag in imitation leather.'],accessories:['fresh_accessories_belts','Belt in leather.']};
const p=(ordinal,role,family='candidate-'+ordinal,department='Women',active=true)=>({...seed,id:ids[ordinal],productCode:family,path:['fresh_'+role,roles[role]?.[0]??'unknown'],description:roles[role]?.[1]??'Unknown.',department,recentPurchaseCount:active?1:0,image:photo(ids[ordinal])});
const data={'historical:0':[1,2],'archive:0':[2,3]},raw=gzipSync(encode(data));
const entry={shard:0,name:'style-0.json.gz',bytes:raw.length,sha256:digest(raw),keysSHA256:'0'.repeat(64)};
const manifest={module:'style-with',schemaVersion:1,ranker:'v5',provider:'exact-profile-grouped',limit:2,catalogArticles:CATALOG_ARTICLES,shelfSize:64,idOrderSHA256:digest(idRaw),idOrderCanonicalSHA256:digest(encode(ids)),scopes:['archive','historical'],computedRows:62933,scopeRows:{archive:47165,historical:15768},complete:true,publishable:true,shards:[entry]};
const fixtures=new Map([[STYLE_BASE+'/manifest.json.gz',gzipSync(encode(manifest))],['/data/shop-bits/ids.json.gz',idRaw],[STYLE_BASE+'/shards/style-0.json.gz',raw]]);
const read=async url=>{if(!fixtures.has(url))throw Error('missing');return fixtures.get(url)};
test('distinct style manifest rejects other modules, rankers, scopes, incomplete/unapproved, wrong prefix',()=>{
 assert.ok(parseStyleManifest(manifest));
 for(const different of [{module:'similar'},{ranker:'v4'},{limit:3},{computedRows:62932},{computedRows:62934},{scopeRows:{archive:47166,historical:15767}},{scopes:['archive','active']},{complete:false},{publishable:false},{shards:[{...entry,name:'shelf-0.json.gz'}]}])assert.equal(parseStyleManifest({...manifest,...different}),null);
});
test('style roles and adult scope exact, no unsupported audience/product or photo',()=>{
 assert.equal(styleScope('active'),'historical');assert.equal(styleScope('archive'),'archive');assert.equal(styleScope('pictured'),null);
 assert.ok(eligibleStyleSeed(seed,'active'));
 for(const patch of [{department:'Kids'},{department:'Sport'},{path:['fresh_accessories']},{image:'/fake.png'},{recentPurchaseCount:0}])assert.equal(eligibleStyleSeed({...seed,...patch},'active'),false);
 assert.equal(packedExactPhoto({...seed,image:photo(ids[1])}),false);
});
test('style ordinals only requested historical/archive row, max2',()=>{
 assert.deepEqual(styleOrdinals(data,'historical',0,CATALOG_ARTICLES),[1,2]);
 assert.deepEqual(styleOrdinals(data,'archive',0,CATALOG_ARTICLES),[2,3]);
 assert.deepEqual(styleOrdinals({'archive:0':[1,2,3]},'archive',0,CATALOG_ARTICLES),[]);
 assert.deepEqual(styleOrdinals({'archive:0':[0]},'archive',0,CATALOG_ARTICLES),[]);
});
test('candidate exact department, scope, photo, directed role, distinct role/family',()=>{
 const candidates=[p(1,'bottoms'),p(2,'shoes')];
 assert.deepEqual(validateStyleCandidates(seed,'active',ids,[1,2],candidates).map(x=>x.id),[ids[1],ids[2]]);
 for(const bad of [p(2,'tops'),p(2,'bottoms'),p(2,'accessories'),p(2,'shoes','seed-family'),p(2,'shoes','other','Men'),p(2,'shoes','other','Women',false),{...p(2,'shoes'),image:photo(ids[3])},p(3,'shoes')])
  assert.deepEqual(validateStyleCandidates(seed,'active',ids,[1,2],[candidates[0],bad]).map(x=>x.id),[ids[1]]);
 const dress={...p(0,'dresses_one_pieces'),productCode:'seed-family'};
 assert.deepEqual(validateStyleCandidates(dress,'active',ids,[1,2],candidates).map(x=>x.id),[ids[2]]);
});
test('private separate loader maps active to historical, caches bounded payload and never substitutes wrong scope',async()=>{
 const urls=[];const load=createStyleShelfLoader(async url=>{urls.push(url);return read(url)}),controller=new AbortController();
 const preview=async i=>p(i,i===1?'bottoms':i===2?'shoes':'jackets_coats','candidate-'+i,'Women',i!==3);
 assert.deepEqual(await load(seed,'pictured',preview,controller.signal),[]);assert.equal(urls.length,0);
 assert.deepEqual((await load(seed,'active',preview,controller.signal)).map(x=>x.id),[ids[1],ids[2]]);
 assert.deepEqual((await load(seed,'archive',preview,controller.signal)).map(x=>x.id),[ids[2],ids[3]]);assert.equal(urls.length,3);
});
test('abort stale variant after preview and missing style data fail closed',async()=>{
 const ctrl=new AbortController();const load=createStyleShelfLoader(read);const preview=async i=>{ctrl.abort();return p(i,'bottoms')};
 assert.deepEqual(await load(seed,'active',preview,ctrl.signal),[]);
 const missing=createStyleShelfLoader(async()=>{throw Error('not published')});
 assert.deepEqual(await missing(seed,'active',preview,new AbortController().signal),[]);
});

test('V5 adds ordinary bags only in directed source-defined role pairs',()=>{
 const dress=p(0,'dresses_one_pieces','seed-family'),bag=p(1,'bags_cases'),shoes=p(2,'shoes');
 assert.ok(eligibleStyleSeed(bag,'active'));
 assert.deepEqual(validateStyleCandidates(dress,'active',ids,[1,2],[bag,shoes]).map(x=>x.id),[ids[1],ids[2]]);
 assert.deepEqual(validateStyleCandidates(seed,'active',ids,[1],[bag]),[],'tops→bags not in approved directed map');
 const bagSeed=p(0,'bags_cases','seed-family');
 assert.deepEqual(validateStyleCandidates(bagSeed,'archive',ids,[1,2],[p(1,'tops'),p(2,'bottoms')]).map(x=>x.id),[ids[1],ids[2]]);
});
test('ordinary bag guards exclude specialist technology/context, unsupported attachments and false noun mentions',()=>{
 const bag=p(1,'bags_cases'),dress=p(0,'dresses_one_pieces','seed-family');
 for(const patch of [{description:'Bag in imitation leather. Includes a detachable shoulder bag.'},{description:'Laptop backpack with sleeve.'},{description:'Shoulder bag for sports training.'},{name:'Gym bag'},{description:'Shoulder bag with space for camera bag.'},{path:['fresh_bags_cases','fresh_bags_cases_phone_cases']}]){
  const risk={...bag,...patch};assert.equal(eligibleStyleSeed(risk,'active'),false);assert.deepEqual(validateStyleCandidates(dress,'active',ids,[1],[risk]),[]);
 }
 assert.equal(eligibleStyleSeed(p(1,'accessories'),'active'),false);
 assert.deepEqual(validateStyleCandidates(dress,'active',ids,[1],[p(1,'accessories')]),[]);
});
test('V5 explicit technical mismatches and specialist risk fail closed, expanded ordinary role words pass',()=>{
 const sport={...seed,description:'Sports top in fast-drying functional fabric.'};
 assert.deepEqual(validateStyleCandidates(sport,'active',ids,[1],[p(1,'shoes')]),[],'ordinary trainers do not establish performance pairing');
 const running={...p(1,'shoes'),description:'Running trainers in mesh.'};
 assert.deepEqual(validateStyleCandidates(sport,'active',ids,[1],[running]).map(x=>x.id),[ids[1]]);
 assert.equal(eligibleStyleSeed({...seed,name:'Maternity top'},'active'),false);
 assert.equal(eligibleStyleSeed({...p(0,'dresses_one_pieces'),description:'Wedding dress in lace.'},'active'),false);
 assert.ok(eligibleStyleSeed({...p(0,'shoes'),description:'Hi-tops in canvas.'},'active'));
 assert.ok(eligibleStyleSeed({...p(0,'jackets_coats'),description:'Trench in cotton.'},'active'));
});
