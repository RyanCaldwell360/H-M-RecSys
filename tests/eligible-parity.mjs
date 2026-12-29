import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {gunzipSync} from 'node:zlib';
import {createBitSearch} from '../app/shop/bitset-search.ts';
import {inferSemanticIntent} from '../app/shop/semantic-browser/intent.mjs';
import {createBrowserSemanticSearch} from '../app/shop/semantic-browser/adapter.mjs';
const load=async n=>{const b=gunzipSync(await fs.readFile(path.join(process.cwd(),'public/data/shop-bits',n+'.gz')));return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)};
const make=()=>createBitSearch(load),newEngine=make(),oldEngine=make();delete oldEngine.semanticEligible;
const fetchAsset=async n=>new Response(await fs.readFile(path.join(process.cwd(),'public/data/semantic-stage',n)));
const compareFetch=process.env.HM_COMPACT_ASSET_ROOT?async n=>new Response(await fs.readFile(path.join(process.env.HM_COMPACT_ASSET_ROOT,n))):fetchAsset;
const old=createBrowserSemanticSearch(oldEngine,fetchAsset),fresh=createBrowserSemanticSearch(newEngine,compareFetch);
let tests=0,positive=0;
for(const src of [process.env.HM_W5F_FIXTURE??'../../w5f/frozen.json',process.env.HM_W5J_FIXTURE??'../../w5j/frozen.json'])for(const t of JSON.parse(await fs.readFile(src,'utf8')).tasks){
 const q=new URLSearchParams({q:t.query,assortment:'active',...t.filters}).toString();const a=await old.search(q),b=await fresh.search(q);assert.deepEqual(b,a,t.id);tests++;
 const intent=inferSemanticIntent(t.query,{});
 if(intent.gate){const p=await fresh.planWithState(t.query);const ids=[...new Set([...(p.plan?.rank??[]),...a.results.slice(0,10).map(x=>x.id),'0000000000'])];const exact=[];for(const id of ids){const row=await oldEngine.item(id);if(row?.id===id&&row.type===intent.type&&row.recentPurchaseCount>0&&Object.entries(intent.filters).every(([k,v])=>row[k==='colour'?'colourFamily':k]===v))exact.push(id)}
 assert.deepEqual(await newEngine.semanticEligible(ids,intent.type,intent.filters),exact,t.id);positive++;}
}
console.log(JSON.stringify({exactResponseParity:tests,bitsetVsRecordEligibility:positive}));
