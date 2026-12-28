/** Compare exact deployed-style M4 bitset engine with frozen v12 on consumed
 * holdout and pre-implementation disjoint source-support smoke. No query tuning. */
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {gunzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(here,'../..'),parent=path.dirname(root);
const source=JSON.parse(await fs.readFile(path.join(here,'fresh-tasks.json'),'utf8'));
const labels=JSON.parse(await fs.readFile(path.join(here,'fresh-labels.json'),'utf8'));
const holdout=JSON.parse(await fs.readFile(path.join(parent,'search-pilot/holdout.json'),'utf8')),holdLabels=JSON.parse(await fs.readFile(path.join(parent,'search-pilot/holdout-labels.json'),'utf8'));
const sha=b=>createHash('sha256').update(b).digest('hex');
if(labels.tasks_sha256!==sha(await fs.readFile(path.join(here,'fresh-tasks.json')))||holdLabels.tasks_sha256!==sha(await fs.readFile(path.join(parent,'search-pilot/holdout.json'))))throw Error('Frozen source label mismatch');
async function make(dir){const {createBitSearch}=await import(pathToFileURL(path.join(dir,'app/shop/bitset-search.ts')));return createBitSearch(async name=>{const x=gunzipSync(await fs.readFile(path.join(dir,'public/data/shop-bits',name+'.gz')));return x.buffer.slice(x.byteOffset,x.byteOffset+x.byteLength)})}
const old=await make(path.join(parent,'v12-baseline')),candidate=await make(root);
function metric(result,lab){
 const set=new Set(lab.supported_articles),top=result.results.slice(0,10),rel=top.map(x=>Number(set.has(x.id)));
 const denom=Array.from({length:Math.min(10,lab.support_families)},(_,i)=>1/Math.log2(i+2)).reduce((a,b)=>a+b,0),dcg=rel.reduce((a,b,i)=>a+b/Math.log2(i+2),0);
 return {total:result.total,ndcg:denom?dcg/denom:null,p10:rel.reduce((a,b)=>a+b,0)/10,match:rel.some(Boolean),wrongScope:top.some(x=>!x.recentPurchaseCount),duplicateFamily:new Set(top.map(x=>x.productCode)).size!==top.length,ids:top.map(p=>p.id),interpretation:result.interpretation??null}
}
async function evaluate(tasks,labels){
 const rows=[];for(const q of tasks){
  const lab=labels[q.id],params=new URLSearchParams({q:q.query,assortment:q.scope??'active'}).toString();
  const [a,b]=await Promise.all([old.search(params),candidate.search(params)]);
  rows.push({id:q.id,query:q.query,supportFamilies:lab.support_families,baseline:metric(a,lab),candidate:metric(b,lab)});
 }
 const mean=a=>a.length?a.reduce((x,y)=>x+y,0)/a.length:null;
 const summary={positive:rows.filter(r=>r.supportFamilies>0).length};
 for(const key of ['baseline','candidate']){const positive=rows.filter(r=>r.supportFamilies>0).map(r=>r[key]);summary[key]={ndcg:mean(positive.map(v=>v.ndcg)),p10:mean(positive.map(v=>v.p10)),success:mean(positive.map(v=>Number(v.match))),zeroWithSupport:positive.filter(v=>!v.total).length,wrongScope:rows.filter(r=>r[key].wrongScope).length,duplicateFamilies:rows.filter(r=>r[key].duplicateFamily).length}}
 return {summary,rows};
}
const results={fresh:await evaluate(source.relevance_tasks,labels.labels),consumedHoldout:await evaluate(holdout.relevance_tasks,holdLabels.labels)};
await fs.writeFile(path.join(here,'production-results.json'),JSON.stringify(results,null,2)+'\n');
for(const [key,v] of Object.entries(results)){console.log(key,JSON.stringify(v.summary));console.log('Regressions',v.rows.filter(r=>r.supportFamilies>0&&r.candidate.ndcg+0.00001<r.baseline.ndcg).map(r=>[r.query,r.baseline.ndcg,r.candidate.ndcg,r.candidate.interpretation?.mode]));console.log('Gains',v.rows.filter(r=>r.supportFamilies>0&&r.candidate.ndcg>r.baseline.ndcg+0.00001).map(r=>[r.query,r.baseline.ndcg,r.candidate.ndcg,r.candidate.interpretation?.mode]));}
