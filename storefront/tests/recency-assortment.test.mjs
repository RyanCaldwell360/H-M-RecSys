import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createIndex,parseFilters,evaluate,blankFilters,serializeFilters} from '../app/shop/model.ts';
const product=(id,props={})=>({id,name:'Test trousers',type:'Trousers',description:'Synthetic fixture',colour:'Black',colourFamily:'Black',department:'Women',appearance:'Solid',path:['pants'],facets:[],facetReviewed:true,...props});
const products=[product('0000000001',{recentPurchaseCount:2,observedPurchaseCount:2,lastObservedPurchase:'2020-09-22'}),product('0000000002'),product('0000000003',{recentPurchaseCount:1,observedPurchaseCount:1,lastObservedPurchase:'2020-08-24'})];
const data={schemaVersion:1,scope:{products:3,catalogSize:3,reviewedFacets:3,categoryAssigned:3,photos:0},nodes:[{id:'pants',label:'Pants',definition:'Test fixture',parent:null}],dimensions:[],products,assortment:{status:'complete',start:'2020-08-24',end:'2020-09-22',daysObserved:30,windowDays:30,observedArticleCount:2,transactionRows:3,note:'Historical proxy; not current stock'}};
const query=(index,params)=>evaluate(index,parseFilters(new URLSearchParams(params),index));
test('synthetic verified scope: recent by default and historical archive accessible',()=>{
 const index=createIndex(data);const recent=query(index,'');assert.equal(recent.results.length,2);assert.equal(recent.categoryTotal,2);assert.equal(recent.categoryCounts.pants,2);assert.equal(recent.facetCounts.department.Women,2);assert.ok(recent.results.every(p=>p.recentPurchaseCount>0));
 const archive=query(index,'assortment=archive');assert.equal(archive.results.length,3);assert.equal(archive.categoryCounts.pants,3);assert.equal(archive.facetCounts.department.Women,3);assert.equal(archive.results.some(p=>p.id==='0000000002'),true);
 assert.equal(query(index,'assortment=observed').results.length,2);assert.equal(query(index,'assortment=not-a-scope').results.length,2);
});
test('recent/archives keep exact query filters and URL scope',()=>{
 const index=createIndex(data);const f={...blankFilters(),category:'pants',q:'black pants',values:{department:['Women']},assortment:'archive'};
 assert.deepEqual(parseFilters(new URLSearchParams(serializeFilters(f)),index),f);assert.equal(query(index,serializeFilters(f)).results.length,3);assert.equal(query(index,serializeFilters({...f,assortment:'active'})).results.length,2);
});
test('saved older articles are findable and sample never pretends to be 30-day data',()=>{
 const index=createIndex(data);assert.equal(parseFilters(new URLSearchParams('saved=1'),index).assortment,'archive');assert.equal(query(index,'saved=1').results.length,3);assert.equal(query(index,'saved=1&assortment=active').results.length,2);
 const sample=createIndex({...data,assortment:{...data.assortment,status:'sample',daysObserved:7}});assert.equal(query(sample,'').results.length,3);assert.equal(query(sample,'assortment=active').results.length,3);assert.equal(parseFilters(new URLSearchParams('assortment=observed'),sample).assortment,'observed');
});
