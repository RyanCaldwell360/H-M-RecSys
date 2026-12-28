import type {Catalog,Filters,Product} from '../shop/model';
export type Scope=NonNullable<Filters['assortment']>;
export const validArticle=(id:unknown):id is string=>typeof id==='string'&&/^\d{10}$/.test(id);
export function resolveScope(raw:string|null,complete:boolean):Scope{
 if(raw==='archive'||raw==='pictured')return raw;
 if(raw==='observed')return complete?'active':'observed';
 return complete?'active':'archive';
}
export function originURL(raw:string|null):string|null{
 if(!raw||raw.length>4096||!raw.startsWith('/shop')||raw.startsWith('//'))return null;
 try{const u=new URL(raw,'https://pdp.local');if(u.origin!=='https://pdp.local'||u.pathname!=='/shop')return null;u.searchParams.delete('item');return u.pathname+u.search;}catch{return null;}
}
export function productURL(id:string,scope:Scope,from?:string|null){
 if(!validArticle(id))throw Error('Invalid article');
 const query=new URLSearchParams({assortment:scope});const origin=originURL(from??null);if(origin)query.set('from',origin);return '/product/'+id+'?'+query.toString();
}
export function parseProductLocation(path:string,search:string){
 const params=new URLSearchParams(search);
 const id=path.split('/').filter(Boolean).at(-1)??'';
 return {id,scope:params.get('assortment'),from:originURL(params.get('from'))};
}
export function legacyProductURL(search:string,complete:boolean){
 const p=new URLSearchParams(search),id=p.get('item');if(id===null)return null;
 p.delete('item');const from='/shop'+(p.size?'?'+p:'');const q=new URLSearchParams({assortment:resolveScope(p.get('assortment')??(p.get('saved')==='1'?'archive':null),complete),from});
 return '/product/'+(validArticle(id)?id:'invalid')+'?'+q;
}
export function inScope(p:Product,scope:Scope){return scope==='active'?(p.recentPurchaseCount??0)>0:scope==='pictured'?!!p.image:scope==='observed'?(p.observedPurchaseCount??0)>0:true;}
export function optionLabel(p:Product,options:Product[]){
 const pattern=p.appearance&&p.appearance!=='Solid'&&p.appearance!=='Unknown'?' · '+p.appearance:'';
 const duplicate=options.some(v=>v.id!==p.id&&v.colour===p.colour&&v.appearance===p.appearance);
 return (p.colour==='Unknown'?'Colour not supplied':p.colour)+pattern+(duplicate?' · '+p.id.slice(-3):'');
}
export function familyOptions(selected:Product,options:Product[]){
 const family=selected.productCode;
 const distinct=new Map<string,Product>();distinct.set(selected.id,selected);
 for(const p of options)if(family?p.productCode===family:p.id===selected.id)distinct.set(p.id,p);
 return [...distinct.values()].sort((a,b)=>a.colour.localeCompare(b.colour)||a.appearance.localeCompare(b.appearance)||a.id.localeCompare(b.id));
}
const groups=[
 ['Material & fabric',['material','fabric','lining']],
 ['Shape & fit',['fit','neckline','sleeve_length','rise','leg_shape','hem_length']],
 ['Design & function',['closure','waist_adjustment','performance','pattern_detail','support','cup_construction']]
] as const;
const labels:Record<string,string>={material:'Material',fabric:'Fabric',fit:'Fit',neckline:'Neckline / collar',hem_length:'Length',rise:'Waist rise',performance:'Functional features',pattern_detail:'Pattern / detail',support:'Support'};
export function productDetails(p:Product,dimensions:Catalog['dimensions']){
 return groups.map(([label,fields])=>({label,rows:fields.flatMap(field=>{
 const dim=dimensions.find(d=>d.id===field);if(!dim)return [];
 // Only explicit, nonempty evidence which is literally present in supplied source record.
 const values=[...new Set(p.facets.filter(f=>f.dimension===field&&f.evidence?.trim()&&[p.description,p.sourceName??"",p.name].join(" ").toLowerCase().includes(f.evidence.trim().toLowerCase())).map(f=>dim.values.find(v=>v.id===f.value)?.label).filter((v):v is string=>!!v))];
 return values.length?[{label:labels[field]??dim.label,values}]:[];
 })})).filter(g=>g.rows.length);
}
export const SAVED_KEY='hm-shop-saved-v1';
export function decodeSaved(raw:string|null):Set<string>{try{const a=JSON.parse(raw??'[]');return new Set(Array.isArray(a)?a.filter(validArticle):[])}catch{return new Set()}}
export type BrowseSnapshot={url:string;limit:number;scrollY:number;family:string;article:string;expanded?:string[];more?:string[];showMoreFacets?:boolean;timestamp:number};
const SNAPSHOT_KEY='hm-pdp-browse-v1';
export function saveBrowseSnapshot(s:BrowseSnapshot,storage:Storage=sessionStorage){if(originURL(s.url)===s.url&&validArticle(s.article))try{storage.setItem(SNAPSHOT_KEY,JSON.stringify(s))}catch{}}
export function readBrowseSnapshot(url:string,storage:Storage=sessionStorage,historySnapshot?:unknown):BrowseSnapshot|null{
 try{const s=(historySnapshot??JSON.parse(storage.getItem(SNAPSHOT_KEY)||'null')) as BrowseSnapshot|null;if(!s||s.url!==originURL(url)||!validArticle(s.article)||!Number.isSafeInteger(s.limit)||s.limit<36||s.limit>50000||!Number.isFinite(s.scrollY)||s.scrollY<0||Date.now()-s.timestamp>24*3600000)return null;return s;}catch{return null}
}
