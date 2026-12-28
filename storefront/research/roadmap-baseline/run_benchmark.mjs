/**
 * M0: frozen, independent source-support relevance and article-filter integrity.
 * Usage: node run_benchmark.mjs [checkout-or-archived-root] [result-json]
 * For a new release, run the exact frozen task/support files against the new engine.
 */
import fs from 'node:fs/promises';
import fsSync from 'node:fs';
import path from 'node:path';
import { fileURLToPath,pathToFileURL } from 'node:url';
import { gunzipSync } from 'node:zlib';
import { createHash } from 'node:crypto';
const here=path.dirname(fileURLToPath(import.meta.url));
const root=path.resolve(process.argv[2]??path.join(here,'../v12-baseline'));
const out=path.resolve(process.argv[3]??path.join(here,'v12-results.json'));
const idx=path.join(root,'public/data/shop-bits');
const rootEngine=path.join(root,'app/shop/bitset-search.ts');
const {createBitSearch}=await import(pathToFileURL(rootEngine));
const js=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const gz=async p=>JSON.parse(gunzipSync(await fs.readFile(p)));
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const tasks=await js(path.join(here,'tasks.json'));
const support=await js(path.join(here,'source-support.json'));
const expected=sha(await fs.readFile(path.join(here,'tasks.json')));
if(support.tasks_sha256!==expected)throw Error('Task labels mismatch; do not relabel after seeing scores.');
const files=(await fs.readdir(idx)).filter(x=>x.startsWith('products-')&&x.endsWith('.json.gz')).sort();
const corpus=[];for(const name of files)corpus.push(...await gz(path.join(idx,name)));
const meta=await gz(path.join(idx,'meta.json.gz'));
const byId=new Map(corpus.map(p=>[p.id,p]));
const family=p=>p.productCode??p.id;
if(byId.size!==meta.scope.products||byId.size!==105542)throw Error('Article scope drift');
if(corpus.filter(p=>p.recentPurchaseCount).length!==28889)throw Error('Historical recent scope drift');
const allFamily=new Set(corpus.map(family)),actFamily=new Set(corpus.filter(p=>p.recentPurchaseCount).map(family));
const counts={articles:corpus.length,archiveFamilies:allFamily.size,activeArticles:corpus.filter(p=>p.recentPurchaseCount).length,activeFamilies:actFamily.size,photos:corpus.filter(p=>p.image).length};
const fingerprint=sha(await fs.readFile(rootEngine)), metaFingerprint=sha(await fs.readFile(path.join(idx,'meta.json.gz')));
let io={bytes:0,files:0};
const makeEngine=()=>createBitSearch(async name=>{
 const b=await fs.readFile(path.join(idx,name+'.gz'));io.bytes+=b.length;io.files++; const raw=gunzipSync(b);return raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength)
});
const engine=makeEngine();
function unique(xs){return new Set(xs.map(family)).size===xs.length}
const pct=(n,d)=>d?n/d:null;
const mean=arr=>arr.length?arr.reduce((x,y)=>x+y,0)/arr.length:null;
const percentile=(arr,p)=>{const s=[...arr].sort((a,b)=>a-b);return s.length?s[Math.max(0,Math.ceil(p*s.length)-1)]:null};
function score(results,lab){
 const s=new Set(lab.supported_articles),k=10,rs=results.slice(0,k),rel=rs.map(p=>Number(s.has(p.id)));
 const dcg=rel.reduce((a,r,i)=>a+r/Math.log2(i+2),0);
 const ideal=Array.from({length:Math.min(k,lab.support_families)},(_,i)=>1/Math.log2(i+2)).reduce((a,b)=>a+b,0);
 const first=rel.indexOf(1),n=rel.reduce((a,b)=>a+b,0);
 return {nDCG10:ideal?dcg/ideal:null,supportedAt10:n/10,supportedReturnedRate:rs.length?n/rs.length:null,successAt10:n>0,mrr10:first>=0?1/(first+1):0,top10Count:rs.length,supportedTop10:n}
}
async function timed(e,params,offset=0,saved=undefined){
 const start=performance.now(),ib=io.bytes,nf=io.files;
 const result=await e.search(params,offset,saved);
 return {result,ms:performance.now()-start,compressedBytes:io.bytes-ib,fileReads:io.files-nf}
}
// Warm mixed sequence (not browser/network time).
const queries=[];
for(const q of tasks.relevance_tasks){
 const t=await timed(engine,new URLSearchParams({q:q.query,...(q.scope==='active'?{}:{assortment:q.scope})}).toString());
 const r=t.result,lab=support.labels[q.id];
 const result={...q,id:q.id,sourceSupportedFamilies:lab.support_families,sourceSupportedArticles:lab.supported_articles.length,
  resultsTotal:r.total,zeroResults:r.total===0,elapsedMs:t.ms,compressedBytes:t.compressedBytes,fileReads:t.fileReads,
  ...score(r.results,lab),duplicateFamilies:!unique(r.results),wrongScope:r.results.some(p=>q.scope==='active'&&!p.recentPurchaseCount),
  top10:r.results.slice(0,10).map(p=>({id:p.id,productCode:p.productCode,name:p.name,sourceSupported:lab.supported_articles.includes(p.id)}))};
 queries.push(result);
}
function summarize(a){return {queries:a.length,sourcePositive:a.filter(x=>x.sourceSupportedFamilies>0).length,
 nDCG10:mean(a.map(x=>x.nDCG10).filter(x=>x!==null)),precisionSupportedAt10:mean(a.map(x=>x.supportedAt10)),
 successAt10:pct(a.filter(x=>x.successAt10).length,a.length),mrr10:mean(a.map(x=>x.mrr10)),
 zeroResults:a.filter(x=>x.zeroResults).length,zeroWithSourceSupport:a.filter(x=>x.zeroResults&&x.sourceSupportedFamilies>0).length,
 p50Ms:percentile(a.map(x=>x.elapsedMs),.5),p95Ms:percentile(a.map(x=>x.elapsedMs),.95),p95CompressedBytes:percentile(a.map(x=>x.compressedBytes),.95),
 duplicateFamilyViolations:a.filter(x=>x.duplicateFamilies).length,wrongScopeViolations:a.filter(x=>x.wrongScope).length}}
