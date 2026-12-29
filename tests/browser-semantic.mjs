import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {gunzipSync} from 'node:zlib';
import {createBitSearch} from '../app/shop/bitset-search.ts';
import {createBrowserSemanticSearch} from '../app/shop/semantic-browser/adapter.mjs';
const engine=createBitSearch(async n=>{let b=gunzipSync(await fs.readFile(path.join(process.cwd(),'public/data/shop-bits',n+'.gz')));return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)});
const assets=[];const browser=createBrowserSemanticSearch(engine,async n=>{assets.push(n);return new Response(await fs.readFile(path.join(process.cwd(),'public/data/semantic-stage',n)))});
const q=(text,extra={})=>new URLSearchParams({q:text,assortment:'active',...extra}).toString();
let initial=await browser.search('assortment=active');assert.equal(initial.total,15040);assert.equal(assets.length,0);
let a=await browser.search(q("women's long sleeve wrap blouse"));assert.equal(a.total,11);assert.equal(a.facetCounts.colour.Black,4);assert(a.semanticExpanded);
let b=await browser.search(q("women's long sleeve wrap blouse",{colour:'Black'}));assert.equal(b.total,4);assert(b.results.every(p=>p.colourFamily==='Black'));
let c=await browser.search(q('white lace padded underwired bra')),d=await browser.search(q('white lace padded underwired bra'),36);assert.equal(c.total,43);assert.equal(new Set([...c.results,...d.results].map(p=>p.productCode||p.id)).size,43);
let e=await browser.search(q("women's floral wrap mini dress"));assert.equal(e.total,10);
let f=await browser.search(q("women's floral wrap mini dress",{mode:'text'}));assert.equal(f.total,0);
let g=await browser.search(q('black jeans'));assert.equal(g.semanticExpanded,undefined);
assert.equal(assets.filter(n=>n==='manifest.json').length,1);
console.log(JSON.stringify({status:'pass',assertions:14,assets:assets.length,initialNativeFetches:0,semanticAssetNames:assets},null,2))
