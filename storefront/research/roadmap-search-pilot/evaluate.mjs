import fs from 'node:fs/promises';import path from 'node:path';import {fileURLToPath,pathToFileURL} from 'node:url';import {gunzipSync} from 'node:zlib';import {prepare,run,suggest,match} from './candidate.mjs';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.join(here,'../v12-baseline'),index=path.join(root,'public/data/shop-bits'),load=async f=>JSON.parse(await fs.readFile(f));
const {createBitSearch}=await import(pathToFileURL(path.join(root,'app/shop/bitset-search.ts')));
const engine=createBitSearch(async n=>{const b=gunzipSync(await fs.readFile(path.join(index,n+'.gz')));return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)});
const products=[];for(const f of (await fs.readdir(index)).filter(f=>/^products-.*\.json\.gz$/.test(f)))products.push(...JSON.parse(gunzipSync(await fs.readFile(path.join(index,f)))).map(prepare));
const active=products.filter(p=>p.recentPurchaseCount);
if(products.length!==105542||active.length!==28889)throw Error('snapshot mismatch');
const tasks=(await load(path.join(here,'../baseline/tasks.json'))).relevance_tasks,labels=(await load(path.join(here,'../baseline/source-support.json'))).labels;
const heldout=(await load(path.join(here,'holdout.json'))).relevance_tasks,hl=(await load(path.join(here,'holdout-labels.json'))).labels;
const baseline=(await load(path.join(here,'../baseline/v12-results.json'))).queries;
function score(r,label){
 const s=new Set(label.supported_articles),rel=r.results.slice(0,10).map(p=>Number(s.has(p.id))),n=rel.reduce((a,b)=>a+b,0),dcg=rel.reduce((a,b,i)=>a+b/Math.log2(i+2),0),ideal=Array.from({length:Math.min(10,label.support_families)},(_,i)=>1/Math.log2(i+2)).reduce((a,b)=>a+b,0);
 return {total:r.total,ndcg:ideal?dcg/ideal:null,supportedAt10:n/10,success:n>0,top10:r.results.slice(0,10).map(p=>({id:p.id,name:p.name,type:p.type,department:p.department,colour:p.colourFamily,supported:s.has(p.id)}))};
}
const diagnostics=tasks.map((t,i)=>{const r=run(products,t.query,t.scope);return {id:t.id,query:t.query,support:labels[t.id].support_families,baseline:{total:baseline[i].resultsTotal,ndcg:baseline[i].nDCG10,supportedAt10:baseline[i].supportedAt10,success:baseline[i].successAt10},candidate:score(r,labels[t.id]),parsed:r.parsed}});
const holdout=[];for(const t of heldout){const r=run(products,t.query,t.scope),b=await engine.search(new URLSearchParams({q:t.query}).toString());holdout.push({id:t.id,query:t.query,support:hl[t.id].support_families,baseline:score(b,hl[t.id]),candidate:score(r,hl[t.id]),parsed:r.parsed})}
function summary(rows){const out={n:rows.length,sourcePositive:rows.filter(r=>r.support).length};for(const side of ['baseline','candidate']){const positive=rows.filter(r=>r.support),mean=(field)=>positive.reduce((a,r)=>a+r[side][field],0)/positive.length;out[side]={nDCG:mean('ndcg'),P10:mean('supportedAt10'),success:mean('success'),zeroWithSupport:positive.filter(r=>!r[side].total).length,resultsWithoutSupport:rows.filter(r=>!r.support&&r[side].total).length}}return out}
const prefixes=['men','mens ','black h','swim','linen ','pad','women ','kids ','grey ','white b','high wa','crossb','nonexist'];
const suggestions=prefixes.map(prefix=>({prefix,values:suggest(active,prefix)}));
const fixtures=await load(path.join(here,'../baseline/cross-variant-traps.json'));
const traps=fixtures.map(x=>{const predicate=p=>p.colourFamily===x.colour&&(x.field==='appearance'?p.appearance===x.value:p.facets.some(f=>f.dimension===x.field&&f.value===x.value));const family=active.filter(p=>p.productCode===x.family);return {family:x.family,pass:!family.some(predicate),separate:family.some(p=>p.colourFamily===x.colour)&&family.some(p=>x.field==='appearance'?p.appearance===x.value:p.facets.some(f=>f.dimension===x.field&&f.value===x.value))}});
const result={summary:{diagnostics:summary(diagnostics),holdout:summary(holdout)},diagnostics,holdout,suggestions,traps};
await fs.writeFile(path.join(here,'results.json'),JSON.stringify(result,null,2));
console.log(JSON.stringify(result.summary,null,2));for(const r of [...diagnostics,...holdout].filter(r=>r.support&&(!r.candidate.total||r.candidate.ndcg<r.baseline.ndcg-.2)))console.log(r.id,r.query,r.support,r.baseline.ndcg,r.candidate.ndcg,r.candidate.total);
console.log('suggestions',JSON.stringify(suggestions));console.log('traps',traps.filter(r=>r.pass&&r.separate).length,'/',traps.length);
