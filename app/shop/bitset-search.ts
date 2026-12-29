import {createVerifiedSleeveGuard} from './semantic-browser/verified-sleeves.mjs';
import {tokens,createIndex,parseFilters,type Catalog,type Product,type CardSwatch} from './model.ts';
import {shardKey} from './shard-key.ts';
import type {DepartmentNavigation} from './navigation.ts';
import {gunzipSync} from 'fflate';
import {createReviewedTitleShards} from './title-shards.ts';
import {completionCandidates,interpretQuery,type QueryIntent} from './query-intent.ts';
type Meta=Omit<Catalog,'products'>&{fields:ReturnType<typeof createIndex>['fields'];N:number;W:number;C:number;V:number;F:number;valueFields:number[];valueNames:string[];offsets:Record<'category'|'value'|'known'|'photo'|'observed'|'recent'|'reviewed',number>;shardSize:number;groupSize?:number;swatchVersion?:number;queryTypeVersion?:number};
export type Load=(name:string)=>Promise<ArrayBuffer>;
const decoder=new TextDecoder();
const pc=(n:number)=>{n=n-((n>>>1)&0x55555555);n=(n&0x33333333)+((n>>>2)&0x33333333);return (((n+(n>>>4))&0x0f0f0f0f)*0x01010101)>>>24};
async function bounded<T,U>(xs:T[],fn:(x:T)=>Promise<U>){const out:U[]=[];for(let i=0;i<xs.length;i+=6)out.push(...await Promise.all(xs.slice(i,i+6).map(fn)));return out}
function test(a:Uint32Array,i:number){return !!(a[i>>>5]&(1<<(i&31)))}
function set(a:Uint32Array,i:number){a[i>>>5]|=1<<(i&31)}
function and(a:Uint32Array,b:Uint32Array){for(let i=0;i<a.length;i++)a[i]&=b[i];return a}
function or(a:Uint32Array,b:Uint32Array){for(let i=0;i<a.length;i++)a[i]|=b[i];return a}
function countAnd(a:Uint32Array,b:Uint32Array){let x=0;for(let i=0;i<a.length;i++)x+=pc(a[i]&b[i]);return x}
function count(a:Uint32Array){let x=0;for(const n of a)x+=pc(n);return x}
export function createBitSearch(load:Load){
 let meta:Promise<Meta>|undefined,core:Promise<Uint32Array>|undefined,ids:Promise<string[]>|undefined,photos:Promise<Record<number,Product>>|undefined,groups:Promise<Uint32Array>|undefined,swatches:Promise<{dictionary:[string,string,string][];codes:Uint16Array}>|undefined,queryTypes:Promise<{values:string[];bits:Uint32Array}>|undefined;
 // Warm fetches capped so repeated queries do not retain the entire token corpus or all product shards.
 const tokenCache=new Map<string,Promise<any>>(),detailCache=new Map<string,Promise<any>>(),navigationCache=new Map<string,Promise<DepartmentNavigation>>();
 const json=async<T>(name:string)=>JSON.parse(decoder.decode(await load(name))) as T;
 const titleShards=createReviewedTitleShards(load);
 const memo=async<T>(name:string):Promise<T>=>{
  const isToken=name.startsWith("tokens-"),cache=isToken?tokenCache:detailCache;
  let p=cache.get(name);if(p){cache.delete(name);cache.set(name,p);return p}
  p=json<T>(name);cache.set(name,p);p.catch(()=>{if(cache.get(name)===p)cache.delete(name)});
  if(cache.size>(isToken?16:64))cache.delete(cache.keys().next().value!);
  return p;
 };
 const getMeta=()=>meta??=(json<Meta>('meta.json').catch(e=>{meta=undefined;throw e}));
 const getCore=()=>core??=(load('core.bin').then(b=>new Uint32Array(b)).catch(e=>{core=undefined;throw e}));
 const getIDs=()=>ids??=(json<string[]>('ids.json').catch(e=>{ids=undefined;throw e}));
 const sleeveEligible=createVerifiedSleeveGuard(load,getIDs,'13384f689fe3354ece0f9c75555e25f70d6dca4a3695bd6773a5b1e732d70674');
 const getPhotos=()=>photos??=(json<Record<number,Product>>('photos.json').catch(e=>{photos=undefined;throw e}));
 const getGroups=(m:Meta)=>groups??=(m.groupSize===undefined?Promise.resolve(Uint32Array.from({length:m.N},(_,i)=>i)):load('groups.bin').then(b=>{const g=new Uint32Array(b);if(g.length!==m.N)throw Error('Product family index does not match catalog');return g}).catch(e=>{groups=undefined;throw e}));
 const getSwatches=(m:Meta)=>swatches??=(Promise.all([json<[string,string,string][]>('swatches.json'),load('swatches.bin')]).then(([dictionary,b])=>{const codes=new Uint16Array(b);if(codes.length!==m.N||codes.some(code=>code>=dictionary.length))throw Error('Card swatch index does not match catalog');return {dictionary,codes}}).catch(e=>{swatches=undefined;throw e}));
 const getQueryTypes=(m:Meta)=>queryTypes??=(Promise.all([json<string[]>('query-types.json'),load('query-types.bin')]).then(([values,b])=>{const bits=new Uint32Array(b);if(bits.length!==values.length*m.W)throw Error('Source-type index does not match catalog');return {values,bits}}).catch(e=>{queryTypes=undefined;throw e}));
 async function preview(ordinal:number){const m=await getMeta();if(!Number.isSafeInteger(ordinal)||ordinal<0||ordinal>=m.N)throw Error('Invalid article option');return (await details(m,[ordinal]))[0]}
 async function details(m:Meta,ordinals:number[]){void titleShards.prefetch(m.N);const pmap=await getPhotos(),needed=[...new Set(ordinals.filter(i=>!pmap[i]).map(i=>Math.floor(i/m.shardSize)))];
  const shards=new Map(await bounded(needed,async s=>[s,await memo<Product[]>('products-'+s+'.json')] as const));
  const products=ordinals.map(i=>pmap[i]??shards.get(Math.floor(i/m.shardSize))![i%m.shardSize]);
  return titleShards.hydrate(products,ordinals,m.N);
 }
 const scopeOf=(m:Meta,query:string)=>parseFilters(new URLSearchParams(query),{...createIndex({...m,products:[]}),fields:m.fields}).assortment??(m.assortment?.status==='complete'?'active':'archive');
 async function navigation(department:string,query:string):Promise<DepartmentNavigation>{
  const m=await getMeta(),scope=scopeOf(m,query),key=department+'|'+scope;
  const prior=navigationCache.get(key);if(prior)return prior;
  const pending=(async()=>{
   const [c,g]=await Promise.all([getCore(),getGroups(m)]),G=m.groupSize??m.N;
   const field=m.fields.findIndex(f=>f.id==='department'),v=m.valueNames.findIndex((name,i)=>name===department&&m.valueFields[i]===field);
   if(v<0)throw Error('Unknown department');
   const row=(r:number)=>c.subarray(r*m.W,(r+1)*m.W),mask=row(m.offsets.value+v).slice();
   if(scope==='pictured'||scope==='observed'||scope==='active')and(mask,row(m.offsets[scope==='pictured'?'photo':scope==='active'?'recent':'observed']));
   const marks=new Uint32Array(G);let stamp=0;
   const familyTotal=(bits?:Uint32Array)=>{let total=0;stamp++;for(let w=0;w<mask.length;w++){let word=(mask[w]&(bits?bits[w]:0xffffffff))>>>0;while(word){const bit=31-Math.clz32(word&-word),group=g[w*32+bit];if(marks[group]!==stamp){marks[group]=stamp;total++}word=(word&(word-1))>>>0}}return total};
   const categoryCounts:Record<string,number>={};
   for(let i=0;i<m.C;i++){const count=familyTotal(row(i));if(count)categoryCounts[i===m.C-1?'__uncategorized':m.nodes[i].id]=count}
   return {department,assortment:scope,categoryCounts,total:familyTotal(),nodes:m.nodes.map(({id,label,parent})=>({id,label,parent}))};
  })();navigationCache.set(key,pending);pending.catch(()=>navigationCache.delete(key));return pending;
 }
 async function variants(id:string,query:string){
  if(!/^\d{10}$/.test(id))throw Error('Invalid article');
  const [m,c,allIDs]=await Promise.all([getMeta(),getCore(),getIDs()]),i=allIDs.indexOf(id);if(i<0)return [];const g=await getGroups(m),scope=scopeOf(m,query),ordinalScope=scope==='pictured'?'photo':scope==='active'?'recent':scope==='observed'?'observed':null;
  const bits=ordinalScope?c.subarray(m.offsets[ordinalScope]*m.W,(m.offsets[ordinalScope]+1)*m.W):null;
  const ordinals:number[]=[];for(let n=0;n<m.N;n++)if(g[n]===g[i]&&(n===i||!bits||test(bits,n)))ordinals.push(n);
  return (await details(m,ordinals)).sort((a,b)=>a.colour.localeCompare(b.colour)||a.appearance.localeCompare(b.appearance)||a.id.localeCompare(b.id));
 }
 async function item(id:string){
  if(!/^\d{10}$/.test(id))throw Error('Invalid article');
  const m=await getMeta(),i=(await getIDs()).indexOf(id);if(i<0)return null;
  return (await details(m,[i]))[0];
 }
 /** Exact model candidate validation using already-authorized catalog bitsets,
  * without serially hydrating product/title/photo metadata shards. */
 async function semanticEligible(articleIDs:string[],type:string,filters:Record<string,string>={}):Promise<string[]>{
  if(!Array.isArray(articleIDs)||articleIDs.length>100||articleIDs.some(x=>!/^\d{10}$/.test(x))||Object.keys(filters).some(x=>!['department','colour'].includes(x)))throw Error('Invalid semantic validation request');
  const [m,c,allIDs]=await Promise.all([getMeta(),getCore(),getIDs()]);
  const {values,bits}=await getQueryTypes(m),ti=values.indexOf(type);if(ti<0)return [];
  const masks=[bits.subarray(ti*m.W,(ti+1)*m.W),c.subarray(m.offsets.recent*m.W,(m.offsets.recent+1)*m.W)];
  for(const [field,value] of Object.entries(filters)){const fi=m.fields.findIndex(f=>f.id===field),vi=m.valueNames.findIndex((v,i)=>v===value&&m.valueFields[i]===fi);if(fi<0||vi<0)return [];const at=m.offsets.value+vi;masks.push(c.subarray(at*m.W,(at+1)*m.W));}
  return articleIDs.filter(id=>{const i=allIDs.indexOf(id);return i>=0&&masks.every(mask=>test(mask,i))});
 }
 async function prepareSearch(query:string,saved?:string[],countsOnly=false,semanticPlan?:{query:string;rank:string[];type:string}){
  const [m,c]=await Promise.all([getMeta(),getCore()]),g=await getGroups(m),G=m.groupSize??m.N;
  const marks=new Uint32Array(G);let stamp=0;
  function familyCount(a:Uint32Array,b?:Uint32Array){if(G===m.N)return b?countAnd(a,b):count(a);let total=0;stamp++;for(let w=0;w<a.length;w++){let word=(a[w]&(b?b[w]:0xffffffff))>>>0;while(word){const bit=31-Math.clz32(word&-word),i=w*32+bit,key=g[i];if(marks[key]!==stamp){marks[key]=stamp;total++}word=(word&(word-1))>>>0}}return total}
  const index={...createIndex({...m,products:[]}),fields:m.fields};
  const f=parseFilters(new URLSearchParams(query),index);
  let intent=interpretQuery(f.q,f.searchMode==='text',m.queryTypeVersion===1);
  const row=(r:number)=>c.subarray(r*m.W,(r+1)*m.W);
  const all=()=>{const b=new Uint32Array(m.W);b.fill(0xffffffff);if(m.N%32)b[m.W-1]=0xffffffff>>>(32-m.N%32);return b};
  const scope=f.assortment??(m.assortment?.status==='complete'?'active':'archive');
  const scopeMask=scope==='pictured'||scope==='observed'||scope==='active'?row(m.offsets[scope==='pictured'?'photo':scope==='active'?'recent':'observed']):all();
  const fixed=scopeMask.slice();
  // Exact source attributes are ANDed with all explicit selected filters later.
  // They never override an explicit field selection or combine different variants.
  for(const constraint of intent.constraints){
   if(constraint.kind==='type'){const {values,bits}=await getQueryTypes(m),i=values.indexOf(constraint.value);if(i<0)fixed.fill(0);else and(fixed,bits.subarray(i*m.W,(i+1)*m.W))}
   else{const field=m.fields.findIndex(f=>f.id===constraint.kind),v=m.valueNames.findIndex((name,i)=>name===constraint.value&&m.valueFields[i]===field);if(v<0)fixed.fill(0);else and(fixed,row(m.offsets.value+v))}
  }
  if(saved){const wanted=new Set(saved),mask=new Uint32Array(m.W),allIDs=await getIDs();for(let i=0;i<allIDs.length;i++)if(wanted.has(allIDs[i]))set(mask,i);and(fixed,mask)}
  const selected=new Map<number,Uint32Array>();
  for(const [k,values] of Object.entries(f.values)){const field=m.fields.findIndex(x=>x.id===k),mask=new Uint32Array(m.W);for(let i=0;i<m.V;i++)if(m.valueFields[i]===field&&values.includes(m.valueNames[i]))or(mask,row(m.offsets.value+i));selected.set(field,mask)}
  const apply=(start:Uint32Array,except=-1)=>{const x=start.slice();for(const [field,mask] of selected)if(field!==except)and(x,mask);return x};
  const catIndex=f.category==='__uncategorized'?m.C-1:m.nodes.findIndex(n=>n.id===f.category);
  const withinCategory=(mask:Uint32Array)=>{const x=mask.slice();if(catIndex>=0)and(x,row(catIndex));return x};
  // Staging only: plan computed from unfiltered query and validated exact catalog IDs by server adapter.
  // Same bounded plan is reused as filters or pagination change; all masks and counts use its union.
  const priority:number[]=[];
  if(semanticPlan&&semanticPlan.rank.length>0&&!saved&&!f.searchMode&&scope==='active'&&semanticPlan.query===f.q&&semanticPlan.rank.length<=10&&new Set(semanticPlan.rank).size===semanticPlan.rank.length&&semanticPlan.rank.every(x=>/^\d{10}$/.test(x))){
   const ids=await getIDs(),ordinals=semanticPlan.rank.map(id=>ids.indexOf(id));
   if(ordinals.every(i=>i>=0)){
    const {values,bits}=await getQueryTypes(m),typeIndex=values.indexOf(semanticPlan.type);
    if(typeIndex>=0){const typed=bits.subarray(typeIndex*m.W,(typeIndex+1)*m.W);
     if(ordinals.every(i=>test(typed,i)&&test(scopeMask,i)))for(const i of ordinals){if(test(fixed,i))priority.push(i)}
    }
   }
  }

  const lexicalMask=async(plan:QueryIntent)=>{
   const rankTokens=[...new Set(tokens(plan.normalized))],lexical=new Set(tokens(plan.lexical)),q=countsOnly?[...lexical]:rankTokens;
   if(rankTokens.length>12)throw Error('Try a shorter search (12 unique words maximum).');
   const queryMask=fixed.slice(),scores=new Uint8Array(countsOnly?0:m.N);
   const postings=new Map(await bounded([...new Set(q.map(shardKey))],async s=>[s,await memo<Record<string,number[]>>('tokens-'+s+'.json')] as const));
   for(const t of q){const map=postings.get(shardKey(t))!,bits=new Uint32Array(m.W);for(const v of Object.hasOwn(map,t)?map[t]:[]){const i=Math.floor(v/10);if(lexical.has(t))set(bits,i);if(!countsOnly)scores[i]+=v%10}if(lexical.has(t))and(queryMask,bits)}
   return {queryMask,scores};
  };
  // For an incomplete interpretation, preserve the exact original textual
  // ranking whenever it still has matches under the SAME fixed constraints.
  // Normalized lexical recovery is used only when the original has zero.
  let built:{queryMask:Uint32Array;scores:Uint8Array}|undefined;
  if(intent.mode==='normalized'&&intent.normalized!==intent.raw){
   const originalPlan={...intent,mode:intent.constraints.length?'normalized' as const:'legacy' as const,normalized:intent.raw,lexical:intent.raw};
   const original=await lexicalMask(originalPlan);
   // Semantic union uses one query-only lexical branch for counts and all filter/paging changes.
   // Native fallback behavior remains unchanged when no validated semantic plan is supplied.
   const lockQueryBranch=priority.length>0;
   if(count(lockQueryBranch?original.queryMask:apply(withinCategory(original.queryMask)))){intent=originalPlan;built=original}
  }
  const {queryMask,scores}=built??await lexicalMask(intent);
  for(const i of priority)set(queryMask,i);
  const inCategory=withinCategory(queryMask);
  return {m,c,g,G,f,intent,scores,row,scopeMask,queryMask,apply,inCategory,familyCount,priority};
 }
 const suggestionCache=new Map<string,{query:string;count:number}[]>();
 async function suggest(prefix:string,context:string,shouldStop:()=>boolean=()=>false){
  if(prefix.trim().length<2)return [];
  const key=prefix.slice(0,100).toLowerCase()+'|'+context,prior=suggestionCache.get(key);if(prior)return prior;
  const valid:{query:string;count:number}[]=[];
  // No article details, ranking, swatches or images are loaded for suggestions.
  // Every count is a complete article-level mask followed by distinct families.
  for(const candidate of completionCandidates(prefix,14)){
   if(shouldStop())return [];
   const params=new URLSearchParams(context);params.set('q',candidate);params.delete('mode');
   const {apply,inCategory,familyCount}=await prepareSearch(params.toString(),undefined,true);
   const count=familyCount(apply(inCategory));if(count>0)valid.push({query:candidate,count});if(valid.length>=6)break;
  }
  if(shouldStop())return [];
  suggestionCache.set(key,valid);if(suggestionCache.size>32)suggestionCache.delete(suggestionCache.keys().next().value!);return valid;
 }
 function rankOrdinals(prepared:Awaited<ReturnType<typeof prepareSearch>>,result:Uint32Array,offset=0,limit=36){
  const {m,g,G,f,scores,row,priority}=prepared;
  const photo=row(m.offsets.photo),pindices:number[]=[],seenFamilies=new Uint8Array(G);let seen=0;
  const accept=(i:number)=>{if(seenFamilies[g[i]])return;seenFamilies[g[i]]=1;if(seen++>=offset)pindices.push(i)};
  // Name order is ordinal order. For relevance, bucket by score then authentic
  // photo priority, preserving the exact previous deterministic tie order.
  if(f.sort==='name'){const reps=new Int32Array(G);reps.fill(-1);for(let i=0;i<m.N;i++)if(test(result,i)){const old=reps[g[i]];if(old<0||(!test(photo,old)&&test(photo,i)))reps[g[i]]=i}const ordered=Array.from(reps).filter(i=>i>=0).sort((a,b)=>a-b);pindices.push(...ordered.slice(offset,offset+limit))}
  else {for(const i of priority){if(test(result,i))accept(i);if(pindices.length===limit)break}const buckets:number[][]=Array.from({length:218},()=>[]);for(let i=0;i<m.N;i++)if(test(result,i))buckets[scores[i]*2+Number(test(photo,i))].push(i);
    for(let b=buckets.length-1;b>=0&&pindices.length<limit;b--)for(const i of buckets[b]){accept(i);if(pindices.length===limit)break}
  }
  return pindices;
 }
 async function seedRanks(query:string,limit=10){
  if(!Number.isSafeInteger(limit)||limit<1||limit>10)throw Error('invalid seed limit');
  const prepared=await prepareSearch(query),mask=prepared.apply(prepared.inCategory);
  const ids=await getIDs();
  return rankOrdinals(prepared,mask,0,limit).map(i=>ids[i]);
 }
 async function search(query:string,offset=0,saved?:string[],semanticPlan?:{query:string;rank:string[];type:string}){
  const prepared=await prepareSearch(query,saved,false,semanticPlan);
  const {m,g,G,f,intent,scores,row,scopeMask,queryMask,apply,inCategory,familyCount,priority}=prepared;
  const categoryPool=apply(queryMask),categoryCounts:Record<string,number>={};
  for(let i=0;i<m.C;i++){const n=familyCount(categoryPool,row(i));if(n)categoryCounts[i===m.C-1?'__uncategorized':m.nodes[i].id]=n}
  const result=apply(inCategory),facetCounts:Record<string,Record<string,number>>={},facetKnown:Record<string,number>={};
  const fieldMasks=m.fields.map((field,i)=>{const mask=apply(inCategory,i);facetCounts[field.id]={};facetKnown[field.id]=familyCount(mask,row(m.offsets.known+i));return mask});
  for(let i=0;i<m.V;i++){const field=m.valueFields[i],n=familyCount(fieldMasks[field],row(m.offsets.value+i));if(n)facetCounts[m.fields[field].id][m.valueNames[i]]=n}
  const total=familyCount(result),photo=row(m.offsets.photo),pindices=rankOrdinals(prepared,result,offset,36);
  const products=await details(m,pindices),scopeCounts=new Uint32Array(G);for(let i=0;i<m.N;i++)if(test(scopeMask,i))scopeCounts[g[i]]++;
  const variantCounts=Object.fromEntries(products.map((p,i)=>[p.id,scopeCounts[g[pindices[i]]]]));
  // Card alternatives must satisfy the complete result mask for this search, not
  // a union of other variants' attributes; details intentionally show all scope options.
  const cardOptions:Record<string,CardSwatch[]>={};
  if(m.swatchVersion===1&&pindices.length){
   const {dictionary,codes}=await getSwatches(m),pageGroups=new Map(pindices.map(i=>[g[i],[] as number[]]));
   for(let i=0;i<m.N;i++)if(test(result,i))pageGroups.get(g[i])?.push(i);
   for(const [j,rep] of pindices.entries()){
    const rest=pageGroups.get(g[rep])!.filter(i=>i!==rep).sort((a,b)=>Number(test(photo,b))-Number(test(photo,a))||scores[b]-scores[a]||a-b);
    const choices=[rep],used=new Set([codes[rep]]);
    // Prefer visually distinct labels among the first four; keep exact duplicate
    // articles selectable in the detail drawer rather than inventing colours.
    for(const i of rest)if(!used.has(codes[i])&&choices.length<4){choices.push(i);used.add(codes[i])}
    for(const i of rest)if(!choices.includes(i)&&choices.length<4)choices.push(i);
    cardOptions[products[j].id]=choices.map(ordinal=>{const [colour,colourFamily,appearance]=dictionary[codes[ordinal]];return {ordinal,colour,colourFamily,appearance}});
   }
  }
  return {results:products,variantCounts,cardOptions,total,categoryCounts,categoryTotal:familyCount(categoryPool),facetCounts,facetKnown,reviewed:familyCount(result,row(m.offsets.reviewed)),...(intent.mode!=='legacy'?{interpretation:intent}:{}),...(priority.length?{semanticExpanded:true}: {})};
 }
 return {meta:getMeta,search,seedRanks,item,variants,preview,navigation,suggest,semanticEligible,sleeveEligible};
}
export async function staticLoad(name:string):Promise<ArrayBuffer>{
 const res=await fetch('/data/shop-bits/'+name+'.gz',{credentials:'same-origin'});
 if(!res.ok||!res.body)throw Error('Search index is unavailable. Try again.');
 const raw=await res.arrayBuffer(),bytes=new Uint8Array(raw);
 // A host may serve .gz as explicit bytes or apply HTTP Content-Encoding and
 // the browser already decodes it. Avoid double-decompression in the latter case.
 if(bytes[0]!==31||bytes[1]!==139)return raw;
 if(typeof DecompressionStream==='function')return new Response(new Response(raw).body!.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 const decompressed=gunzipSync(bytes);return decompressed.buffer.slice(decompressed.byteOffset,decompressed.byteOffset+decompressed.byteLength) as ArrayBuffer;
}
