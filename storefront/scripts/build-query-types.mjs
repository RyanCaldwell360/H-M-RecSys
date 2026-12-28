/** Exact ordinal-aligned source product-type bitsets, additive to the frozen catalog. */
import {readFileSync,writeFileSync,readdirSync} from 'node:fs';
import {gzipSync,gunzipSync} from 'node:zlib';
import {pathToFileURL} from 'node:url';
const root=new URL('../public/data/shop-bits/',import.meta.url);
export function writeQueryTypes(products,out=root){
 const values=[...new Set(products.map(p=>p.type))].sort(),byType=new Map(values.map((type,i)=>[type,i])),W=Math.ceil(products.length/32),bits=new Uint32Array(values.length*W);
 for(const [i,p] of products.entries()){const row=byType.get(p.type);if(row===undefined)throw Error('Missing source product type');bits[row*W+(i>>>5)]|=1<<(i&31)}
 const bin=gzipSync(new Uint8Array(bits.buffer),{level:9}),json=gzipSync(JSON.stringify(values),{level:9});
 writeFileSync(new URL('query-types.bin.gz',out),bin);writeFileSync(new URL('query-types.json.gz',out),json);
 return {version:1,types:values.length,bytes:bin.length+json.length};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
 const read=n=>JSON.parse(gunzipSync(readFileSync(new URL(n+'.gz',root))).toString('utf8'));
 const names=readdirSync(root).filter(x=>/^products-\d+\.json\.gz$/.test(x)).sort((a,b)=>Number(a.split('-')[1].split('.')[0])-Number(b.split('-')[1].split('.')[0]));
 const products=names.flatMap(n=>read(n.slice(0,-3))),ids=read('ids.json'),meta=read('meta.json');
 if(products.length!==meta.N||products.length!==ids.length||!products.every((p,i)=>p.id===ids[i]))throw Error('Canonical product shards are not ordinal aligned');
 const info=writeQueryTypes(products);meta.queryTypeVersion=info.version;writeFileSync(new URL('meta.json.gz',root),gzipSync(JSON.stringify(meta),{level:9}));
 console.log('Exact source-type bitsets:',products.length,info);
}
