/** Derive an ordinal-aligned compact colour/pattern index from canonical article records.
 *  No image bytes or source metadata are modified. The index contains only verified
 *  source labels, with one uint16 dictionary code per article.
 */
import {readFileSync,writeFileSync,readdirSync} from 'node:fs';
import {gzipSync,gunzipSync} from 'node:zlib';
import {pathToFileURL} from 'node:url';
const root=new URL('../public/data/shop-bits/',import.meta.url);
export function createSwatchIndex(products){
 const lookup=new Map(),dictionary=[],codes=new Uint16Array(products.length);
 for(const [i,p] of products.entries()){
  const tuple=[p.colour,p.colourFamily,p.appearance];
  if(tuple.some(x=>typeof x!=='string'))throw Error('Missing canonical colour/appearance label '+p.id);
  const key=JSON.stringify(tuple);
  if(!lookup.has(key)){if(dictionary.length>=65536)throw Error('Swatch dictionary too large');lookup.set(key,dictionary.length);dictionary.push(tuple)}
  codes[i]=lookup.get(key);
 }
 return {codes,dictionary};
}
export function writeSwatchIndex(products,out=root){
 const {codes,dictionary}=createSwatchIndex(products);
 const bin=gzipSync(new Uint8Array(codes.buffer),{level:9}),json=gzipSync(JSON.stringify(dictionary),{level:9});
 writeFileSync(new URL('swatches.bin.gz',out),bin);writeFileSync(new URL('swatches.json.gz',out),json);
 return {version:1,dictionary:dictionary.length,bytes:bin.length+json.length};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 const read=n=>JSON.parse(gunzipSync(readFileSync(new URL(n+'.gz',root))).toString('utf8'));
 const names=readdirSync(root).filter(x=>/^products-\d+\.json\.gz$/.test(x)).sort((a,b)=>Number(a.split('-')[1].split('.')[0])-Number(b.split('-')[1].split('.')[0]));
 const products=names.flatMap(n=>read(n.slice(0,-3))),ids=read('ids.json'),meta=read('meta.json');
 if(products.length!==meta.N||products.length!==ids.length||!products.every((p,i)=>p.id===ids[i]))throw Error('Canonical product shards are not ordinal aligned');
 const info=writeSwatchIndex(products);meta.swatchVersion=info.version;writeFileSync(new URL('meta.json.gz',root),gzipSync(JSON.stringify(meta),{level:9}));
 console.log('Card swatches indexed without rebuilding canonical product data:',products.length,info);
}
