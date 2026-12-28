/** Exact navigation count precompute using canonical current storefront engine.
 * All outputs isolated; no app source writes, no customer records.
 */
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {gunzipSync,gzipSync} from 'node:zlib';
import {performance} from 'node:perf_hooks';
import assert from 'node:assert/strict';
const toolDir=path.dirname(fileURLToPath(import.meta.url));
const args=Object.fromEntries(process.argv.slice(2).reduce((pairs,x,i,a)=>i%2===0?[...pairs,[x,a[i+1]]]:pairs,[]));
const here=path.resolve(args['--out']||toolDir);
const project=path.resolve(args['--checkout']||path.join(toolDir,'../.sites-checkout'));
fs.mkdirSync(here,{recursive:true});
const sourceCsv=args['--source-csv']?path.resolve(args['--source-csv']):undefined;
const data=path.join(project,'public/data/shop-bits');
const moduleURL=pathToFileURL(path.join(project,'app/shop/bitset-search.ts')).href;
const {createBitSearch}=await import(moduleURL);
const {departments}=await import(pathToFileURL(path.join(project,'app/shop/navigation.ts')).href);
const requested=['active','archive','pictured','observed'];
const sources=['meta.json.gz','core.bin.gz','groups.bin.gz','ids.json.gz'];
const sourceHashes=Object.fromEntries(sources.map(name=>[name,hash(fs.readFileSync(path.join(data,name)))]));
const engineFiles=['bitset-search.ts','model.ts','navigation.ts','navigation-config.ts','query-intent.ts','title-shards.ts','title-overlay-data.ts','shard-key.ts'];
const engineHashes=Object.fromEntries(engineFiles.map(name=>[name,hash(fs.readFileSync(path.join(project,'app/shop',name)))]));
const catalogDigest=hash(JSON.stringify(sourceHashes));
const engineDigest=hash(JSON.stringify(engineHashes));
const jsonReadGzip=(p)=>JSON.parse(gunzipSync(fs.readFileSync(p)).toString());
function hash(b){return createHash('sha256').update(b).digest('hex')}
function loadMeter(){const reads=[];const load=async name=>{const p=path.join(data,name+'.gz');const b=fs.readFileSync(p);const raw=gunzipSync(b);reads.push({name,gzipBytes:b.length,rawBytes:raw.length});return raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength)};return {load,reads}}
const meter=loadMeter(),engine=createBitSearch(meter.load);
const refs={},timings=[],effectiveAliases={};let sharedNodes;
for(const scope of requested){
 refs[scope]={};
 for(const department of departments){
  const start=performance.now();
  const got=await engine.navigation(department,new URLSearchParams({assortment:scope}).toString());
  timings.push({requested:scope,department,effective:got.assortment,ms:performance.now()-start});
  if(sharedNodes===undefined)sharedNodes=got.nodes;
  assert.deepEqual(got.nodes,sharedNodes);assert.equal(got.department,department);
  effectiveAliases[scope]=got.assortment;refs[scope][department]=got;
 }
}
const effective=[...new Set(Object.values(effectiveAliases))];
const byScope={};
for(const scope of effective){
 byScope[scope]={};
 const request=requested.find(x=>effectiveAliases[x]===scope);
 for(const d of departments){
  const {total,categoryCounts}=refs[request][d];byScope[scope][d]={total,categoryCounts};
 }
}
const m=jsonReadGzip(path.join(data,'meta.json.gz'));
assert.equal(m.assortment.status,'complete');assert.equal(effectiveAliases.observed,'active');
const defaultScope=(await engine.navigation(departments[0],'')).assortment;
const savedDefaultScope=(await engine.navigation(departments[0],'saved=1')).assortment;
const policy={catalogComplete:true,defaultScope,savedDefaultScope,requestedToEffective:effectiveAliases};
const payload={schemaVersion:1,catalogDigest,engineDigest,sourceHashes,policy,nodes:sharedNodes,departments:[...departments],scopes:byScope};
const compressed=gzipSync(Buffer.from(JSON.stringify(payload)),{level:9,mtime:0});
const prefix='department-navigation-'+catalogDigest.slice(0,16)+'-'+engineDigest.slice(0,12);
const file=prefix+'.json.gz';fs.writeFileSync(path.join(here,file),compressed);
// Single scope alternatives for payload tradeoff; shared nodes duplicated only across optional variants.
const perScope={};
for(const scope of effective){
 const p={...payload,scopes:{[scope]:byScope[scope]}};
 const b=gzipSync(Buffer.from(JSON.stringify(p)),{level:9,mtime:0});
 const name=prefix+'-'+scope+'.json.gz';fs.writeFileSync(path.join(here,name),b);
 perScope[scope]={name,compressed:b.length,raw:Buffer.byteLength(JSON.stringify(p)),sha256:hash(b)};
}
// Validate exact counts + node ordering from produced bytes against fresh canonical engine.
const decoded=jsonReadGzip(path.join(here,file));
function resolveScope(query){
 const p=new URLSearchParams(query),r=p.get('assortment');
 if(r==='pictured'||r==='archive')return r;
 if(r==='observed')return decoded.policy.requestedToEffective.observed;
 if(p.get('saved')==='1'&&r!=='active')return decoded.policy.savedDefaultScope;
 return decoded.policy.defaultScope;
}
function navigationFromAsset(department,query){
 const assortment=resolveScope(query);
 const hit=decoded.scopes[assortment]?.[department];
 if(!hit)throw Error('Department nav unavailable');
 return {department,assortment,categoryCounts:hit.categoryCounts,total:hit.total,nodes:decoded.nodes};
}
const cold=[],contextChecks=[];
for(const scope of requested)for(const department of departments){
 const meter=loadMeter(),fresh=createBitSearch(meter.load);
 const query=new URLSearchParams({assortment:scope}).toString(),start=performance.now();
 const reference=await fresh.navigation(department,query);
 const ms=performance.now()-start;
 assert.deepEqual(reference,navigationFromAsset(department,query));
 assert.deepEqual(reference,refs[scope][department]);
 cold.push({scope,department,ms,reads:meter.reads,compressedBytes:meter.reads.reduce((a,r)=>a+r.gzipBytes,0),rawBytes:meter.reads.reduce((a,r)=>a+r.rawBytes,0)});
}
const contexts=['','saved=1','saved=1&assortment=active','saved=1&assortment=observed','saved=1&assortment=pictured','saved=1&assortment=archive','q=black&category=fresh_tops&colour=Black','assortment=archive&q=black&department=Men','assortment=garbage&saved=1'];
for(const query of contexts)for(const department of departments){
 const reference=await engine.navigation(department,query),actual=navigationFromAsset(department,query);
 assert.deepEqual(actual,reference);contextChecks.push({query,department,effective:actual.assortment});
}
// Independent exact article-level reference from current product detail shards. No transactions inspected;
// scope uses source aggregate flags, exact article photo flag, and productCode distinct-family grouping.
// Optional raw source article CSV is only an independent identity oracle; canonical
// navigation comes entirely from the bitset engine. The CSV does not determine scope.
function csvRows(text){
 let field='',row=[],quoted=false;const out=[];
 for(let i=0;i<text.length;i++){const c=text[i];
  if(quoted){if(c==='"'&&text[i+1]==='"'){field+='"';i++}else if(c==='"')quoted=false;else field+=c}
  else if(c==='"')quoted=true;
  else if(c===','){row.push(field);field=''}
  else if(c==='\n'||c==='\r'){if(c==='\r'&&text[i+1]==='\n')i++;row.push(field);out.push(row);row=[];field=''}
  else field+=c;
 }
 if(field||row.length){row.push(field);out.push(row)}
 assert.equal(quoted,false);return out;
}
let sourceOracle,sourceCsvSHA256;
if(sourceCsv){
 const b=fs.readFileSync(sourceCsv);sourceCsvSHA256=hash(b);
 const rows=csvRows(b.toString('utf8').replace(/^\uFEFF/,''));const columns=rows.shift();
 const at=Object.fromEntries(columns.map((x,i)=>[x,i]));
 for(const name of ['article_id','product_code','prod_name','product_type_name','detail_desc'])assert.ok(Number.isInteger(at[name]));
 sourceOracle=new Map(rows.filter(r=>r.length>1).map(r=>[r[at.article_id],{family:r[at.product_code],name:r[at.prod_name],type:r[at.product_type_name],desc:r[at.detail_desc]}]));
 assert.equal(sourceOracle.size,m.N);
}
let sourceOracleMismatch=0;
const sets={};
for(const s of effective)sets[s]=Object.fromEntries(departments.map(d=>[d,{total:new Set(),cats:new Map()}]));
let records=0;
for(const f of fs.readdirSync(data).filter(n=>/^products-\d+\.json\.gz$/.test(n))){
 const ps=jsonReadGzip(path.join(data,f));
 for(const p of ps){records++;
  if(sourceOracle){const r=sourceOracle.get(p.id);if(!r||r.family!==p.productCode||r.name!==(p.sourceName??p.name)||r.type!==p.type||r.desc!==p.description)sourceOracleMismatch++}
  if(!departments.includes(p.department))continue;const family=p.productCode?'product:'+p.productCode:'article:'+p.id;
  for(const scope of effective){
   if(scope==='active'&&!(p.recentPurchaseCount>0))continue;
   if(scope==='pictured'&&!p.image)continue;
   if(scope==='observed'&&!(p.observedPurchaseCount>0))continue;
   const row=sets[scope][p.department];row.total.add(family);
   for(const c of (p.path?.length?p.path:['__uncategorized'])){if(!row.cats.has(c))row.cats.set(c,new Set());row.cats.get(c).add(family)}
  }
 }
}
const independentDifferences=[];
for(const s of effective)for(const d of departments){
 const a=sets[s][d],expected=byScope[s][d],actual=Object.fromEntries([...a.cats.entries()].map(([k,v])=>[k,v.size]));
 if(a.total.size!==expected.total)independentDifferences.push({scope:s,department:d,kind:'total',raw:a.total.size,engine:expected.total});
 for(const key of new Set([...Object.keys(actual),...Object.keys(expected.categoryCounts)])){
  if((actual[key]??0)!==(expected.categoryCounts[key]??0))independentDifferences.push({scope:s,department:d,kind:'category',key,raw:actual[key]??0,engine:expected.categoryCounts[key]??0});
 }
}
assert.equal(records,m.N);
const localDecodeTimes=[];
for(let i=0;i<100;i++){const start=performance.now(),b=fs.readFileSync(path.join(here,file)),p=JSON.parse(gunzipSync(b).toString());assert.equal(p.nodes.length,sharedNodes.length);localDecodeTimes.push(performance.now()-start)}
const q=(a,p)=>[...a].sort((a,b)=>a-b)[Math.floor((a.length-1)*p)];
const engineTotals=Object.fromEntries(effective.map(s=>[s,Object.fromEntries(departments.map(d=>[d,byScope[s][d].total]))]));
for(const [name,h] of Object.entries(sourceHashes))assert.equal(hash(fs.readFileSync(path.join(data,name))),h,'source changed');
for(const [name,h] of Object.entries(engineHashes))assert.equal(hash(fs.readFileSync(path.join(project,'app/shop',name))),h,'engine changed');
const result={sourceCsvSHA256:sourceCsvSHA256??null,sourceOracleMismatch,catalogDigest,engineDigest,sourceHashes,engineHashes,policy,departments:[...departments],nodes:sharedNodes.length,records,engineCalls:24,contextChecks:contextChecks.length,canonicalExactMatches:24,contextExactMatches:contextChecks.length,independentDifferences,engineTotals,allScopeAsset:{name:file,gzipBytes:compressed.length,rawBytes:Buffer.byteLength(JSON.stringify(payload)),sha256:hash(compressed)},perScope,
 cold:{compressedBytes: [...new Set(cold.map(x=>x.compressedBytes))],rawBytes:[...new Set(cold.map(x=>x.rawBytes))],reads:cold[0].reads,msP50:q(cold.map(x=>x.ms),.5),msP95:q(cold.map(x=>x.ms),.95)},
 warmEngineMs:{p50:q(timings.slice(1).map(x=>x.ms),.5),p95:q(timings.slice(1).map(x=>x.ms),.95)},
 assetDecodeMs:{p50:q(localDecodeTimes,.5),p95:q(localDecodeTimes,.95)},sharedEngineReads:meter.reads,notes:'Local filesystem+decompression+CPU only; not network/browser latency. Counts are distinct eligible product families and canonical navigation ignores query filters except effective assortment.'};
