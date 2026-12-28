// Read-only offline research prototype. All predicates apply to one article before grouping.
export const norm=s=>String(s??'').toLowerCase().normalize('NFKD').replace(/\p{M}/gu,'').replace(/['’]/g,'').replace(/[^a-z0-9]+/g,' ').trim();
const alias=(entries)=>entries.flatMap(([a,b])=>a.split('|').map(x=>[norm(x),b])).sort((a,b)=>b[0].length-a[0].length);
const types=alias([
 ['t shirt|t shirts|tee|tees','T-shirt'],['sweater|sweaters|jumper|jumpers','Sweater'],['hoodie|hoodies','Hoodie'],['sweatshirt|sweatshirts','Sweater'],['cardigan|cardigans','Cardigan'],['jacket|jackets','Jacket'],['coat|coats','Coat'],['raincoat|raincoats',['Coat','Jacket']],['blazer|blazers','Blazer'],['dress|dresses','Dress'],['skirt|skirts','Skirt'],['shorts','Shorts'],['trousers|pants','Trousers'],['jeans','Trousers'],['leggings|tights','Leggings/Tights'],['sneakers|trainers','Sneakers'],['boots',['Boots','Bootie']],['sandals',['Sandals','Heeled sandals']],['handbag|handbags|bag|bags',['Bag','Cross-body bag','Shoulder bag','Tote bag']],['sunglasses','Sunglasses'],['earring|earrings',['Earring','Earrings']],['scarf|scarves','Scarf'],['bra|bras','Bra'],['swimsuit|swimsuits|swimming costume|bathing suit','Swimsuit'],['pajamas|pyjamas',['Pyjama set','Pyjama jumpsuit/playsuit']],['shirt|shirts','Shirt'],['blouse|blouses','Blouse'],['top|tops',['Top','Vest top','T-shirt']],['sock|socks','Socks'],['necklace|necklaces','Necklace'],['chino|chinos','Trousers'],['camisole|camisoles',['Vest top','Top']]
]);
const departments=alias([['men|mens','Men'],['women|womens|ladies','Women'],['kids|children|childrens',['Kids','Baby']],['baby','Baby'],['sport|sports','Sport']]);
const colors=alias([['black','Black'],['white','White'],['blue','Blue'],['red','Red'],['pink','Pink'],['gray|grey','Grey'],['beige','Beige'],['green','Green'],['brown','Brown'],['yellow','Yellow'],['purple|lilac','Lilac Purple'],['orange','Orange']]);
const attrs=alias([
 ['high waist|high waisted|high rise',['rise','high','high (?:waist(?:ed)?|rise)']],['low waist|low waisted|low rise',['rise','low','low (?:waist(?:ed)?|rise)']],
 ['wide leg',['leg_shape','wide','wide legs?']],['straight leg',['leg_shape','straight','straight legs?']],['skinny',['leg_shape','skinny','skinny']],['slim',['fit','slim','slim']],['flared',['leg_shape','flared','flared']],['cropped',['hem_length','cropped','cropped']],
 ['v neck',['neckline','v_neck','v neck']],['round neck|crew neck',['neckline','round','(?:round|crew) neck']],['long sleeve',['sleeve_length','long','long sleeves?']],['sleeveless',['sleeve_length','sleeveless','sleeveless']],
 ['padded',['cup_construction','padded','padded cups?|padded bra']],['unpadded|non padded',[null,null,'(?:unpadded|non padded)']],['underwired',['cup_construction','underwired','underwir(?:ed|e)']],
 ['striped',['pattern_detail','stripe','strip(?:e[ds]?|y)']],['drawstring',['closure','drawstring','drawstring']],['waterproof',['performance','waterproof','waterproof']],['water repellent',['performance','water_repellent','water repellent']],
 ...['cotton','linen','wool','viscose','cashmere','leather','suede','silk'].map(x=>[x,['material',x,x]]),
 ...['denim','lace','satin','fleece','corduroy','jersey','chiffon'].map(x=>[x,['fabric',x,x]]),
 ['velvet',['fabric','velvet_velour','velvet']],['rib knit',[null,null,'rib knit(?:ted)?']],['floral print',[null,null,'(?:floral|flower(?:ed|s)?)']],['crossbody|cross body',[null,null,'cross ?body']]
]);
const whole=(text,phrase)=>new RegExp('(?:^| )(?:'+phrase+')(?: |$)').test(text);
export function parse(query){
 let rest=norm(query),constraints=[],notes=[],category=null,department=null,color=null,unknown=[];
 function take(dictionary,kind){for(const [phrase,value] of dictionary){if(!whole(rest,phrase))continue;rest=(' '+rest+' ').replace(new RegExp(' '+phrase+'(?= )','g'),' ').trim().replace(/ +/g,' ');constraints.push({kind,phrase,value});}}
 take(departments,'department');take(colors,'colour');take(types,'type');take(attrs,'attribute');
 for(const x of ['for','a','the'])rest=rest.split(' ').filter(y=>y!==x).join(' ');
 // Season is a preference, not evidence of suitability. Explicit disclosure; only with known type+material.
 if(whole(rest,'summer')&&constraints.some(c=>c.kind==='type')&&constraints.some(c=>c.kind==='attribute'&&c.value[0]==='material')){rest=rest.replace(/\bsummer\b/,'').trim();notes.push('Summer preference was not verified; showing matching material and product type.');}
 unknown=rest.split(' ').filter(Boolean);return {query,constraints,unknown,notes};
}
export function prepare(p){return {...p,normalized:norm(p.name+' '+p.description),desc:norm(p.description),facets:p.facets??[]}}
const list=v=>Array.isArray(v)?v:[v];
export function match(p,parsed){
 const txt=p.normalized;let strength=0;
 for(const c of parsed.constraints){
  const {phrase,value,kind}=c;
  if(kind==='department'&&!list(value).includes(p.department))return null;
  if(kind==='colour'&&p.colourFamily!==value)return null;
  if(kind==='type'){
    if(!list(value).includes(p.type))return null;
    if(phrase==='jeans'&&!whole(txt,'jeans|denim'))return null;
    if(/^chinos?$/.test(phrase)&&!whole(txt,'chinos?'))return null;
    if(/^raincoats?$/.test(phrase)&&!whole(txt,'raincoat|rain jacket|waterproof'))return null;
    if(/^camisoles?$/.test(phrase)&&!whole(txt,'camisoles?|camis'))return null;
    if(/^sweatshirts?$/.test(phrase)&&!whole(txt,'sweatshirt(?:s| fabric)?'))return null;
  }
  if(kind==='attribute'){
   const [field,key,regex]=value;
   const facet=field&&p.facets.some(f=>f.dimension===field&&f.value===key);
   let literal=whole(p.desc,regex)||whole(norm(p.name),regex);
   if(['leather','suede'].includes(key)&&whole(txt,'(?:imitation|faux) '+key))return null;
   if(key==='padded'&&whole(txt,'(?:un|non )padded|without padding'))return null;
   if(!facet&&!literal)return null;
   strength+=Number(facet)*2+Number(literal);
  }
 }
 for(const term of parsed.unknown){if(!whole(txt,term))return null;strength++}
 return strength;
}
export function run(products,query,scope='active',limit=36){
 const parsed=parse(query),rank=[];
 for(const p of products){if(scope==='active'&&!p.recentPurchaseCount||scope==='pictured'&&!p.image)continue;const score=match(p,parsed);if(score!==null)rank.push([p,score]);}
 rank.sort((a,b)=>b[1]-a[1]||Number(!!b[0].image)-Number(!!a[0].image)||a[0].id.localeCompare(b[0].id));
 const seen=new Set(),results=[];for(const [p] of rank){const key=p.productCode??p.id;if(seen.has(key))continue;seen.add(key);if(results.length<limit)results.push(p)}
 return {parsed,total:seen.size,results};
}
// Candidate completions generated from catalog-supported contexts and verified by exact search.
// No unsupported suggestions; no prefix-based silent substitution of user's chosen constraints.
export function suggest(products,prefix,scope='active',limit=6){
 const p=norm(prefix);if(p.length<2)return [];
 const ends=p.endsWith(' ')||/\s$/.test(prefix),q=p.split(' '),last=q.pop(),start=q.join(' ');
 const labels=[...new Set([...types,...departments,...colors,...attrs].map(([s])=>s))].filter(x=>x.length>=3);
 const options=new Set();
 for(const label of labels){if(label.startsWith(p))options.add(label);if(!ends&&label.startsWith(last)&&start)options.add(start+' '+label);if(ends)options.add(p+' '+label)}
 const valid=[];
 for(const x of [...options].slice(0,120)){if(x===p)continue;const r=run(products,x,scope,1);if(r.total&&r.parsed.unknown.length===0)valid.push({query:x,count:r.total,representative:r.results[0].id})}
 return valid.sort((a,b)=>b.count-a.count||a.query.localeCompare(b.query)).slice(0,limit);
}
