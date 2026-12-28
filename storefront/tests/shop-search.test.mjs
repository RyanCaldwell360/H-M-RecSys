import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile,access} from 'node:fs/promises';
import {createIndex,blankFilters,evaluate,ancestors,parseFilters,serializeFilters,toggleValue} from '../app/shop/model.ts';
const data=JSON.parse(await readFile(new URL('../public/data/shop-catalog.json',import.meta.url),'utf8'));
const index=createIndex(data);
const findNode=(label,parent)=>data.nodes.find(n=>n.label===label&&(parent===undefined||n.parent===parent));
test('shop index preserves frozen assignments, distinct IDs and true coverage',async()=>{
 assert.deepEqual(data.scope,{products:5517,catalogSize:105542,reviewedFacets:1520,categoryAssigned:5511,photos:20});
 assert.equal(new Set(data.products.map(p=>p.id)).size,5517);
 assert.equal(data.nodes.length,390);assert.equal(data.dimensions.length,15);
 assert.equal(data.products.filter(p=>p.facetReviewed).length,1520);
 assert.equal(data.products.filter(p=>p.path.length).length,5511);
 const photos=data.products.filter(p=>p.image);assert.equal(photos.length,20);
 for(const p of data.products){
   assert.deepEqual(ancestors(index,p.path.at(-1)).map(n=>n.id),p.path);
   if(!p.facetReviewed)assert.equal(p.facets.length,0);
   for(const f of p.facets){assert.ok(index.dims.get(f.dimension)?.values.some(v=>v.id===f.value));assert.ok(f.evidence);}
 }
 for(const p of photos)await access(new URL('../public'+p.image,import.meta.url));
});
test('category parent includes descendants, six uncategorized still discoverable',()=>{
 const e=evaluate(index,blankFilters());assert.equal(e.results.length,5517);assert.equal(e.categoryCounts.__uncategorized,6);
 const root=findNode('Bottoms',null);const res=evaluate(index,{...blankFilters(),category:root.id});
 assert.ok(res.results.length>900);assert.equal(res.results.length,e.categoryCounts[root.id]);
 assert.ok(res.results.every(p=>p.path[0]===root.id));
 assert.equal(evaluate(index,{...blankFilters(),category:'__uncategorized'}).results.length,6);
});
test('real shopper queries and synonyms return relevant source or learned matches',()=>{
 for(const q of ['black jeans','cotton shirts','linen trousers','puff sleeve dress','black high-waist jeans','wool cardigan']){
  const r=evaluate(index,{...blankFilters(),q}).results;assert.ok(r.length>0,q);assert.ok(r.length<1000,q);
 }
 const a=evaluate(index,{...blankFilters(),q:'linen trousers'}).results.map(x=>x.id);
 const b=evaluate(index,{...blankFilters(),q:'linen pants'}).results.map(x=>x.id);
 assert.deepEqual(a,b);
 assert.equal(evaluate(index,{...blankFilters(),q:'not-a-real-product-xyz789'}).results.length,0);
});
test('facet values are OR within dimension, AND between dimensions; unknowns never pass',()=>{
 let f={...blankFilters(),category:'fresh_tops'};
 f=toggleValue(f,'material','cotton');f=toggleValue(f,'material','wool');f=toggleValue(f,'department','Women');
 const e=evaluate(index,f);assert.ok(e.results.length>0);
 assert.ok(e.results.every(p=>p.department==='Women'&&p.path.includes('fresh_tops')&&p.facetReviewed&&p.facets.some(x=>x.dimension==='material'&&['cotton','wool'].includes(x.value))));
 const manual=data.products.filter(p=>p.path.includes('fresh_tops')&&p.department==='Women'&&p.facets.some(x=>x.dimension==='material'&&x.value==='cotton')).length;
 assert.equal(e.facetCounts.material.cotton,manual);
 assert.equal(e.categoryCounts.fresh_tops,e.results.length);
 assert.equal(e.reviewed,e.results.length);
 const noMaterial=evaluate(index,{...blankFilters(),category:'fresh_tops'}).results;
 assert.ok(noMaterial.some(p=>!p.facetReviewed));
});
test('shareable URL round trips category, multi-select and text, drops unknown options',()=>{
 const f={q:'blue jeans',category:'fresh_bottoms',values:{department:['Women','Men'],material:['cotton']},sort:'name'};
 assert.deepEqual(parseFilters(new URLSearchParams(serializeFilters(f)),index),f);
 const bad=parseFilters(new URLSearchParams('category=missing&material=imaginary&department=Women&department=Women'),index);
 assert.equal(bad.category,'');assert.deepEqual(bad.values,{department:['Women']});
});
test('sort name A–Z and removal/clear reset counts',()=>{
 let f=toggleValue(blankFilters(),'department','Women');const result=evaluate(index,{...f,sort:'name'}).results;
 assert.ok(result.every((p,i)=>i===0||result[i-1].name.localeCompare(p.name)<=0));
 assert.equal(evaluate(index,toggleValue(f,'department','Women')).results.length,5517);
});

test('sample assortment never masquerades as complete 30-day inventory',()=>{
 assert.equal(data.assortment.status,'sample');assert.equal(data.assortment.daysObserved,7);
 assert.equal(data.assortment.transactionRows,8784);assert.equal(data.assortment.observedArticleCount,20);
 const archive=evaluate(index,blankFilters()).results;
 const observed=evaluate(index,{...blankFilters(),assortment:'observed'}).results;
 const pictured=evaluate(index,{...blankFilters(),assortment:'pictured'}).results;
 assert.equal(archive.length,5517);assert.equal(observed.length,20);assert.equal(pictured.length,20);
 assert.equal(observed.reduce((n,p)=>n+p.observedPurchaseCount,0),8784);
 assert.ok(pictured.every(p=>p.image&&p.path.length&&p.facetReviewed));
 assert.equal(evaluate(index,{...blankFilters(),assortment:'active'}).results.length,5517);
 assert.notEqual(parseFilters(new URLSearchParams('assortment=active'),index).assortment,'active');
});
test('only a separately confirmed complete transaction source enables active defaults',()=>{
 const fixture={...data,assortment:{...data.assortment,status:'complete',daysObserved:30},products:data.products.map((p,i)=>({...p,recentPurchaseCount:i<3?1:0}))};
 const ready=createIndex(fixture);assert.equal(evaluate(ready,blankFilters()).results.length,3);
 assert.equal(evaluate(ready,{...blankFilters(),assortment:'archive'}).results.length,5517);
 assert.equal(parseFilters(new URLSearchParams(),ready).assortment,'active');
 assert.equal(parseFilters(new URLSearchParams('assortment=archive'),ready).assortment,'archive');
});
