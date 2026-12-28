/** Build-time compact authentic pictured family preview from canonical shop index.
 * No browser full-catalog fetch, no generated products, no article/name join. */
import fs from 'node:fs/promises';
import {gunzipSync,gzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {catalog} from '../app/data/catalog.ts';
import {createBitSearch} from '../app/shop/bitset-search.ts';
import {familyKey} from '../app/shop/model.ts';
const root=new URL('../public/data/shop-bits/',import.meta.url);
const read=async n=>await fs.readFile(new URL(n+'.gz',root));
const load=async n=>{const b=gunzipSync(await read(n));return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)};
const engine=createBitSearch(load),ids=JSON.parse(new TextDecoder().decode(await load('ids.json')));
const ordinals=new Map(ids.map((id,i)=>[id,i]));
const articles={},cards={};
const swatchKey=p=>JSON.stringify([p.colour,p.colourFamily,p.appearance]);
for(const seed of catalog){
 const representative=await engine.item(seed.id);
 if(!representative?.image||representative.id!==seed.id||!representative.productCode||representative.image!==seed.image)throw Error('Curated seed missing exact pictured article: '+seed.id);
 const scope=await engine.variants(seed.id,'assortment=pictured');
 const options=scope.filter(p=>p.image&&familyKey(p)===familyKey(representative));
 if(!options.some(p=>p.id===seed.id)||new Set(options.map(p=>p.id)).size!==options.length)throw Error('Invalid pictured family '+seed.id);
 const rest=options.filter(p=>p.id!==representative.id).sort((a,b)=>ordinals.get(a.id)-ordinals.get(b.id));
 const chosen=[representative],used=new Set([swatchKey(representative)]);
 for(const p of rest)if(chosen.length<4&&!used.has(swatchKey(p))){chosen.push(p);used.add(swatchKey(p))}
 for(const p of rest)if(chosen.length<4&&!chosen.some(v=>v.id===p.id))chosen.push(p);
 const swatches=chosen.map(p=>{
  const ordinal=ordinals.get(p.id);if(!Number.isSafeInteger(ordinal)||ids[ordinal]!==p.id)throw Error('Invalid article ordinal');
  if(articles[ordinal]&&JSON.stringify(articles[ordinal])!==JSON.stringify(p))throw Error('Conflicting exact article record');
  articles[ordinal]=p;return {ordinal,colour:p.colour,colourFamily:p.colourFamily,appearance:p.appearance};
 });
 cards[seed.id]={family:familyKey(representative),representativeOrdinal:ordinals.get(seed.id),optionCount:options.length,swatches};
}
const manifest={schemaVersion:1,scope:'pictured',idsSha256:createHash('sha256').update(await read('ids.json')).digest('hex'),cards,articles};
const out=JSON.stringify(manifest);
await fs.writeFile(new URL('../app/data/home-family-cards.json',import.meta.url),out+'\n');
console.log(JSON.stringify({seedArticles:catalog.length,families:new Set(Object.values(cards).map(c=>c.family)).size,previewArticles:Object.keys(articles).length,bytes:Buffer.byteLength(out),gzipBytes:gzipSync(out,{level:9}).length,manifestSha256:createHash('sha256').update(out+'\n').digest('hex')}));
