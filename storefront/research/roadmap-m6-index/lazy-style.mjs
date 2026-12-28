// Isolated "Style with" lookup. Separate from Similar Products. The host binds exact catalog release digest.
const complements={fresh_tops:['fresh_bottoms','fresh_shoes','fresh_jackets_coats'],fresh_bottoms:['fresh_tops','fresh_shoes','fresh_jackets_coats'],fresh_dresses_one_pieces:['fresh_shoes','fresh_jackets_coats','fresh_bags_cases'],fresh_jackets_coats:['fresh_tops','fresh_bottoms','fresh_shoes'],fresh_shoes:['fresh_bottoms','fresh_tops','fresh_dresses_one_pieces'],fresh_accessories:['fresh_tops','fresh_bottoms','fresh_dresses_one_pieces'],fresh_bags_cases:['fresh_tops','fresh_bottoms','fresh_dresses_one_pieces']};
export async function getExactStyle({seed,ordinal,scope,ids,manifest,catalogDigest,rankerVersion,load,details}){
 const root=seed.path?.[0];const allowed=complements[root];
 if(!allowed||!['active','archive'].includes(scope)||!Number.isInteger(ordinal)||ordinal<0||ids[ordinal]!==seed.id)return [];
 if(scope==='active'&&!(seed.recentPurchaseCount>0))return [];
 if(manifest.schemaVersion!==1||manifest.module!=='style-with'||manifest.ranker!==rankerVersion||manifest.idOrderSHA256!==catalogDigest||manifest.catalogArticles!==ids.length||manifest.shelfSize!==64)return [];
 let data;try{data=await load('style-'+Math.floor(ordinal/64)+'.json.gz')}catch{return []}
 const key=(scope==='active'?'historical':'archive')+':'+ordinal;
 if(!Object.hasOwn(data,key)||!Array.isArray(data[key])||data[key].length>3)return [];
 const ii=data[key];
 if(ii.some(i=>!Number.isInteger(i)||i<0||i>=ids.length||i===ordinal)||new Set(ii).size!==ii.length)return [];
 let rows;try{rows=await details(ii)}catch{return []}
 if(!Array.isArray(rows)||rows.length!==ii.length)return [];
 const fams=new Set(),roles=new Set(),seedFam=seed.productCode||seed.id;
 for(let j=0;j<rows.length;j++){
  const p=rows[j];if(!p||p.id!==ids[ii[j]]||p.department!==seed.department||(scope==='active'&&!(p.recentPurchaseCount>0)))return [];
  const fam=p.productCode||p.id,role=p.path?.[0];if(fam===seedFam||fams.has(fam)||!allowed.includes(role)||roles.has(role)||!p.image||!p.image.endsWith('/'+p.id+'.webp'))return [];
  fams.add(fam);roles.add(role);
 }
 return rows;
}