const groups={};for(const q of queries)(groups[q.group]??=[]).push(q);
const summary=summarize(queries);
summary.groups=Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,summarize(v)]));
// Cold stand-alone engine per fixed 12-query sample; OS file cache may be warm.
const cold=[];
for(const i of [0,8,16,24,32,40,48,56,64,72,80,88]){
 const q=tasks.relevance_tasks[i],t=await timed(makeEngine(),new URLSearchParams({q:q.query}).toString());
 cold.push({id:q.id,query:q.query,ms:t.ms,compressedBytes:t.compressedBytes,fileReads:t.fileReads,total:t.result.total});
}
summary.cold={n:cold.length,p50Ms:percentile(cold.map(x=>x.ms),.5),p95Ms:percentile(cold.map(x=>x.ms),.95),p95CompressedBytes:percentile(cold.map(x=>x.compressedBytes),.95),p95FileReads:percentile(cold.map(x=>x.fileReads),.95)};
// Independent exact-filter semantic oracle (not a judgement about correctness of learned attributes).
function scope(p,params){let a=params.get('assortment');if(a==='archive')return true;if(a==='pictured')return !!p.image;return !!p.recentPurchaseCount}
function selected(p,params,exclude=''){
 const cat=params.get('category');if(cat&&!p.path.includes(cat))return false;
 for(const [k] of params){
  if(k===exclude||['assortment','q','category','sort','saved'].includes(k))continue;
  const choose=params.getAll(k);
  let values=k==='colour'?[p.colourFamily]:k==='department'?[p.department]:k==='appearance'?[p.appearance]:p.facets.filter(f=>f.dimension===k).map(f=>f.value);
  if(!choose.some(x=>values.includes(x)))return false;
 }return true
}
function expectedTotal(params){return new Set(corpus.filter(p=>scope(p,params)&&selected(p,params)).map(family)).size}
function validateRows(rows,params){return rows.every(p=>byId.has(p.id)&&scope(p,params)&&selected(p,params)&&byId.get(p.id).image===p.image&&byId.get(p.id).productCode===p.productCode)}
const smoke=[];
for(const x of tasks.smoke_tasks){
 const p=new URLSearchParams(x.params),kind=x.kind,saved=kind==='saved'?['0892823001','0892823004']:undefined;
 let t=await timed(engine,x.params,0,saved),r=t.result,pass=unique(r.results)&&validateRows(r.results,p),want=null,details={};
 if(kind==='scope'||kind==='facets'){want=expectedTotal(p);pass&&=r.total===want;}
 if(kind==='family'){
  const real=corpus.filter(p=>p.productCode==='0892823'&&p.recentPurchaseCount),red=x.label==='actual_red_variant';
  want=1;pass&&=r.total===1&&r.results.length===1&&family(r.results[0])==='0892823';
  if(red)pass&&=r.results[0].id==='0892823004';
  const variantRows=await engine.variants('0892823004',x.params);
  const ids=variantRows.map(p=>p.id).sort(),expectedIds=real.map(p=>p.id).sort();
  pass&&=JSON.stringify(ids)===JSON.stringify(expectedIds)&&variantRows.every(v=>v.image===byId.get(v.id).image);
  details={variantIds:ids,expectedIds};
 }
 if(kind==='pagination'){
  const page=await timed(engine,x.params,36);const left=new Set(r.results.map(family));pass&&=page.result.total===r.total&&unique(page.result.results)&&page.result.results.every(p=>!left.has(family(p)));
  details={firstCount:r.results.length,nextCount:page.result.results.length};
 }
 if(kind==='saved'){want=1;pass&&=r.total===1&&r.results.length===1&&saved.includes(r.results[0].id)}
 smoke.push({...x,pass,expectedTotal:want,actualTotal:r.total,ms:t.ms,...details});
}
// Cross-variant trap fixtures: generated once from immutable v12 data BEFORE evaluating them,
// then stored independently as a deterministic fixture for later runs.
const trapFile=path.join(here,'cross-variant-traps.json');
let traps;
if(fsSync.existsSync(trapFile)){traps=await js(trapFile)}
else {
 const families=new Map();
 for(const p of corpus.filter(p=>p.recentPurchaseCount)){const g=family(p);if(!families.has(g))families.set(g,[]);families.get(g).push(p)}
 traps=[];const fieldCandidates=['material','fabric','fit','pattern_detail','performance','appearance','neckline','sleeve_length','rise','leg_shape'];
 for(const [code,items] of [...families.entries()].sort((a,b)=>a[0].localeCompare(b[0]))){
  if(items.length<2)continue;
  let chosen=null;
  outer:for(const c of items.map(p=>p.colourFamily).filter(Boolean).sort())for(const field of fieldCandidates){
   const values=new Set(items.flatMap(p=>field==='appearance'?[p.appearance]:p.facets.filter(f=>f.dimension===field).map(f=>f.value)));
   for(const value of [...values].sort()){
    const colourArticle=items.find(p=>p.colourFamily===c);
    const v=p=>field==='appearance'?p.appearance===value:p.facets.some(f=>f.dimension===field&&f.value===value);
    const attrArticle=items.find(v);
    if(colourArticle&&attrArticle&&!items.some(p=>p.colourFamily===c&&v(p))){
     if(!meta.fields.find(f=>f.id===field)?.values.some(x=>x.id===value)||!meta.fields.find(f=>f.id==='colour')?.values.some(x=>x.id===c))continue;
     chosen={family:code,colour:c,field,value,colourArticle:colourArticle.id,attributeArticle:attrArticle.id,query:new URLSearchParams({q:code,colour:c,[field]:value}).toString()};break outer;
    }
   }
  }
  if(chosen)traps.push(chosen);if(traps.length===24)break;
 }
 if(traps.length!==24)throw Error('Expected 24 adversarial traps');
 await fs.writeFile(trapFile,JSON.stringify(traps,null,2)+'\n');
}
const trapResults=[];
for(const x of traps){const t=await timed(engine,x.query);trapResults.push({...x,total:t.result.total,pass:t.result.total===0&&t.result.results.length===0})}
const tests={smokePassed:smoke.filter(x=>x.pass).length,smokeTotal:smoke.length,crossVariantPassed:trapResults.filter(t=>t.pass).length,crossVariantTotal:trapResults.length};
const report={engineRoot:root,engineSha256:fingerprint,metaSha256:metaFingerprint,tasksSha256:expected,sourceSha256:support.source_sha256,sourceSupportSha256:sha(await fs.readFile(path.join(here,'source-support.json'))),crossVariantFixturesSha256:sha(await fs.readFile(trapFile)),runtime:{node:process.version,platform:process.platform,architecture:process.arch},counts,summary,tests,queries,cold,smoke,trapResults};
await fs.writeFile(out,JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({counts,summary,tests},null,2));console.log('Difficulty/zero results:',queries.filter(x=>x.zeroResults||x.nDCG10<.4).map(x=>({id:x.id,q:x.query,total:x.resultsTotal,ndcg:x.nDCG10,support:x.sourceSupportedFamilies})));
console.log('Smoke failures:',smoke.filter(x=>!x.pass),'Trap failures:',trapResults.filter(x=>!x.pass));
