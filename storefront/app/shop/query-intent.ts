/** Conservative first-pass retail query interpretation.
 * Typed constraints are exact source attributes, never joined at product-family level.
 * Unknown, qualified, negated and ambiguous wording stays with the original lexical
 * engine (apart from safe audience possessives and two unambiguous swimsuit synonyms).
 */
export type QueryConstraint={kind:'department'|'colour'|'type';value:string;phrase:string};
export type QueryIntent={mode:'legacy'|'normalized'|'typed';raw:string;normalized:string;lexical:string;constraints:QueryConstraint[];residual:string[];fullyTyped:boolean};
type Entry={phrase:string;value:string;kind:QueryConstraint['kind']};
const words=(s:string)=>s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().match(/[\p{L}\p{N}]+/gu)??[];
const canonical=(s:string)=>words(s).join(' ');
export function normalizeShopQuery(input:string){
 const raw=input.slice(0,200);
 const audience=raw
  .replace(/\b(men|women|children|kids|ladies)(?:['’]s|['’]|s)(?=\W|$)/gi,(_,x:string)=>x.toLowerCase())
  .replace(/\bmenswear\b/gi,'men').replace(/\bwomenswear\b/gi,'women');
 const normalized=audience.replace(/\b(?:swimming[\s-]+costumes?|bathing[\s-]+suits?)\b/gi,'swimsuit');
 return {normalized,audienceChanged:audience!==raw};
}
function aliases(kind:Entry['kind'], entries:[string,string][]):Entry[]{return entries.flatMap(([forms,value])=>forms.split('|').map(phrase=>({phrase:canonical(phrase),value,kind}))).sort((a,b)=>b.phrase.split(' ').length-a.phrase.split(' ').length||b.phrase.length-a.phrase.length)}
const audienceEntries=aliases('department',[['men|man','Men'],['women|woman|ladies','Women'],['baby','Baby']]);
const colourEntries=aliases('colour',[['black','Black'],['white','White'],['blue','Blue'],['red','Red'],['pink','Pink'],['grey|gray','Grey'],['beige','Beige'],['green','Green'],['brown','Brown'],['yellow','Yellow'],['orange','Orange'],['purple|lilac','Lilac Purple'],['turquoise','Turquoise']]);
const typeEntries=aliases('type',[
 ['t shirt|t shirts|tshirt|tshirts|tee|tees','T-shirt'],
 ['sweater|sweaters|jumper|jumpers','Sweater'],['hoodie|hoodies','Hoodie'],
 ['cardigan|cardigans','Cardigan'],['jacket|jackets','Jacket'],['coat|coats','Coat'],
 ['blazer|blazers','Blazer'],['dress|dresses','Dress'],['skirt|skirts','Skirt'],['shorts','Shorts'],
 ['trousers|pants','Trousers'],['sneaker|sneakers|trainer|trainers','Sneakers'],
 ['sunglasses','Sunglasses'],['scarf|scarves','Scarf'],['bra|bras','Bra'],
 ['swimsuit|swimsuits','Swimsuit'],['shirt|shirts','Shirt'],['blouse|blouses','Blouse'],
 ['sock|socks','Socks'],['necklace|necklaces','Necklace'],['belt|belts','Belt'],
 ['bodysuit|bodysuits','Bodysuit'],['polo shirt|polo shirts','Polo shirt']
]);
const dictionary=[...typeEntries,...audienceEntries,...colourEntries].sort((a,b)=>b.phrase.split(' ').length-a.phrase.split(' ').length||b.phrase.length-a.phrase.length);
const ignored=new Set(['for','a','an','the','of','to','in']);
export function interpretQuery(input:string,textOnly=false,typeIndexReady=true):QueryIntent{
 const raw=input.slice(0,200),normalizedResult=normalizeShopQuery(raw),normalized=normalizedResult.normalized;
 const legacy=(value=raw):QueryIntent=>({mode:value!==raw?'normalized':'legacy',raw,normalized:value,lexical:value,constraints:[],residual:words(value),fullyTyped:false});
 if(textOnly)return legacy();
 const tokens=words(normalized),consumed=new Set<number>(),constraints:QueryConstraint[]=[];
 for(const term of dictionary){
  const phrase=term.phrase.split(' ');
  for(let start=0;start<=tokens.length-phrase.length;start++){
   if(phrase.some((w,i)=>w!==tokens[start+i]||consumed.has(start+i)))continue;
   // "baby blue" may be a shade, and a shade word must not become an audience.
   if(term.kind==='department'&&term.value==='Baby'&&tokens[start+1]==='blue')continue;
   // Ambiguous audience/colour/type combinations are left to the textual engine.
   phrase.forEach((_,i)=>consumed.add(start+i));
   if(!constraints.some(c=>c.kind===term.kind&&c.value===term.value))constraints.push({kind:term.kind,value:term.value,phrase:term.phrase});
  }
 }
 const residual=tokens.filter((w,i)=>!consumed.has(i)&&!ignored.has(w));
 const uniqueKinds=['department','colour','type'].every(k=>constraints.filter(c=>c.kind===k).length<=1);
 // "men and women" / shade qualifiers / unknown attribute words cannot be silently removed.
 if(constraints.length&&uniqueKinds&&!residual.length&&(!constraints.some(c=>c.kind==='type')||typeIndexReady)){
  return {mode:'typed',raw,normalized,lexical:'',constraints,residual,fullyTyped:true};
 }
 // An explicit audience possessive is safe to canonicalize; keep EVERY remaining
 // lexical term, and enforce the audience on the same article rather than relying
 // on incidental department words in an unrelated product description.
 const audience=constraints.filter(c=>c.kind==='department');
 if(normalizedResult.audienceChanged&&uniqueKinds&&audience.length===1){
  return {mode:'normalized',raw,normalized,lexical:normalized,constraints:audience,residual,fullyTyped:false};
 }
 return legacy(normalized);
}
export function intentMatches(product:{department:string;colourFamily:string;type:string},intent:QueryIntent){
 return intent.constraints.every(c=>c.kind==='department'?product.department===c.value:c.kind==='colour'?product.colourFamily===c.value:product.type===c.value);
}

