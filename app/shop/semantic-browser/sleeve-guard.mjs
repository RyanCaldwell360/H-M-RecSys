/** Diagnostic only: suppress semantic priority for source-proven, mutually
 * exclusive sleeve contradictions; never infer missing values as negative. */
const allowed=new Set(['long','short','sleeveless','three_quarter']);
export function explicitSleeve(query){
 const q=String(query).normalize('NFKC').toLowerCase().replace(/[‐‑–—-]/g,' ');
 if(/\b(?:not|no|without|except|versus|vs|or)\b/.test(q))return null;
 const hits=[];
 for(const [v,r] of [['long',/\blong\s+sleeve(?:d|s)?\b/],['short',/\bshort\s+sleeve(?:d|s)?\b/],['sleeveless',/\bsleeveless\b/],['three_quarter',/\b(?:3\/4|three\s+quarter)\s+sleeve(?:d|s)?\b/]])if(r.test(q))hits.push(v);
 return hits.length===1?hits[0]:null;
}
export function sourceSleeve(product){
 if(product?.facetReviewed!==true||typeof product.description!=='string'||!Array.isArray(product.facets))return null;
 const known=new Set(product.facets.filter(f=>f.dimension==='sleeve_length'&&allowed.has(f.value)&&typeof f.evidence==='string'&&f.evidence.length>0&&product.description.toLowerCase().includes(f.evidence.toLowerCase())).map(f=>f.value));
 return known.size===1?[...known][0]:null;
}
export function contradicts(product,requested){
 const actual=sourceSleeve(product);return !!requested&&!!actual&&actual!==requested;
}
export async function sleeveGuard(engine,q,rank){
 const want=explicitSleeve(q);if(!want)return [...rank];
 if(typeof engine.sleeveEligible==='function')return engine.sleeveEligible(rank,want);
 const records=await Promise.all(rank.map(id=>engine.item(id)));
 return rank.filter((id,i)=>!contradicts(records[i],want));
}
