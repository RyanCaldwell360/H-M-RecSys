import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {gzipSync} from 'node:zlib';
import {researchAssetsRoute} from '../worker/research-assets.ts';
const origin='https://hm-for-you.test',names=['agentic-study-5000.csv','agentic-pilot.csv','agentic-study-5000-items.json','agentic-study-5000-trace.json','taxonomy-comparison.json','agentic-pilot-trace.json'];
test('all six original research payloads survive gzip release storage exactly',async()=>{
 const ASSETS={fetch:async req=>{const p=new URL(req.url).pathname;assert(p.endsWith('.gz'));return new Response(gzipSync(await fs.readFile(path.join('public',p.slice(0,-3)))))}};
 for(const n of names){const url=origin+'/data/'+n,expected=await fs.readFile('public/data/'+n),r=await researchAssetsRoute(new Request(url),{ASSETS});assert.equal(r.status,200);assert.deepEqual(Buffer.from(await r.arrayBuffer()),expected);assert.equal(r.headers.get('content-length'),String(expected.length));}
});
test('transport predecoded data, HEAD, other routes, and method restrictions',async()=>{
 const raw=Buffer.from('{"test":true}'),ASSETS={fetch:async()=>new Response(raw)},url=origin+'/data/taxonomy-comparison.json';
 assert.deepEqual(Buffer.from(await (await researchAssetsRoute(new Request(url),{ASSETS})).arrayBuffer()),raw);
 const head=await researchAssetsRoute(new Request(url,{method:'HEAD'}),{ASSETS});assert.equal(head.status,200);assert.equal((await head.arrayBuffer()).byteLength,0);
 assert.equal((await researchAssetsRoute(new Request(url,{method:'PUT'}),{ASSETS})).status,405);
 assert.equal(await researchAssetsRoute(new Request(origin+'/_hm/photo/other'),{ASSETS}),null);
 assert.equal((await researchAssetsRoute(new Request(url),{ASSETS:{fetch:async()=>new Response(null,{status:404})}})).status,503);
});
test('decoded payload bound rejects oversized or malformed data',async()=>{
 const url=origin+'/data/taxonomy-comparison.json';
 const ASSETS={fetch:async()=>new Response(gzipSync(Buffer.alloc(4*1024*1024+1)))};
 assert.equal((await researchAssetsRoute(new Request(url),{ASSETS})).status,503);
 assert.equal((await researchAssetsRoute(new Request(url),{ASSETS:{fetch:async()=>new Response(Uint8Array.of(31,139,0))}})).status,503);
});
