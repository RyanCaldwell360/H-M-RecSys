import type {Product} from '../shop/model.ts';
import type {Scope} from './pdp-model.ts';
import {verifyIDOrder,decodeShelfJSON,verifyShard,supportedShelfScope} from './shelf-model.ts';
import {parseStyleManifest,eligibleStyleSeed,styleScope,styleOrdinals,validateStyleCandidates,type StyleManifest} from './style-shelf-model.ts';

export const STYLE_BASE='/data/style-with/v5-top2';
type Read=(url:string,signal:AbortSignal)=>Promise<Uint8Array>;
type Preview=(ordinal:number,signal:AbortSignal)=>Promise<Product>;
const read:Read=async(url,signal)=>{
 const response=await fetch(url,{credentials:'same-origin',signal});if(!response.ok)throw Error('No approved styling data');
 const length=Number(response.headers.get('content-length'));if(length>4_000_000)throw Error('Too large');const bytes=new Uint8Array(await response.arrayBuffer());if(bytes.length>4_000_000)throw Error('Too large');return bytes;
};
type Corpus={manifest:StyleManifest;ids:string[];lookup:Map<string,number>};
const stopped=(s:AbortSignal)=>{if(s.aborted)throw Error('Cancelled')};
export function createStyleShelfLoader(readBytes:Read=read){
 let corpus:Corpus|undefined;const cache=new Map<string,unknown>();
 return async function load(seed:Product,scope:Scope,preview:Preview,signal:AbortSignal):Promise<Product[]>{
  try{
   const scoped=styleScope(scope);if(!scoped||!supportedShelfScope(scope)||!eligibleStyleSeed(seed,scope))return [];stopped(signal);
   if(!corpus){
    const manifest=parseStyleManifest(decodeShelfJSON(await readBytes(STYLE_BASE+'/manifest.json.gz',signal),2_000_000));stopped(signal);if(!manifest)return [];
    const ids=await verifyIDOrder(manifest,await readBytes('/data/shop-bits/ids.json.gz',signal));stopped(signal);if(!ids)return [];
    corpus={manifest,ids,lookup:new Map(ids.map((id,i)=>[id,i]))};
   }
   const {manifest,ids,lookup}=corpus,ordinal=lookup.get(seed.id);if(ordinal===undefined)return [];
   const entry=manifest.shards.find(x=>x.shard===Math.floor(ordinal/manifest.shelfSize));if(!entry)return [];
   const version=manifest.ranker+':'+manifest.idOrderSHA256+':'+entry.sha256;
   let shard=cache.get(version);
   if(!shard){
    shard=await verifyShard(entry,await readBytes(STYLE_BASE+'/shards/'+entry.name,signal));stopped(signal);if(!shard)return [];
    cache.set(version,shard);while(cache.size>8)cache.delete(cache.keys().next().value!);
   }else{cache.delete(version);cache.set(version,shard)}
   const candidates=styleOrdinals(shard,scoped,ordinal,manifest.catalogArticles);if(!candidates.length)return [];
   const loaded=await Promise.all(candidates.map(async i=>{try{return await preview(i,signal)}catch{return null}}));stopped(signal);
   return validateStyleCandidates(seed,scope,ids,candidates,loaded);
  }catch{return []}
 }
}
export const loadStyleShelf=createStyleShelfLoader();
