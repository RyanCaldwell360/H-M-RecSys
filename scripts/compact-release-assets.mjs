/** Fit the private hosting package without deleting catalog/media/source data.
 * Run after build, only on generated dist/client, never on public source. */
import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
import {gzipSync,gunzipSync} from 'node:zlib';
import {supportedSemanticTypes} from '../app/shop/semantic-browser/intent.mjs';
const root=path.resolve('dist/client'),dir=path.join(root,'data','semantic-stage');
const manifestPath=path.join(dir,'manifest.json'),manifest=JSON.parse(await fs.readFile(manifestPath,'utf8'));
const keep=new Set(supportedSemanticTypes);for(const t of keep)assert(manifest.shards[t],t);
let removed=0,bytes=0;
for(const [t,s] of Object.entries(manifest.shards)){
 if(keep.has(t))continue;
 for(const f of [s.file,s.meta]){assert(/^[0-9a-f]{16}\.(bin|json)\.gz$/.test(f));const p=path.join(dir,f);bytes+=(await fs.stat(p)).size;await fs.unlink(p);removed++}
 delete manifest.shards[t];
}
await fs.writeFile(manifestPath,JSON.stringify(manifest));
// This pre-bitset legacy export is used only by offline source scripts; no
// deployed app imports/links it. Retain the original in source and backup.
const legacy=path.join(root,'data','shop-catalog.json'); if(await fs.stat(legacy).catch(()=>null)){bytes+=(await fs.stat(legacy)).size;await fs.unlink(legacy)}
// Preserve exact original research payloads and URLs through the bounded
// read-only researchAssetsRoute. Keep raw files in source, not deploy archive.
for(const name of ['agentic-study-5000.csv','agentic-pilot.csv','agentic-study-5000-items.json','agentic-study-5000-trace.json','taxonomy-comparison.json','agentic-pilot-trace.json']){
 const file=path.join(root,'data',name),raw=await fs.readFile(path.join('public/data',name)),out=gzipSync(raw,{level:9,mtime:0});
 assert.deepEqual(gunzipSync(out),raw);bytes+=raw.length-out.length;await fs.writeFile(file+'.gz',out);await fs.unlink(file).catch(e=>{if(e.code!=='ENOENT')throw e});
}
// Original OG PNG remains in repository; equivalent lossless webp is linked.
const oldOG=path.join(root,'og.png');if(await fs.stat(oldOG).catch(()=>null)){bytes+=(await fs.stat(oldOG)).size;await fs.unlink(oldOG)}
let total=0;for(const f of await fs.readdir(path.resolve('dist'),{recursive:true,withFileTypes:true}))if(f.isFile())total+=(await fs.stat(path.join(f.parentPath,f.name))).size;
console.log(JSON.stringify({semanticTypes:Object.keys(manifest.shards).length,unusedSemanticAssets:removed,approxSavedBytes:bytes,totalExpandedBytes:total,maxBytes:256*1024*1024}));assert(total<256*1024*1024,'Expanded archive exceeds host limit');
