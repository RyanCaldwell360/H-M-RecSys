import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {gunzipSync} from 'node:zlib';
import {createBitSearch} from '../app/shop/bitset-search.ts';
import {blankFilters,createIndex,parseFilters,serializeFilters,ancestors} from '../app/shop/model.ts';
import {browseDepartment,browseURL,contextualFacetOrder,departmentSearch,departments,isDepartmentLanding,prioritizeFacets,quickDepartmentNodes,positiveRoots,singleDepartment} from '../app/shop/navigation.ts';
const base=new URL('../public/data/shop-bits/',import.meta.url),load=async n=>{const bytes=gunzipSync(await readFile(new URL(n+'.gz',base)));return bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength)};
const engine=createBitSearch(load);
const fixture=JSON.parse(await readFile(new URL('../research/roadmap-m2/m2-navigation-map.json',import.meta.url),'utf8')).validationFixtures;
test('department navigation URLs preserve scope, distinguish clean new browse and same-dept category context',async()=>{
 const m=await engine.meta(),index={...createIndex({...m,products:[]}),fields:m.fields};
 const f={q:'black high-waist jeans',category:'fresh_bottoms_jeans',values:{department:['Women'],colour:['Black'],material:['cotton']},sort:'name',assortment:'archive'};
 assert.equal(singleDepartment(f),'Women');assert.equal(isDepartmentLanding(f),false);
 const men=browseDepartment(f,'Men');assert.deepEqual(men,{...blankFilters(),assortment:'archive',values:{department:['Men']}});
 assert.equal(isDepartmentLanding(men),true);assert.equal(isDepartmentLanding(men,true),false);
 const within=browseDepartment(f,'Women','fresh_bottoms_trousers');assert.deepEqual(within,{...f,category:'fresh_bottoms_trousers'});
 const url=browseURL(f,'Women','fresh_bottoms_trousers');assert.deepEqual(parseFilters(new URLSearchParams(url.split('?')[1]),index),within);
 assert.deepEqual(parseFilters(new URLSearchParams(serializeFilters(f)),index),f,'old deep link reconstructs context exactly');
 assert.deepEqual(departmentSearch(f,' black high-waist jeans '),{...blankFilters(),q:'black high-waist jeans',assortment:'archive',values:{department:['Women']}});
 const multi={...f,values:{...f.values,department:['Women','Men']}};assert.equal(singleDepartment(multi),undefined);assert.deepEqual(departmentSearch(multi,'linen trousers').values,{department:['Women','Men']});
});
test('all configured links are valid taxonomy nodes and exact family counts in both scopes',async()=>{
 const m=await engine.meta(),all=Object.keys(fixture);assert.deepEqual(all,departments);
 assert.equal(m.productScope.active,15040);assert.equal(m.productScope.archive,47224);assert.equal(m.scope.products,105542);assert.equal(m.scope.photos,105100);
 for(const dep of departments)for(const scope of ['active','archive']){
  const nav=await engine.navigation(dep,'assortment='+scope),source=fixture[dep];
  assert.equal(nav.total,source.department[scope],dep+' '+scope);assert.equal(nav.assortment,scope);
  assert.deepEqual(quickDepartmentNodes(dep,nav.nodes,nav.categoryCounts).map(n=>n.id),source.quickLinks.map(v=>v.id));
  for(const link of source.quickLinks){assert.equal(nav.categoryCounts[link.id],link[scope],dep+' '+link.id+' '+scope);assert.equal(nav.nodes.find(n=>n.id===link.id).label,link.label)}
  assert.ok(positiveRoots(nav.nodes,nav.categoryCounts).every(n=>!n.parent&&nav.categoryCounts[n.id]>0));
 }
 const active=await engine.navigation('Women','assortment=active'),other=await engine.navigation('Women','assortment=active&q=red&colour=Red');
 assert.deepEqual(other,active,'new department menu counts must ignore incidental old query/facets');
 const union=await engine.search('department=Women&department=Men');assert.ok(union.total<=fixture.Women.department.active+fixture.Men.department.active);
});
test('entrypoint navigation and contextual facets: Women Jeans and Sport Sports Tops preserve exact variant constraints',async()=>{
 const m=await engine.meta(),idx={...createIndex({...m,products:[]}),fields:m.fields};
 const women=browseDepartment({...blankFilters(),assortment:'active'},'Women'),jeans=browseDepartment(women,'Women','fresh_bottoms_jeans');
 let r=await engine.search(serializeFilters(jeans));assert.equal(r.total,125);
 assert.deepEqual(contextualFacetOrder(ancestors(idx,jeans.category),'Women').slice(0,5),['rise','leg_shape','fit','hem_length','fabric']);
 assert.equal((await engine.search(serializeFilters({...jeans,assortment:'archive'}))).total,243);
 const red={...jeans,values:{...jeans.values,colour:['Red']}},matched=await engine.search(serializeFilters(red));
 for(const p of matched.results){assert.equal(p.department,'Women');assert.ok(p.path.includes('fresh_bottoms_jeans'));assert.equal(p.colourFamily,'Red');assert.ok(p.recentPurchaseCount>0);for(const o of matched.cardOptions[p.id]){const v=await engine.preview(o.ordinal);assert.equal(v.department,'Women');assert.ok(v.path.includes('fresh_bottoms_jeans'));assert.equal(v.colourFamily,'Red');assert.ok(v.recentPurchaseCount>0)}}
 const sport=browseDepartment({...jeans,assortment:'archive'},'Sport');assert.equal(sport.assortment,'archive');assert.equal(sport.category,'');
 const tops=browseDepartment(sport,'Sport','fresh_tops_sports_tops');
 assert.equal((await engine.search(serializeFilters(tops))).total,416);
 assert.equal((await engine.search(serializeFilters({...tops,assortment:'active'}))).total,112);
 assert.equal(contextualFacetOrder(ancestors(idx,tops.category),'Sport')[0],'performance');
 assert.equal(contextualFacetOrder([], 'Sport')[0],'performance');
 assert.equal((await engine.search(serializeFilters(browseDepartment(women,'Women','fresh_bottoms_jeans')))).total,125,'restoring earlier context restores count');
});
test('selected zero-value filters remain pinned and all other relevant fields remain reachable',()=>{
 const fields=['department','colour','rise','fit','material','fabric','appearance','lining','waist_adjustment','leg_shape','closure'].map(id=>({id,label:id,values:[{id:'sample',label:'Sample'}]}));
 const counts=Object.fromEntries(fields.map(f=>[f.id,{sample:f.id==='lining'?0:1}]));
 const order=['rise','leg_shape','fit','fabric','appearance','material'];
 const chosen=prioritizeFacets(fields,order,counts,{}, {lining:['sample']});
 assert.deepEqual(chosen.primary.map(f=>f.id),['department','colour']);
 assert.deepEqual(chosen.pinned.map(f=>f.id),['lining']);
 assert.deepEqual(chosen.preferred.map(f=>f.id),order.slice(0,5));
 assert.ok(chosen.more.some(f=>f.id==='material'));assert.ok(chosen.more.some(f=>f.id==='closure'));
 const deepest=contextualFacetOrder([{id:'fresh_bottoms'},{id:'fresh_bottoms_jeans'},{id:'some-descendant'}],'Women');
 assert.equal(deepest[0],'rise');assert.equal(deepest[1],'leg_shape');
});
