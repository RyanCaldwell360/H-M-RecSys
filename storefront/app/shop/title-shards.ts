import type {Product} from './model.ts';
import {parseReviewedTitles,withReviewedTitle} from './title-labels.ts';
import {TITLE_ARTICLE_N,TITLE_SHARD_SIZE,TITLE_SHARD_COUNT,TITLE_PRESENCE_FILE,TITLE_MANIFEST_FILE,TITLE_SHARD_COUNT as COUNT,TITLE_PRESENCE_SHA,TITLE_MANIFEST_SHA,TITLE_OVERLAY_PREFIX} from './title-overlay-data.ts';
type Load=(name:string)=>Promise<ArrayBuffer>;
type Parsed=ReturnType<typeof parseReviewedTitles>;
const hex=(bytes:Uint8Array)=>Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
async function matches(buf:ArrayBuffer,expected:string){
 if(!globalThis.crypto?.subtle)return false;
 return hex(new Uint8Array(await crypto.subtle.digest('SHA-256',buf)))===expected;
}
/** Optional fail-closed title assets. No ID index or full label map loaded for search. */
export function createReviewedTitleShards(load:Load){
 let presence:Promise<Uint8Array|null>|undefined,manifest:Promise<Uint8Array|null>|undefined;
 const cache=new Map<number,Promise<Parsed>>();
 const verified=async(name:string,length:number,hash:string)=>{
  try{const b=await load(name);if(b.byteLength!==length||!await matches(b,hash))return null;return new Uint8Array(b)}catch{return null}
 };
 const getPresence=()=>presence??=verified(TITLE_PRESENCE_FILE,Math.ceil(TITLE_ARTICLE_N/8),TITLE_PRESENCE_SHA);
 const getManifest=()=>manifest??=verified(TITLE_MANIFEST_FILE,COUNT*32,TITLE_MANIFEST_SHA);
 const eligible=(bits:Uint8Array,ordinal:number)=>Number.isSafeInteger(ordinal)&&ordinal>=0&&ordinal<TITLE_ARTICLE_N&&Boolean(bits[ordinal>>>3]&(1<<(ordinal&7)));
 const getShard=(i:number):Promise<Parsed>=>{
  let p=cache.get(i);
  if(p){cache.delete(i);cache.set(i,p);return p}
  p=(async()=>{
   const hashes=await getManifest();
   if(!hashes||!Number.isSafeInteger(i)||i<0||i>=TITLE_SHARD_COUNT)return new Map();
   const expected=hashes.subarray(i*32,(i+1)*32);if(expected.every(v=>v===0))return new Map();
   try{
    const b=await load(TITLE_OVERLAY_PREFIX+'-'+i+'.json');
    if(b.byteLength>1024*1024||!await matches(b,hex(expected)))return new Map();
    return parseReviewedTitles(JSON.parse(new TextDecoder().decode(b)));
   }catch{return new Map()}
  })();
  cache.set(i,p);if(cache.size>32)cache.delete(cache.keys().next().value!);return p;
 };
 async function hydrate(products:Product[],ordinals:number[],catalogN:number):Promise<Product[]>{
  if(catalogN!==TITLE_ARTICLE_N||products.length!==ordinals.length)return products;
  const bits=await getPresence();if(!bits)return products;
  const needed=[...new Set(ordinals.filter(i=>eligible(bits,i)).map(i=>Math.floor(i/TITLE_SHARD_SIZE)))];
  if(!needed.length)return products; // no manifest or shard on the default zero-label page
  const loaded=new Map<number,Parsed>();
  for(let i=0;i<needed.length;i+=6){const batch=needed.slice(i,i+6);for(const [shard,entries] of await Promise.all(batch.map(async shard=>[shard,await getShard(shard)] as const)))loaded.set(shard,entries)}
  // Exact article ID and raw source identity checked in withReviewedTitle; never join by family.
  return products.map((product,j)=>{
   const ordinal=ordinals[j];if(!eligible(bits,ordinal))return product;
   const entries=loaded.get(Math.floor(ordinal/TITLE_SHARD_SIZE));return entries?withReviewedTitle(product,entries):product;
  });
 }
 return {hydrate,prefetch:(catalogN:number)=>catalogN===TITLE_ARTICLE_N?getPresence():Promise.resolve(null)};
}