fs.writeFileSync(path.join(here,'results.json'),JSON.stringify(result,null,2)+'\n');
fs.writeFileSync(path.join(here,'reference-24.json'),JSON.stringify(refs,null,2)+'\n');
fs.writeFileSync(path.join(here,'timing-rows.json'),JSON.stringify({cold,timings,contextChecks},null,2)+'\n');
// Produce a compact source-pin test fixture and update the loader constants on regeneration.
const rawSHA256=hash(gunzipSync(compressed));
const pin={schemaVersion:1,file,catalogDigest,engineDigest,rawSHA256,gzipSHA256:hash(compressed),sourceHashes,engineHashes,nodes:sharedNodes.length,policy,engineTotals};
fs.writeFileSync(path.join(here,'static-navigation-pin.json'),JSON.stringify(pin,null,2)+'\n');
const template=fs.readFileSync(path.join(toolDir,'static-navigation.ts'),'utf8');
const loader=template.replace(/const FILE='[^']*';/,"const FILE='"+file+"';")
 .replace(/const CATALOG='[^']*';/,"const CATALOG='"+catalogDigest+"';")
 .replace(/const ENGINE='[^']*';/,"const ENGINE='"+engineDigest+"';")
 .replace(/const RAW_SHA='[^']*';/,"const RAW_SHA='"+rawSHA256+"';")
 .replace(/nodes\.length!==\d+/,'nodes.length!=='+sharedNodes.length);
fs.writeFileSync(path.join(here,'static-navigation.ts'),loader);
assert.equal(independentDifferences.length,0,'independent article-family counts disagree');
assert.equal(sourceOracleMismatch,0,'independent CSV source identity disagrees');
console.log(JSON.stringify(result,null,2));
