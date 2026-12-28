/** Exact versioned department-navigation snapshot. Copy with matching pinned asset.
 * Counts have been verified against the canonical navigation engine and article-family source.
 * This loader never calls the search worker; the caller owns the non-abort fallback.
 */
import type {DepartmentNavigation} from './navigation.ts';
import {gunzipSync} from 'fflate';

const FILE='department-navigation-e93613751912e866-95378733aa76.json.gz';
const CATALOG='e93613751912e866570c2a0a527450f4a2f87ee440ae43e422567d79ed10eb76';
const ENGINE='95378733aa760a6ad3068652826f9cc12baaef428c7367c064484073718cfb2e';
const RAW_SHA='cc5ea239109f4a8b8e7f81524ad7b57f3e372aaf8cde3bf9b6143dd5d667138f';
const depts=['Women','Men','Divided','Kids','Baby','Sport'] as const;
const scopes=['active','archive','pictured'] as const;
type Scope=(typeof scopes)[number];
type Counts={total:number;categoryCounts:Record<string,number>};
type Payload={
 schemaVersion:1;catalogDigest:string;engineDigest:string;departments:string[];
 policy:{catalogComplete:true;defaultScope:'active';savedDefaultScope:'archive';requestedToEffective:Record<string,string>};
 nodes:DepartmentNavigation['nodes'];
 scopes:Record<Scope,Record<string,Counts>>;
};
const record=(v:unknown):v is Record<string,unknown>=>v!==null&&typeof v==='object'&&!Array.isArray(v);
const integer=(n:unknown)=>Number.isSafeInteger(n)&&Number(n)>=0;
const abortError=()=>new DOMException('Navigation cancelled','AbortError');
function verify(value:unknown):Payload{
 if(!record(value)||value.schemaVersion!==1||value.catalogDigest!==CATALOG||value.engineDigest!==ENGINE)throw Error('Navigation version mismatch');
 if(!Array.isArray(value.departments)||value.departments.length!==depts.length||value.departments.some((d,i)=>d!==depts[i]))throw Error('Navigation departments mismatch');
 const policy=value.policy;
 if(!record(policy)||policy.catalogComplete!==true||policy.defaultScope!=='active'||policy.savedDefaultScope!=='archive'||!record(policy.requestedToEffective)||policy.requestedToEffective.active!=='active'||policy.requestedToEffective.archive!=='archive'||policy.requestedToEffective.pictured!=='pictured'||policy.requestedToEffective.observed!=='active')throw Error('Navigation scope mismatch');
 const nodes=value.nodes;
 if(!Array.isArray(nodes)||nodes.length!==390)throw Error('Navigation taxonomy mismatch');
 const known=new Set<string>();
 for(const n of nodes){
  if(!record(n)||typeof n.id!=='string'||!n.id||known.has(n.id)||typeof n.label!=='string'||!n.label||(n.parent!==null&&typeof n.parent!=='string'))throw Error('Invalid navigation taxonomy node');
  known.add(n.id);
 }
 for(const n of nodes)if(n.parent!==null&&!known.has(n.parent))throw Error('Invalid navigation taxonomy parent');
 const byScope=value.scopes;
 if(!record(byScope)||Object.keys(byScope).length!==scopes.length)throw Error('Navigation counts missing');
 for(const scope of scopes){
  const byDept=byScope[scope];
  if(!record(byDept)||Object.keys(byDept).length!==depts.length)throw Error('Navigation department counts missing');
  for(const d of depts){
   const c=byDept[d];
   if(!record(c)||!integer(c.total)||!record(c.categoryCounts))throw Error('Invalid navigation count');
   for(const [id,n] of Object.entries(c.categoryCounts))
    if((!known.has(id)&&id!=='__uncategorized')||!integer(n)||Number(n)<1||Number(n)>Number(c.total))throw Error('Invalid navigation category count');
  }
 }
 return value as unknown as Payload;
}
function effectiveScope(query:string):Scope{
 const params=new URLSearchParams(['active','archive','pictured','observed'].includes(query)?'assortment='+query:query);
 const r=params.get('assortment');
 if(r==='archive'||r==='pictured')return r;
 if(r==='observed')return 'active';
 return params.get('saved')==='1'&&r!=='active'?'archive':'active';
}
let cached:Promise<Payload>|undefined;
async function fetchPayload():Promise<Payload>{
 const res=await fetch('/data/shop-bits/'+FILE,{credentials:'same-origin'});
 if(!res.ok)throw Error('Department navigation unavailable');
 let raw=await res.arrayBuffer();
 if(raw.byteLength>512*1024)throw Error('Navigation asset exceeds size bound');
 const bytes=new Uint8Array(raw);
 if(bytes[0]===31&&bytes[1]===139){
  if(typeof DecompressionStream==='function')raw=await new Response(new Response(raw).body!.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  else{const d=gunzipSync(bytes);raw=d.buffer.slice(d.byteOffset,d.byteOffset+d.byteLength) as ArrayBuffer}
 }
 if(raw.byteLength>512*1024)throw Error('Decoded navigation asset exceeds size bound');
 // Compare decoded bytes whether HTTP Content-Encoding already uncompressed the asset or not.
 if(!globalThis.crypto?.subtle)throw Error('Navigation digest validation unavailable');
 {
  const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),b=>b.toString(16).padStart(2,'0')).join('');
  if(digest!==RAW_SHA)throw Error('Navigation asset digest mismatch');
 }
 return verify(JSON.parse(new TextDecoder().decode(raw)));
}
function getPayload(){
 if(!cached){const p=fetchPayload();cached=p;p.catch(()=>{if(cached===p)cached=undefined})}
 return cached;
}
function waitFor<T>(p:Promise<T>,signal?:AbortSignal):Promise<T>{
 if(!signal)return p;
 if(signal.aborted)return Promise.reject(abortError());
 return new Promise((resolve,reject)=>{
  const abort=()=>{signal.removeEventListener('abort',abort);reject(abortError())};
  signal.addEventListener('abort',abort,{once:true});
  p.then(v=>{signal.removeEventListener('abort',abort);if(signal.aborted)reject(abortError());else resolve(v)},e=>{signal.removeEventListener('abort',abort);reject(signal.aborted?abortError():e)});
 });
}
/** Accept the existing raw query string or a single scope. The shared tiny asset may
 * finish warming the cache after one caller cancels, but the canceled caller rejects
 * immediately. The header must not fall back to the worker after cancellation. */
export async function loadStaticDepartmentNavigation(department:string,queryScope:string,signal?:AbortSignal):Promise<DepartmentNavigation>{
 if(signal?.aborted)throw abortError();
 const assortment=effectiveScope(queryScope);
 const p=await waitFor(getPayload(),signal);
 if(signal?.aborted)throw abortError();
 const c=p.scopes[assortment][department];
 if(!c||!depts.includes(department as typeof depts[number]))throw Error('Unknown department');
 return {department,assortment,total:c.total,categoryCounts:c.categoryCounts,nodes:p.nodes};
}
