import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {gunzipSync} from 'node:zlib';
import {createBitSearch} from '../app/shop/bitset-search.ts';
import {blankFilters,createIndex,parseFilters} from '../app/shop/model.ts';
import {browseDepartment,departments} from '../app/shop/navigation.ts';
import {buildMegaMenu,freshMegaCategoryURL,megaMenuScope,megaMenuResolvedScope,megaMenuScopeLabel} from '../app/shop/mega-menu.ts';
const root=new URL('../public/data/shop-bits/',import.meta.url);
const load=async n=>{const b=gunzipSync(await fs.readFile(new URL(n+'.gz',root)));return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)};
const engine=createBitSearch(load);
const scopes=['active','archive','pictured','observed'];
const inScope=(p,s)=>s==='archive'||(s==='active'?!!p.recentPurchaseCount:s==='pictured'?!!p.image:!!p.observedPurchaseCount);
function oracle(products,d,scope){
 const all=new Set(),category=new Map();
 for(const p of products){if(p.department!==d||!inScope(p,scope))continue;
  const family=p.productCode??p.id;all.add(family);
  for(const id of p.path.length?p.path:['__uncategorized']){let s=category.get(id);if(!s){s=new Set();category.set(id,s)}s.add(family)}
 }
 return {total:all.size,counts:new Map([...category].map(([id,v])=>[id,v.size]))};
}
test('fresh mega-menu link retains historical scope + hovered department and exact taxonomy node, clears stale filters without changing sidebar behavior',async()=>{
 const m=await engine.meta(),index={...createIndex({...m,products:[]}),fields:m.fields};
 for(const scope of scopes){
  const old={...blankFilters(),q:'black jeans',category:'fresh_bottoms_jeans',sort:'name',assortment:scope,values:{department:['Women'],colour:['Black'],material:['cotton']}};
  assert.equal(megaMenuScope(old),scope);assert.ok(megaMenuScopeLabel(scope));
  for(const d of ['Women','Men','Sport']){
   const cat='fresh_tops';
   const href=freshMegaCategoryURL(old,d,cat),f=parseFilters(new URLSearchParams(href.split('?')[1]),index);
   assert.deepEqual(f,{...blankFilters(),assortment:scope==='observed'?'active':scope,values:{department:[d]},category:cat});
  }
  assert.deepEqual(browseDepartment(old,'Women','fresh_tops'),{...old,category:'fresh_tops'},'existing sidebar browse must keep selected fields');
 }
 assert.equal(megaMenuScope(blankFilters()),'active');assert.equal(megaMenuResolvedScope({...blankFilters(),assortment:'observed'},{department:'Women',assortment:'active',nodes:[],categoryCounts:{},total:0}),'active');assert.equal(megaMenuResolvedScope({...blankFilters(),assortment:'pictured'},{department:'Women',assortment:'active',nodes:[],categoryCounts:{},total:0}),undefined);
});
test('all 6 departments and 4 scopes: every root and child exact matching family count by independent article oracle, no empty links',async()=>{
 const all=[];
 for(const f of (await fs.readdir(root)).filter(x=>/^products-\d+\.json\.gz$/.test(x)))all.push(...JSON.parse(gunzipSync(await fs.readFile(new URL(f,root)))));
 assert.equal(all.length,105542);
 for(const d of departments)for(const scope of scopes){
  const context={...blankFilters(),assortment:scope,values:{department:[d],colour:['Black']},q:'old search',category:'fresh_bottoms'};
  const data=await engine.navigation(d,'assortment='+scope+'&q=old&colour=Black');
  const resolved=megaMenuResolvedScope(context,data);assert.ok(resolved);const exact=oracle(all,d,resolved),menu=buildMegaMenu(d,data),nodes=new Map(data.nodes.map(n=>[n.id,n]));
  assert.equal(menu.total,exact.total,d+' '+scope);
  assert.ok(menu.groups.length<=8);
  const rootIds=[...menu.groups.map(g=>g.root.id),...menu.more.filter(x=>x.id!=='__uncategorized').map(x=>x.id)];
  const actualRoots=data.nodes.filter(n=>!n.parent&&data.categoryCounts[n.id]>0).map(n=>n.id).sort();
  assert.deepEqual(rootIds.sort(),actualRoots);
  const rendered=[];
  for(const g of menu.groups){
   rendered.push(g.root,...g.children,...g.moreChildren);
   assert.ok(g.children.length<=5);
   assert.deepEqual([...g.children,...g.moreChildren].map(x=>x.id).sort(),data.nodes.filter(n=>n.parent===g.root.id&&data.categoryCounts[n.id]>0).map(x=>x.id).sort());
   assert.ok(g.children.concat(g.moreChildren).every(x=>nodes.get(x.id).parent===g.root.id));
  }
  rendered.push(...menu.more);
  assert.equal(new Set(rendered.map(x=>x.id)).size,rendered.length);
  for(const l of rendered){
   assert.ok(l.count>0);assert.equal(l.count,exact.counts.get(l.id),d+' '+scope+' '+l.id);assert.ok(!l.label.startsWith('fresh_'));
   const params=new URLSearchParams(freshMegaCategoryURL({...context,assortment:resolved},d,l.id).split('?')[1]);
   assert.equal(params.get('assortment'),resolved);assert.equal(params.get('department'),d);assert.equal(params.get('category'),l.id);assert.equal(params.has('q'),false);assert.equal(params.has('colour'),false);
  }
  assert.equal(menu.more.some(l=>l.id==='__uncategorized'),exact.counts.has('__uncategorized'));
 }
});
test('linked live engine results equal displayed counts for representative root/child links and real assay scope',async()=>{
 for(const [d,scope,node] of [['Women','active','fresh_bottoms_jeans'],['Women','archive','fresh_bottoms_jeans'],['Men','active','fresh_tops_shirts_blouses'],['Kids','pictured','fresh_tops'],['Baby','active','fresh_outfit_sets'],['Sport','active','fresh_tops_sports_tops'],['Divided','archive','fresh_dresses_one_pieces_dresses']]){
  const menu=buildMegaMenu(d,await engine.navigation(d,'assortment='+scope));
  const l=[...menu.groups.flatMap(g=>[g.root,...g.children,...g.moreChildren]),...menu.more].find(x=>x.id===node);assert.ok(l,d+' '+node);
  const url=freshMegaCategoryURL({...blankFilters(),assortment:scope,q:'irrelevant',values:{department:[d],colour:['Black']}},d,l.id),r=await engine.search(url.split('?')[1]);
  assert.equal(r.total,l.count,d+' '+scope+' '+l.id);
  for(const a of r.results){assert.equal(a.department,d);assert.ok(a.path.includes(node));assert.ok(inScope(a,scope))}
 }
});
test('primary order and labels are shopping-oriented, short tails stay discoverable, no technical ids exposed',async()=>{
 const women=buildMegaMenu('Women',await engine.navigation('Women','assortment=active'));
 assert.deepEqual(women.groups.slice(0,4).map(g=>g.root.label),['Tops','Bottoms','Dresses & one-pieces','Jackets & Coats']);
 assert.equal(women.groups[1].children[0].label,'Jeans');assert.equal(women.groups[1].children[1].label,'Pants & trousers');
 assert.ok(women.groups.some(g=>g.moreChildren.length>0));assert.ok(women.more.some(g=>g.id==='fresh_swimwear'));
 const sport=buildMegaMenu('Sport',await engine.navigation('Sport','assortment=active'));assert.equal(sport.groups[0].children[0].label,'Sports Tops');
 const empty=buildMegaMenu('Women',{department:'Women',assortment:'active',nodes:[],categoryCounts:{},total:0});assert.deepEqual(empty,{groups:[],more:[],total:0});
 const stale=buildMegaMenu('Women',{department:'Men',assortment:'active',nodes:[],categoryCounts:{},total:10});assert.deepEqual(stale,{groups:[],more:[],total:0});
});
test('menu content native browse links, direct scope guard, disclosure, responsive touch targets and no technical tag role',async()=>{
 const component=await fs.readFile(new URL('../app/components/department-mega-menu.tsx',import.meta.url),'utf8');
 const css=await fs.readFile(new URL('../app/components/department-mega-menu.css',import.meta.url),'utf8');
 assert.match(component,/megaMenuResolvedScope\(context,data\)/);assert.match(component,/href=\{freshMegaCategoryURL/);assert.match(component,/<details/);assert.match(component,/More categories/);assert.match(component,/Counts reflect distinct product styles, not stock/);assert.doesNotMatch(component,/role="menu"|preventDefault/);
 assert.match(css,/repeat\(4,minmax\(0,1fr\)\)/);assert.match(css,/min-height:44px/);assert.match(css,/focus-visible/);
});
