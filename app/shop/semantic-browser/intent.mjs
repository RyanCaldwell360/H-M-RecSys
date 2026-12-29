/** Conservative feature query inference for semantic retrieval. Local-only.
 * No fixture labels, user identifiers, or side effects. Abstain on ambiguous
 * requests rather than broadening them; explicit controls remain exact.
 */
const tok=s=>String(s).normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().match(/[\p{L}\p{N}]+/gu)??[];
const canon=s=>tok(s).join(' ');
const nativeTypes={
 'T-shirt':['t shirt','t shirts','tshirt','tshirts','tees','tee'],
 'Shirt':['shirt','shirts'],'Blouse':['blouse','blouses'],'Trousers':['trousers','pants','jeans','joggers','jogger','sweatpants'],
 'Dress':['dress','dresses'],'Skirt':['skirt','skirts'],'Shorts':['shorts'],'Vest top':['vest top','vest tops','tank top','tank tops','camisole','camisoles','cami'],
 'Sweater':['sweater','sweaters','jumper','jumpers','pullover','pullovers'],'Cardigan':['cardigan','cardigans'],
 'Hoodie':['hoodie','hoodies','hooded sweatshirt'],'Jacket':['jacket','jackets'],'Coat':['coat','coats','trench coat','trench coats'],'Blazer':['blazer','blazers'],
 'Boots':['boot','boots'],'Sneakers':['sneaker','sneakers','trainer','trainers'],'Ballerinas':['ballerina flats','ballerinas'],
 'Hat/beanie':['beanie','beanies','knitted hat'],'Bikini top':['bikini top','bikini tops'],'Bra':['bra','bras','sports bra','sports bras'],
 'Leggings/Tights':['leggings','tights','sports tights','sport tights'],'Jumpsuit/Playsuit':['jumpsuit','jumpsuits','playsuit','playsuits'],
 'Polo shirt':['polo shirt','polo shirts'],'Swimsuit':['swimsuit','swimsuits','bathing suit'],'Bodysuit':['bodysuit','bodysuits'],
 'Bag':['bag','bags','handbag','handbags'],'Scarf':['scarf','scarves'],'Socks':['sock','socks']
};
export const supportedSemanticTypes=Object.freeze(Object.keys(nativeTypes));
const color={black:'Black',white:'White',blue:'Blue',red:'Red',pink:'Pink',grey:'Grey',gray:'Grey',beige:'Beige',green:'Green',brown:'Brown',yellow:'Yellow',orange:'Orange',lilac:'Lilac Purple',purple:'Lilac Purple',turquoise:'Turquoise'};
const aud={men:'Men',man:'Men',mens:'Men',women:'Women',woman:'Women',womens:'Women',ladies:'Women',kids:'Kids',children:'Kids',baby:'Baby',divided:'Divided'};
const featureWords=new Set(('long short sleeve sleeves sleeveless shoulder shoulders off scoop v neck mock turtleneck collar collared crew roll rib ribbed knit knitted cable crocheted crochet linen cotton wool cashmere denim viscose satin silk leather suede lace mesh stretch stretchy twill jersey fleece corduroy chiffon high mid low waist waisted wide leg legs straight slim skinny relaxed loose oversized fitted cropped zip zipped zipper button buttons buttoned drawstring elastic elasticated pleated pleat wrap tie belted belt trench puff puffed tailored double breasted single padded padding underwire underwired wireless seamless pocket pockets cargo ribbed striped stripe stripes print printed patterned floral dotted polka dot leopard checked check gingham frayed raw hem water repellent resistant hood hooded cuff cuffs chunky sole soles platform pointed toe toes ankle midi maxi mini slip paperbag paper bag sports sport training workout slimfit tight tights lightweight heavy weight lined lining trim frill ruched ruffle ruffled ruffles panel panels front back open closed removable adjustable straps strap neckline flattering pull over pullover').split(' '));
const filler=new Set(('with in for a an the of to from and at on something looking want find me that has have featuring style i would like show please made up fit plus womens mens s').split(' '));
const blocked=new Set(('without no not neither nor except exclude excluding avoid non versus vs or similar alternative outfit outfits like replica knockoff only less more under between size sizes toddler boys girls maternity petite plus tall narrow widefit').split(' '));
const shades=new Set(['light','dark','bright','pale','deep','navy','khaki','cream','ivory','burgundy','charcoal','olive','mint','multi','multicolour','multicolor']);
const entries=Object.entries(nativeTypes).flatMap(([type,forms])=>forms.map(f=>({type,words:tok(f)}))).sort((a,b)=>b.words.length-a.words.length||b.words.join(' ').length-a.words.join(' ').length);
export function inferSemanticIntent(query,explicit={}) {
 const raw=String(query).trim(); const result=(reason)=>({gate:false,reason,type:null,filters:{}});
 if(!raw||raw.length>200)return result('blank_or_long');
 const normalized=raw.replace(/\b(men|women|children|kids|ladies)(?:['’]s|['’]|s)(?=\W|$)/gi,'$1');
 const words=tok(normalized);if(!words.length||words.some(w=>blocked.has(w)||/^\d+$/.test(w)))return result('ambiguous_or_negated');
 if(words.some((w,i)=>shades.has(w)&&(color[words[i+1]]||color[words[i-1]]))||words.some(w=>['navy','khaki','cream','ivory','burgundy','charcoal','olive','mint','multicolour','multicolor'].includes(w)))return result('shade_requires_exact_intent');
 if(words.some((w,i)=>w==='baby'&&words[i+1]==='blue'))return result('ambiguous_colour_audience');
 const used=new Set(),types=new Set(),cols=new Set(),depts=new Set();
 // Longest whole-word type compounds consume their words before short aliases.
 for(const ent of entries)for(let i=0;i+ent.words.length<=words.length;i++){
   if(ent.words.every((w,j)=>words[i+j]===w&&!used.has(i+j))){
      types.add(ent.type);ent.words.forEach((_,j)=>used.add(i+j));
   }
 }
 if(types.size!==1)return result('no_unique_native_type');
 for(let i=0;i<words.length;i++)if(!used.has(i)){
   const w=words[i]; if(color[w]){cols.add(color[w]);used.add(i)}
   else if(aud[w]){depts.add(aud[w]);used.add(i)}
 }
 if(cols.size>1||depts.size>1)return result('ambiguous_filters');
 const filters={};if(cols.size)filters.colour=[...cols][0];if(depts.size)filters.department=[...depts][0];
 for(const [k,v] of Object.entries(filters))if(explicit[k]!==undefined&&String(explicit[k])!==v)return result('explicit_filter_conflict');
 const features=words.filter((w,i)=>!used.has(i)&&featureWords.has(w));
 const other=words.filter((w,i)=>!used.has(i)&&!featureWords.has(w)&&!filler.has(w));
 if(!features.length)return result('no_feature_intent');
 if(other.length)return result('unresolved_terms');
 return {gate:true,reason:'conservative_feature_type',type:[...types][0],filters,featureCount:features.length};
}
