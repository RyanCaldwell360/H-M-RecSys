import {readFileSync,mkdirSync,writeFileSync,rmSync,readdirSync,statSync} from 'node:fs';
import {gzipSync} from 'node:zlib';
import {tokens,familyKey} from '../app/shop/model.ts';
import {shardKey} from '../app/shop/shard-key.ts';
import {writeSwatchIndex} from './build-card-swatches.mjs';
import {writeQueryTypes} from './build-query-types.mjs';
const d=JSON.parse(readFileSync(process.argv[2],'utf8')),out=new URL('../public/data/shop-bits/',import.meta.url);
rmSync(out,{recursive:true,force:true});mkdirSync(out,{recursive:true});
const put=(file,data)=>writeFileSync(new URL(file+'.gz',out),gzipSync(typeof data==='string'||ArrayBuffer.isView(data)?data:JSON.stringify(data),{level:9}));
const productOrder=(a,b)=>a.name.localeCompare(b.name)||a.id.localeCompare(b.id);d.products.sort(productOrder);
const known=s=>s.trim()&&!/^unknown|undefined|other$/i.test(s);
const fields=[{id:'department',label:'Department',values:[...new Set(d.products.map(p=>p.department))].filter(known).sort().map(x=>({id:x,label:x}))},{id:'colour',label:'Colour',values:[...new Set(d.products.map(p=>p.colourFamily))].filter(known).sort().map(x=>({id:x,label:x}))},...d.dimensions.map(f=>({id:f.id,label:f.label,values:f.values})),{id:'appearance',label:'Pattern (catalog)',values:[...new Set(d.products.map(p=>p.appearance))].filter(known).sort().map(x=>({id:x,label:x}))}];
const valueLookup=new Map(),valueFields=[],valueNames=[];
const addValue=(f,i,v)=>{const key=f.id+'\0'+v;if(!valueLookup.has(key)){valueLookup.set(key,valueNames.length);valueFields.push(i);valueNames.push(v)}};
for(const [i,f] of fields.entries()){for(const v of f.values)addValue(f,i,v.id);if(['department','colour','appearance'].includes(f.id))for(const v of new Set(d.products.map(p=>p[f.id==='colour'?'colourFamily':f.id])))addValue(f,i,v)}
const N=d.products.length,W=Math.ceil(N/32),C=d.nodes.length+1,V=valueNames.length,F=fields.length,offsets={category:0,value:C,known:C+V,photo:C+V+F,observed:C+V+F+1,recent:C+V+F+2,reviewed:C+V+F+3};
const buf=new Uint32Array((C+V+F+4)*W);
const set=(row,i)=>buf[row*W+(i>>>5)]|=1<<(i&31);
const nodeLookup=new Map(d.nodes.map((n,i)=>[n.id,i])),nodeMap=new Map(d.nodes.map(n=>[n.id,n.label])),facetMap=new Map(d.dimensions.flatMap(f=>f.values.map(v=>[f.id+'\0'+v.id,v.label])));
const postings=Array.from({length:256},()=>Object.create(null)),ids=[],photos={};const size=32;
const groupLookup=new Map(),groups=new Uint32Array(N),scopeGroups={archive:new Set(),active:new Set(),pictured:new Set(),observed:new Set()};
for(const [i,p] of d.products.entries()){
 ids.push(p.id);
 const key=familyKey(p);if(!groupLookup.has(key))groupLookup.set(key,groupLookup.size);const group=groupLookup.get(key);groups[i]=group;scopeGroups.archive.add(group);if(p.image)scopeGroups.pictured.add(group);if(p.observedPurchaseCount)scopeGroups.observed.add(group);if(p.recentPurchaseCount)scopeGroups.active.add(group);
 if(p.path.length){for(const id of p.path)set(nodeLookup.get(id),i)}else set(C-1,i);
 if(p.image){set(offsets.photo,i);if(p.image==='/products/'+p.id+'.jpg')photos[i]=p} // only the 20 legacy JPEG cache entries, not the full photo catalog
 if(p.observedPurchaseCount)set(offsets.observed,i);if(p.recentPurchaseCount)set(offsets.recent,i);if(p.facetReviewed)set(offsets.reviewed,i);
 const vals=[valueLookup.get('department\0'+p.department),valueLookup.get('colour\0'+p.colourFamily),valueLookup.get('appearance\0'+p.appearance),...p.facets.map(f=>valueLookup.get(f.dimension+'\0'+f.value))];
 for(const v of new Set(vals)){if(v===undefined)throw Error('Missing field');set(offsets.value+v,i);set(offsets.known+valueFields[v],i)}
 const name=new Set(tokens(p.name)),category=new Set(tokens(p.path.map(id=>nodeMap.get(id)??'').filter(x=>!x.includes('&')&&!x.includes('/')).join(' ')));
 const details=new Set(tokens([p.type,p.description,p.colour,p.colourFamily,p.department,p.appearance,p.facets.map(f=>facetMap.get(f.dimension+'\0'+f.value)??'' ).join(' '),p.id,p.productCode??''].join(' ')));
 for(const t of new Set([...name,...category,...details]))(postings[shardKey(t)][t]??=[]).push(i*10+(name.has(t)?5:0)+(category.has(t)?3:0)+(details.has(t)?1:0));
 if((i+1)%size===0||i===N-1)put('products-'+Math.floor(i/size)+'.json',d.products.slice(i-i%size,i+1));
}
for(const [i,p] of postings.entries())put('tokens-'+i+'.json',p);
put('ids.json',ids);put('groups.bin',new Uint8Array(groups.buffer));put('photos.json',photos);put('core.bin',new Uint8Array(buf.buffer));
const swatches=writeSwatchIndex(d.products,out),queryTypes=writeQueryTypes(d.products,out);
put('meta.json',{schemaVersion:1,swatchVersion:swatches.version,queryTypeVersion:queryTypes.version,scope:d.scope,nodes:d.nodes,dimensions:d.dimensions,assortment:d.assortment,fields,groupSize:groupLookup.size,productScope:Object.fromEntries(Object.entries(scopeGroups).map(([k,v])=>[k,v.size])),N,W,C,V,F,valueFields,valueNames,offsets,shardSize:size});
const names=readdirSync(out), sizes=names.map(x=>statSync(new URL(x,out)).size);console.log({files:names.length,total:sizes.reduce((a,b)=>a+b,0),largest:Math.max(...sizes),core:statSync(new URL('core.bin.gz',out)).size,metadata:statSync(new URL('meta.json.gz',out)).size,ids:statSync(new URL('ids.json.gz',out)).size,scope:d.scope});
