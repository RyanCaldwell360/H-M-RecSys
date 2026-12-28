// Independent second-pass autocomplete prototype; does not alter frozen search score run.
// Complete product queries over a typed vocabulary; semantic dedupe and article-level counting.
import {parse,run,norm,match} from './candidate.mjs';
const categories=['t-shirts','sweaters','hoodies','cardigans','jackets','coats','blazers','dresses','skirts','shorts','trousers','jeans','leggings','sneakers','boots','sandals','handbags','sunglasses','earrings','scarves','bras','swimsuits','pyjamas','shirts','blouses','tops','socks','necklaces'];
const aliases=['men','mens','women','womens','kids','baby','sport','black','white','blue','red','pink','grey','gray','green','beige','brown','yellow','high waist','high rise','wide leg','slim','skinny','cropped','padded','unpadded','underwired','linen','cotton','wool','lace','denim','satin','swimming costume','bathing suit','crossbody','trainers','pants'];
function key(parsed){
 const k=parsed.constraints.map(c=>JSON.stringify([c.kind,c.value,c.kind==='type'&&['jeans','chinos','raincoat','camisole','sweatshirt'].includes(c.phrase)?c.phrase:null])).sort();
 return JSON.stringify([...new Set(k)]);
}
const validParsed=p=>p.unknown.length===0&&!p.notes.length&&new Set(p.constraints.filter(c=>['department','colour','type'].includes(c.kind)).map(c=>c.kind)).size===p.constraints.filter(c=>['department','colour','type'].includes(c.kind)).length;
// Attribute-only suggestions can be useful, but category-complete candidates take priority.
export function suggestions(products,prefix,scope='active',max=6){
 const p=norm(prefix);if(p.length<2)return [];
 const trail=/\s$/.test(prefix),parts=p.split(' '),tail=parts.pop(),start=parts.join(' '),options=new Set();
 const words=[...categories,...aliases];
 for(const term of words){
  if(!trail&&norm(term).startsWith(tail))options.add((start+' '+term).trim());
  if(norm(term).startsWith(p))options.add(term);
 }
 if(trail||validParsed(parse(p)))options.add(p);
 const full=new Set();
 for(const o of options){
  const x=parse(o);if(!validParsed(x))continue;
  if(o!==p&&x.constraints.some(c=>c.kind==='type'))full.add(o);
  if(!x.constraints.some(c=>c.kind==='type'))for(const cat of categories)full.add(o+' '+cat);
 }
 const results=new Map();
 for(const q of full){
  const t=parse(q);if(!validParsed(t)||!t.constraints.some(c=>c.kind==='type'))continue;
  const semanticKey=key(t);if(results.has(semanticKey))continue;
  const result=run(products,q,scope,1);
  if(result.total)results.set(semanticKey,{query:q,count:result.total,articleId:result.results[0].id,semanticKey});
 }
 return [...results.values()].sort((a,b)=>b.count-a.count||a.query.localeCompare(b.query)).slice(0,max);
}
// Separate exact facet path for M4 integration: AND fields on article then count unique family.
// Explicit filters never relaxed or cross-joined. This is a semantic oracle not an engine benchmark.
export function exactArticleFilter(p,filters){
 for(const [field,val] of Object.entries(filters)){
  const values=Array.isArray(val)?val:[val],pv=field==='colour'?[p.colourFamily]:field==='department'?[p.department]:field==='appearance'?[p.appearance]:p.facets.filter(f=>f.dimension===field).map(f=>f.value);
  if(!pv.some(v=>values.includes(v)))return false;
 }
 return true;
}
