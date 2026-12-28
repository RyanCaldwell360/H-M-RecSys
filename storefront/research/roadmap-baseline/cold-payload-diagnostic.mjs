/** Supplementary exact cold-payload decomposition; does not change frozen tasks. */
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';
const here=path.dirname(fileURLToPath(import.meta.url)), root=path.resolve(process.argv[2]??path.join(here,'v12'));
const {createBitSearch}=await import(pathToFileURL(path.join(root,'app/shop/bitset-search.ts')));
const queries=['','black high waist jeans','blue dress','rib-knit cardigan','mens hoodie'],rows=[];
for(const q of queries){
 const buckets={},files={};
 const e=createBitSearch(async n=>{
  const key=n.startsWith('tokens-')?'tokenPostings':n.startsWith('products-')?'articleDetails':n;
  if(!buckets[key])buckets[key]=0,files[key]=0;
  const b=await fs.readFile(path.join(root,'public/data/shop-bits',n+'.gz'));buckets[key]+=b.byteLength;files[key]++;
  const z=gunzipSync(b);return z.buffer.slice(z.byteOffset,z.byteOffset+z.byteLength)
 });
 const start=performance.now(),r=await e.search(q?new URLSearchParams({q}).toString():'');
 rows.push({q,total:r.total,returned:r.results.length,elapsedMs:performance.now()-start,compressedBytes:Object.values(buckets).reduce((a,b)=>a+b,0),bucketBytes:buckets,bucketFileReads:files})
}
await fs.writeFile(path.join(here,'cold-payload-diagnostic.json'),JSON.stringify({method:'New engine per query, local compressed file bytes and measured read/decompress/runtime, not browser transfer or disk cache cold',rows},null,2)+'\n');
console.log(JSON.stringify(rows,null,2));
