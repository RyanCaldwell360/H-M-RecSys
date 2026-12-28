import type {ReviewedTitle} from './title-labels.ts';
import {interpretQuery,intentMatches} from './query-intent.ts';
export type Node = {id:string;label:string;definition:string;parent:string|null};
export type Dimension = {id:string;label:string;definition:string;applicability:string;multiValued:boolean;values:{id:string;label:string;definition:string}[]};
export type Facet = {dimension:string;value:string;evidence:string};
export type Product = {id:string;productCode?:string;name:string;sourceName?:string;displayLabel?:ReviewedTitle;description:string;type:string;colour:string;colourFamily:string;department:string;appearance:string;path:string[];facetReviewed:boolean;facets:Facet[];image?:string;observedPurchaseCount?:number;lastObservedPurchase?:string;recentPurchaseCount?:number};
export type Assortment={status:"sample"|"complete";start:string;end:string;daysObserved:number;observedArticleCount:number;transactionRows:number;windowDays:number;note:string;source?:string;sourceRows?:number;sourceDateMin?:string;sourceDateMax?:string;aggregateSha256?:string};
export type CardSwatch={ordinal:number;colour:string;colourFamily:string;appearance:string};
export type ProductScope={archive:number;active:number;pictured:number;observed:number};
export type Catalog = {schemaVersion:number;productScope?:ProductScope;assortment?:Assortment;scope:{products:number;catalogSize:number;reviewedFacets:number;categoryAssigned:number;photos:number};nodes:Node[];dimensions:Dimension[];products:Product[]};
export type Filters = {q:string;category:string;values:Record<string,string[]>;sort:'relevance'|'name';searchMode?:'text';assortment?:'archive'|'pictured'|'observed'|'active'};
export const blankFilters = ():Filters=>({q:'',category:'',values:{},sort:'relevance'});
const aliasGroups = [
 ['pants','trousers'],['jumper','jumpers','sweater','sweaters','pullover','pullovers'],
 ['sneaker','sneakers','trainer','trainers'],['tee','tees','tshirt','tshirts'],
 ['gray','grey'],['swimsuit','swimsuits','swimwear'],['pyjama','pyjamas','pajama','pajamas','pjs'],
 ['zipper','zip','zipped'],['camisole','camisoles','cami','camis'],
 ['hoodie','hoodies'],['jean','jeans'],['dress','dresses'],['blouse','blouses'],['shirt','shirts'],
 ['top','tops'],['bottom','bottoms'],['shoe','shoes'],['jacket','jackets'],['coat','coats'],
 ['short','shorts'],['skirt','skirts'],['legging','leggings'],['tight','tights'],['sock','socks'],
 ['cardigan','cardigans'],['boot','boots'],['bra','bras'],['sport','sports'],['bag','bags'],
 ['kid','kids','children'],['woman','women','ladies'],['man','men','menswear'],
 ['sleeve','sleeves','sleeved'],['knit','knitted','knitwear'],['fitted','fit'],['rib','ribbed'],['waist','waisted'],['neck','neckline']
];
const aliases = new Map(aliasGroups.flatMap(g=>g.map(x=>[x,g[0]] as const)));
const stopWords=new Set(['a','an','the','in','with','and','for','of','to']);
export function tokens(input:string):string[]{
 return input.normalize('NFKD').replace(/\p{Diacritic}/gu,'').toLowerCase().replace(/t[\s-]+shirts?\b/g,'tshirt').match(/[\p{L}\p{N}]+/gu)?.map(t=>aliases.get(t)??t).filter(t=>!stopWords.has(t))??[];
}
export type Indexed = {product:Product;name:Set<string>;category:Set<string>;details:Set<string>;all:Set<string>;fields:Record<string,string[]>};
const known=(s:string)=>s.trim()&&!/^unknown|undefined|other$/i.test(s);
export function createIndex(data:Catalog){
 const nodes=new Map(data.nodes.map(n=>[n.id,n]));
 const dims=new Map(data.dimensions.map(d=>[d.id,d]));
 const entries:Indexed[]=data.products.map(p=>{
  const name=new Set(tokens(p.name));const category=new Set(tokens(p.path.map(id=>nodes.get(id)?.label??'').filter(label=>!label.includes('&')&&!label.includes('/')).join(' ')));
  const attributeText=p.facets.map(f=>dims.get(f.dimension)?.values.find(v=>v.id===f.value)?.label??'').join(' ');
  const details=new Set(tokens([p.type,p.description,p.colour,p.colourFamily,p.department,p.appearance,attributeText,p.id,p.productCode??''].join(' ')));
  const fields:Record<string,string[]>={department:[p.department],colour:[p.colourFamily],appearance:[p.appearance]};
  for (const f of p.facets) (fields[f.dimension]??=[]).push(f.value);
  return {product:p,name,category,details,all:new Set([...name,...category,...details]),fields};
 });
 const fields=[{id:'department',label:'Department',values:[...new Set(data.products.map(p=>p.department))].filter(known).sort().map(x=>({id:x,label:x}))},
 {id:'colour',label:'Colour',values:[...new Set(data.products.map(p=>p.colourFamily))].filter(known).sort().map(x=>({id:x,label:x}))},
 ...data.dimensions.map(d=>({id:d.id,label:d.label,values:d.values})),
 {id:'appearance',label:'Pattern (catalog)',values:[...new Set(data.products.map(p=>p.appearance))].filter(known).sort().map(x=>({id:x,label:x}))}];
 return {nodes,dims,entries,fields,assortment:data.assortment};
}
export type Index=ReturnType<typeof createIndex>;
export function parseFilters(params:URLSearchParams,index:Index):Filters{
 const values:Record<string,string[]>={};
 for(const f of index.fields){const allowed=new Set(f.values.map(v=>v.id));const selected=params.getAll(f.id).filter(v=>allowed.has(v));if(selected.length)values[f.id]=[...new Set(selected)];}
 const cat=params.get('category')??'';
 const requested=params.get('assortment'), complete=index.assortment?.status==='complete';
 // The old sample-observed route refers to the verified recent window once complete.
 // Saved articles remain discoverable even after their last historical purchase ages out.
 const assortment=requested==='pictured'||requested==='archive'?requested:requested==='observed'?(complete?'active':'observed'):complete?(params.get('saved')==='1'&&requested!=='active'?'archive':'active'):undefined;
 return {q:(params.get('q')??'').slice(0,200),category:index.nodes.has(cat)||cat==='__uncategorized'?cat:'',values,sort:params.get('sort')==='name'?'name':'relevance',...(assortment?{assortment}:{}),...(params.get('mode')==='text'?{searchMode:'text' as const}:{})};
}
export function serializeFilters(filters:Filters){
 const p=new URLSearchParams();if(filters.q.trim())p.set('q',filters.q.trim());if(filters.category)p.set('category',filters.category);if(filters.sort!=='relevance')p.set('sort',filters.sort);if(filters.assortment)p.set('assortment',filters.assortment);if(filters.searchMode==='text')p.set('mode','text');
 for(const [k,v] of Object.entries(filters.values)) for(const value of v)p.append(k,value);return p.toString();
}
function satisfiesFields(e:Indexed, values:Filters['values'], except?:string){
 return Object.entries(values).every(([key,selection])=>key===except||!selection.length||selection.some(v=>e.fields[key]?.includes(v)));
}
function within(e:Indexed,category:string){return !category||(category==='__uncategorized'?!e.product.path.length:e.product.path.includes(category));}
function matchesQuery(e:Indexed,q:string[]){return q.every(t=>e.all.has(t));}
function score(e:Indexed,q:string[]){return q.reduce((s,t)=>s+(e.name.has(t)?5:0)+(e.category.has(t)?3:0)+(e.details.has(t)?1:0),0);}
export function familyKey(p:Product){return p.productCode?"product:"+p.productCode:"article:"+p.id;}
export function evaluate(index:Index,filters:Filters){
 let intent=interpretQuery(filters.q,filters.searchMode==='text');
 const scope=filters.assortment??(index.assortment?.status==='complete'?'active':'archive');
 const inScope=(e:Indexed)=>scope==='pictured'?!!e.product.image:scope==='observed'?(e.product.observedPurchaseCount??0)>0:scope==='active'&&index.assortment?.status==='complete'?(e.product.recentPurchaseCount??0)>0:true;
 if(intent.mode==='normalized'&&intent.normalized!==intent.raw){
  const original=[...new Set(tokens(intent.raw))];
  if(index.entries.some(e=>inScope(e)&&matchesQuery(e,original)&&intentMatches(e.product,intent)&&within(e,filters.category)&&satisfiesFields(e,filters.values)))intent={...intent,mode:intent.constraints.length?'normalized':'legacy',normalized:intent.raw,lexical:intent.raw};
 }
 const q=[...new Set(tokens(intent.normalized))],lexical=[...new Set(tokens(intent.lexical))];
 const searched=index.entries.filter(e=>matchesQuery(e,lexical)&&intentMatches(e.product,intent)&&inScope(e));
 const categoryPool=searched.filter(e=>satisfiesFields(e,filters.values));
 const categoryFamilies:Record<string,Set<string>>={};
 for(const e of categoryPool){for(const id of e.product.path.length?e.product.path:["__uncategorized"])(categoryFamilies[id]??=new Set()).add(familyKey(e.product));}
 const categoryCounts=Object.fromEntries(Object.entries(categoryFamilies).map(([k,v])=>[k,v.size]));
 const inCategory=searched.filter(e=>within(e,filters.category));
 const results=inCategory.filter(e=>satisfiesFields(e,filters.values));
 const facetCounts:Record<string,Record<string,number>>={};
 const facetKnown:Record<string,number>={};
 for(const field of index.fields){
  const counts:Record<string,Set<string>>={}, knownFamilies=new Set<string>();
  for(const e of inCategory){if(!satisfiesFields(e,filters.values,field.id))continue;const values=e.fields[field.id]??[],key=familyKey(e.product);if(values.length)knownFamilies.add(key);for(const v of new Set(values))(counts[v]??=new Set()).add(key);}
  facetCounts[field.id]=Object.fromEntries(Object.entries(counts).map(([k,v])=>[k,v.size]));facetKnown[field.id]=knownFamilies.size;
 }
 const sorted=results.map(e=>({product:e.product,score:score(e,q)})).sort((a,b)=>filters.sort==='name'?Number(!!b.product.image)-Number(!!a.product.image)||a.product.name.localeCompare(b.product.name)||a.product.id.localeCompare(b.product.id): b.score-a.score||Number(!!b.product.image)-Number(!!a.product.image)||a.product.name.localeCompare(b.product.name)||a.product.id.localeCompare(b.product.id));
 const seen=new Set<string>(), distinct=sorted.filter(e=>{const key=familyKey(e.product);if(seen.has(key))return false;seen.add(key);return true});
 if(filters.sort==='name')distinct.sort((a,b)=>a.product.name.localeCompare(b.product.name)||a.product.id.localeCompare(b.product.id));
 return {results:distinct.map(e=>e.product),categoryCounts,categoryTotal:new Set(categoryPool.map(e=>familyKey(e.product))).size,facetCounts,facetKnown,reviewed:new Set(results.filter(e=>e.product.facetReviewed).map(e=>familyKey(e.product))).size};
}
export function ancestors(index:Index,category:string):Node[]{
 const path:Node[]=[];let n=index.nodes.get(category);const seen=new Set<string>();
 while(n&&!seen.has(n.id)){seen.add(n.id);path.unshift(n);n=n.parent?index.nodes.get(n.parent):undefined;}return path;
}
export function toggleValue(filters:Filters,field:string,value:string):Filters {
 const values={...filters.values};const old=values[field]??[];const next=old.includes(value)?old.filter(v=>v!==value):[...old,value];if(next.length)values[field]=next;else delete values[field];return {...filters,values};
}