// A bounded grammar for completions. Every proposed query is checked against
// actual article bitsets under the submitted department/scope before it is shown.
// This order is lexical/product vocabulary, not fabricated query popularity.
const primaryTypes=['t-shirts','shirts','dresses','hoodies','cardigans','sweaters','jackets','trousers','blouses','skirts','shorts','sneakers','coats','blazers','swimsuits','bras','socks','scarves','sunglasses','necklaces','belts','bodysuits','polo shirts'];
const primaryColours=['black','white','blue','grey','red','pink','beige','green','brown','yellow','orange','purple','turquoise'];
const primaryAudience=["men's","women's",'baby'];
const literalMaterials=['cotton','linen','wool','denim','lace','satin','cashmere','leather','silk','viscose','fleece','jersey','corduroy','chiffon'];
const aliasesForCompletion=['tees','jumpers','trainers','swimming costumes','bathing suits','pants','gray'];
export function completionCandidates(input:string,limit=14){
 const raw=input.slice(0,100);if(raw.trim().length<2)return [];
 // Normalize only complete audience/synonym tokens; prefix "mens" works as "men".
 const p=canonical(normalizeShopQuery(raw).normalized),trailing=/\s$/.test(raw);
 if(!p)return [];
 const prefix=p+(trailing?' ':'');
 const rawPrefix=canonical(raw)+(trailing?' ':'');
 const out:string[]=[],seen=new Set<string>();
 // Match exact leading query text after canonicalization. For a complete phrase,
 // optionally offer narrower type completions, never drop a user-entered word.
 function add(q:string){
  const n=canonical(normalizeShopQuery(q).normalized);
  if(!(n.startsWith(prefix)||canonical(q).startsWith(rawPrefix)||(!trailing&&n===p))||n===p)return;
  if(!seen.has(n)){seen.add(n);out.push(q)}
 }
 const audience=[...primaryAudience,'men','women','mens','womens'];
 // Alternate familiar spelling is handled by the query parser; output a
 // shopper-friendly canonical label instead of multiple near-duplicates.
 for(const t of [...primaryTypes,...aliasesForCompletion])add(t);
 for(const a of primaryAudience)for(const t of primaryTypes)add(a+' '+t);
 for(const c of [...primaryColours,...literalMaterials])for(const t of primaryTypes)add(c+' '+t);
 for(const a of primaryAudience)for(const c of primaryColours)for(const t of primaryTypes)add(a+' '+c+' '+t);
 // Preserve an already typed audience/color/material sequence using its
 // exact normalized words. This also handles "men " and "women black h".
 const pieces=p.split(' '),last=pieces.at(-1)!;
 const stem=trailing?p:pieces.slice(0,-1).join(' ');
 const stemWords=stem.split(' ').filter(Boolean);
 const allowedStem=new Set([...audience.map(x=>canonical(normalizeShopQuery(x).normalized)),...primaryColours,...literalMaterials]);
 if(stemWords.length<=3&&stemWords.every(x=>allowedStem.has(x))){
  for(const t of primaryTypes){if(trailing||canonical(t).startsWith(last))add((stem?stem+' ':'')+t)}
 }
 // Lexical prefix can end within a product-type synonym such as "swim".
 // Keep one semantic equivalent; do not produce fabricated synonyms.
 const semantic=new Set<string>(),result:string[]=[];
 for(const candidate of out){
  const plan=interpretQuery(candidate),signature=plan.fullyTyped?JSON.stringify(plan.constraints.map(c=>c.kind+':'+c.value).sort()):canonical(plan.normalized);
  if(semantic.has(signature))continue;semantic.add(signature);result.push(candidate);if(result.length>=limit)break;
 }
 return result;
}
