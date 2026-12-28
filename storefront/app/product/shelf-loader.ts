import type {Product} from '../shop/model.ts';
import type {Scope} from './pdp-model.ts';
import {inScope} from './pdp-model.ts';
import {parseShelfManifest,verifyIDOrder,decodeShelfJSON,verifyShard,supportedShelfScope,shelfOrdinals,validateCandidates,type ShelfManifest} from './shelf-model.ts';

export const SHELF_BASE='/data/similar/v6-top3';
type Read=(url:string,signal:AbortSignal)=>Promise<Uint8Array>;
type Preview=(ordinal:number,signal:AbortSignal)=>Promise<Product>;
const read:Read=async(url,signal)=>{
 const response=await fetch(url,{credentials:'same-origin',signal});
 if(!response.ok)throw Error('No approved shelf data');const contentLength=Number(response.headers.get('content-length'));if(contentLength>4_000_000)throw Error('Shelf payload too large');
 const bytes=new Uint8Array(await response.arrayBuffer());if(bytes.length>4_000_000)throw Error('Shelf payload too large');return bytes;
};
type Corpus={manifest:ShelfManifest;ids:string[];lookup:Map<string,number>};
const stopped=(s:AbortSignal)=>{if(s.aborted)throw Error('Cancelled')};
/** No pending request cache: cancellation in one PDP never cancels another. Only
 * validated completed corpus and bounded decoded shards persist. */
export function createShelfLoader(readBytes:Read=read){
 let corpus:Corpus|undefined;
 const cache=new Map<string,unknown>();
 return async function loadShelf(seed:Product,scope:Scope,preview:Preview,signal:AbortSignal):Promise<Product[]>{
  try{
   if(!supportedShelfScope(scope)||!inScope(seed,scope))return [];
   stopped(signal);
   if(!corpus){
    const raw=await readBytes(SHELF_BASE+'/manifest.json.gz',signal);stopped(signal);
    const manifest=parseShelfManifest(decodeShelfJSON(raw,2_000_000));if(!manifest)return [];
    const ids=await verifyIDOrder(manifest,await readBytes('/data/shop-bits/ids.json.gz',signal));stopped(signal);
    if(!ids)return [];corpus={manifest,ids,lookup:new Map(ids.map((id,i)=>[id,i]))};
   }
   const {manifest,ids,lookup}=corpus,ordinal=lookup.get(seed.id);
   if(ordinal===undefined)return [];
   const entry=manifest.shards.find(x=>x.shard===Math.floor(ordinal/manifest.shelfSize));if(!entry)return [];
   const name=entry.name,version=manifest.ranker+':'+manifest.idOrderSHA256+':'+entry.sha256;
   let shard=cache.get(version);
   if(!shard){
    const raw=await readBytes(SHELF_BASE+'/shards/'+name,signal);stopped(signal);
    shard=await verifyShard(entry,raw);stopped(signal);if(!shard)return [];cache.set(version,shard);while(cache.size>8)cache.delete(cache.keys().next().value!);
   }else{cache.delete(version);cache.set(version,shard)}
   const candidates=shelfOrdinals(shard,scope,ordinal,manifest.catalogArticles);if(!candidates.length)return [];
   const products: (Product|null)[]=[];
   for(let i=0;i<candidates.length;i+=4){stopped(signal);products.push(...await Promise.all(candidates.slice(i,i+4).map(async ordinal=>{try{return await preview(ordinal,signal)}catch{return null}})))}
   stopped(signal);return validateCandidates(seed,scope,ids,candidates,products);
  }catch{return []}
 }
}
export const loadSimilarShelf=createShelfLoader();
