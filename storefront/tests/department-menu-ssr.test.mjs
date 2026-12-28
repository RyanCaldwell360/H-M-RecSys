import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {createRequire} from 'node:module';
import {gunzipSync} from 'node:zlib';
import {build} from 'esbuild';
import {createElement} from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {createBitSearch} from '../app/shop/bitset-search.ts';
import {blankFilters} from '../app/shop/model.ts';
const require=createRequire(import.meta.url);
test('actual SSR shell has direct department links and independent collapsed category controls on home and shop',async()=>{
 const {default:worker}=await import('../dist/server/index.js');
 for(const path of ['/','/shop?department=Women&assortment=archive']){
  const res=await worker.fetch(new Request('https://hm-for-you.test'+path,{headers:{accept:'text/html'}}),{ASSETS:{fetch:async()=>new Response('Not found',{status:404})}},{waitUntil(){},passThroughOnException(){}});
  assert.equal(res.status,200);assert.equal(res.headers.get('location'),null);
  const html=await res.text();
  for(const d of ['Women','Men','Divided','Kids','Baby','Sport']){
   assert.match(html,new RegExp('aria-label="Show '+d+' categories"[^>]*aria-expanded="false"'));
   assert.match(html,new RegExp('href="/shop\\?[^"]*department='+d+'[^"]*"'));
  }
  assert.match(html,/<a href="\/" aria-label="H&amp;M For You home"/);
  assert.match(html,/role="combobox"[^>]*aria-expanded="false"/);
  assert.doesNotMatch(html,/<section[^>]*id="retail-dept-menu"/);
 }
});
test('actual React server markup for loaded Women menu, scope guard and native exact links',async()=>{
 const source=new URL('../app/components/department-mega-menu.tsx',import.meta.url);
 const result=await build({entryPoints:[source.pathname],bundle:true,write:false,format:'cjs',platform:'node',jsx:'automatic',loader:{'.css':'empty'},external:['react','react/jsx-runtime']});
 const mod={exports:{}};new Function('require','module','exports',result.outputFiles[0].text)(require,mod,mod.exports);
 const Menu=mod.exports.DepartmentMegaMenu;
 const dataRoot=new URL('../public/data/shop-bits/',import.meta.url);
 const engine=createBitSearch(async n=>{const b=gunzipSync(await fs.readFile(new URL(n+'.gz',dataRoot)));return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)});
 const data=await engine.navigation('Women','assortment=active');
 const context={...blankFilters(),assortment:'active',q:'old query',values:{department:['Women'],colour:['Black']}};
 const html=renderToStaticMarkup(createElement(Menu,{department:'Women',data,context}));
 assert.match(html,/aria-label="Browse Women categories by product type"/);
 assert.match(html,/<strong>8,173 styles<\/strong>/);
 assert.match(html,/href="\/shop\?[^"]*assortment=active[^"]*category=fresh_bottoms_jeans[^"]*"|href="\/shop\?[^"]*category=fresh_bottoms_jeans[^"]*assortment=active[^"]*"/);
 assert.match(html,/aria-label="Jeans, 125 matching styles"/);
 assert.match(html,/<details[^>]*class="retail-mega-more-children"/);
 assert.doesNotMatch(html,/q=old|colour=Black|role="menu"/);
 const stale=renderToStaticMarkup(createElement(Menu,{department:'Women',data,context:{...context,assortment:'archive'}}));
 assert.match(stale,/Loading categories/);assert.doesNotMatch(stale,/8,173/);
});
