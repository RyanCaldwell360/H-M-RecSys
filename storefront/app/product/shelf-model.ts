import {gunzipSync} from 'fflate';
import type {Product} from '../shop/model.ts';
import {validArticle,inScope,type Scope} from './pdp-model.ts';
export type ShelfScope='active'|'archive';
export const supportedShelfScope=(scope:Scope):scope is ShelfScope=>scope==='active'||scope==='archive';
export type ShardEntry={shard:number;name:string;bytes:number;sha256:string;keysSHA256:string;canonicalSHA256?:string};
export type ShelfManifest={schemaVersion:1;module:'similar';ranker:'v6';provider:'exact-necessary-group-unbounded';limit:3;catalogArticles:number;idOrderSHA256:string;idOrderCanonicalSHA256?:string;shelfSize:number;scopes:ShelfScope[];computedRows:number;complete:true;publishable:true;shards:ShardEntry[]};
const record=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==='object'&&!Array.isArray(x);
const sha=(x:unknown):x is string=>typeof x==='string'&&/^[a-f0-9]{64}$/u.test(x);
export const SHELF_MAX=3, SHARD_SIZE=64, CATALOG_ARTICLES=105542;
export function parseShelfManifest(x:unknown):ShelfManifest|null{
 if(!record(x)||x.schemaVersion!==1||x.module!=='similar'||x.provider!=='exact-necessary-group-unbounded'||x.limit!==3||x.publishable!==true||x.complete!==true||
    x.ranker!=='v6'||x.catalogArticles!==CATALOG_ARTICLES||x.shelfSize!==SHARD_SIZE||!sha(x.idOrderSHA256)||
    (x.idOrderCanonicalSHA256!==undefined&&!sha(x.idOrderCanonicalSHA256))||!Array.isArray(x.scopes)||x.scopes.length!==2||!x.scopes.includes('archive')||!x.scopes.includes('active')||
    !Number.isSafeInteger(x.computedRows)||Number(x.computedRows)!==77_565||Number(x.computedRows)>CATALOG_ARTICLES*2||!Array.isArray(x.shards)||!x.shards.length||x.shards.length>Math.ceil(CATALOG_ARTICLES/SHARD_SIZE))return null;
 const seen=new Set<number>();for(const entry of x.shards){if(!record(entry)||!Number.isSafeInteger(entry.shard)||Number(entry.shard)<0||Number(entry.shard)>=Math.ceil(CATALOG_ARTICLES/SHARD_SIZE)||seen.has(Number(entry.shard))||entry.name!=='shelf-'+entry.shard+'.json.gz'||!Number.isSafeInteger(entry.bytes)||Number(entry.bytes)<=0||Number(entry.bytes)>300_000||!sha(entry.sha256)||!sha(entry.keysSHA256)||(entry.canonicalSHA256!==undefined&&!sha(entry.canonicalSHA256)))return null;seen.add(Number(entry.shard))}
 return x as unknown as ShelfManifest;
}
export function parseIDOrder(x:unknown,count:number):string[]|null{return Array.isArray(x)&&x.length===count&&x.every(validArticle)&&new Set(x).size===count?x:null}
export async function sha256(bytes:Uint8Array){const data=bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength) as ArrayBuffer;return [...new Uint8Array(await crypto.subtle.digest('SHA-256',data))].map(x=>x.toString(16).padStart(2,'0')).join('')}
export const gzipBytes=(b:Uint8Array)=>b[0]===31&&b[1]===139;
export function decodeShelfJSON(bytes:Uint8Array,maxDecoded:number):unknown{
 const decoded=gzipBytes(bytes)?gunzipSync(bytes):bytes;if(decoded.length>maxDecoded)throw Error('Shelf data too large');return JSON.parse(new TextDecoder().decode(decoded))
}
export async function verifyIDOrder(manifest:Pick<ShelfManifest,'catalogArticles'|'idOrderSHA256'|'idOrderCanonicalSHA256'>,bytes:Uint8Array){
 const ids=parseIDOrder(decodeShelfJSON(bytes,4_000_000),manifest.catalogArticles);if(!ids)return null;
 const exact=await sha256(bytes);
 if(exact===manifest.idOrderSHA256)return ids;
 if(manifest.idOrderCanonicalSHA256&&await sha256(new TextEncoder().encode(JSON.stringify(ids)))===manifest.idOrderCanonicalSHA256)return ids;
 return null;
}
export function shelfOrdinals(value:unknown,scope:ShelfScope,seedOrdinal:number,catalogSize:number):number[]{
 if(!record(value)||!Number.isSafeInteger(seedOrdinal)||seedOrdinal<0||seedOrdinal>=catalogSize)return [];
 const row=value[scope+':'+seedOrdinal];if(!Array.isArray(row)||row.length>SHELF_MAX||row.some(x=>!Number.isSafeInteger(x)||x<0||x>=catalogSize||x===seedOrdinal))return [];
 return [...new Set(row)] as number[];
}
export const distinctFamily=(p:Product)=>p.productCode?'product:'+p.productCode:'article:'+p.id;
export function exactNativePhoto(p:Product){return validArticle(p.id)&&typeof p.image==='string'&&/^\/_hm\/photo\/[a-f0-9]{64}\/\d+\/\d+\/\d{10}\.webp$/u.test(p.image)&&p.image.endsWith('/'+p.id+'.webp')}
export function validSimilarPhoto(p:Product){return p.image===undefined||p.image===null||p.image===''||exactNativePhoto(p)||p.image==='/products/'+p.id+'.jpg'}
export function validateCandidates(seed:Product,scope:ShelfScope,ids:string[],ordinals:number[],loaded:(Product|null)[]):Product[]{
 if(!inScope(seed,scope))return [];
 const used=new Set([distinctFamily(seed)]),out:Product[]=[];
 for(const [i,ordinal] of ordinals.entries()){const p=loaded[i];if(!p||!validArticle(p.id)||p.id!==ids[ordinal]||p.department!==seed.department||!validSimilarPhoto(p)||!inScope(p,scope)||used.has(distinctFamily(p)))continue;used.add(distinctFamily(p));out.push(p)}
 return out;
}

export async function verifyShard(entry:ShardEntry,bytes:Uint8Array){
 const data=decodeShelfJSON(bytes,300_000);if(!record(data))return null;
 if(bytes.length===entry.bytes&&await sha256(bytes)===entry.sha256)return data;
 // Site may apply HTTP Content-Encoding gzip; only explicitly pinned canonical
 // payload digest is a safe alternative, never trust matching filenames alone.
 if(entry.canonicalSHA256){
   const ordered=Object.fromEntries(Object.entries(data).sort(([a],[b])=>a<b?-1:a>b?1:0));
   if(await sha256(new TextEncoder().encode(JSON.stringify(ordered)))===entry.canonicalSHA256)return data;
 }
 return null;
}
