import type {Product} from '../shop/model.ts';
import {validArticle,inScope,type Scope} from './pdp-model.ts';
import {CATALOG_ARTICLES,SHARD_SIZE,distinctFamily,exactNativePhoto,type ShardEntry,type ShelfScope} from './shelf-model.ts';
type StyleScope='archive'|'historical';
export type StyleManifest={schemaVersion:1;module:'style-with';ranker:'v5';provider:'exact-profile-grouped';limit:2;catalogArticles:number;idOrderSHA256:string;idOrderCanonicalSHA256?:string;shelfSize:number;scopes:StyleScope[];computedRows:number;scopeRows:{archive:47165;historical:15768};complete:true;publishable:true;shards:ShardEntry[]};
const record=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==='object'&&!Array.isArray(x);
const sha=(x:unknown):x is string=>typeof x==='string'&&/^[a-f0-9]{64}$/u.test(x);
export const styleScope=(scope:Scope):StyleScope|null=>scope==='active'?'historical':scope==='archive'?'archive':null;
const adultDepartments=new Set(['Women','Men','Divided']);
type Role='tops'|'bottoms'|'dresses_one_pieces'|'jackets_coats'|'shoes'|'bags_cases';
const roots:Record<string,Role>={fresh_tops:'tops',fresh_bottoms:'bottoms',fresh_dresses_one_pieces:'dresses_one_pieces',fresh_jackets_coats:'jackets_coats',fresh_shoes:'shoes',fresh_bags_cases:'bags_cases'};
// V5 inherits V2 MAP, with attachments/accessories excluded; direction matters.
const allowed:Record<Role,Role[]>={tops:['bottoms','shoes','jackets_coats'],bottoms:['tops','shoes','jackets_coats'],dresses_one_pieces:['shoes','jackets_coats','bags_cases'],jackets_coats:['tops','bottoms','shoes'],shoes:['bottoms','tops','dresses_one_pieces'],bags_cases:['tops','bottoms','dresses_one_pieces']};
const roleWords:Record<Role,RegExp>={
 tops:/\b(?:tops?|shirts?|blouses?|t[ -]shirts?|polos?|jumpers?|sweaters?|pullovers?|cardigans?|hoodies?|sweatshirts?|vests?)\b/i,
 bottoms:/\b(?:trousers|pants|jeans|jeggings|leggings|tights|joggers|shorts|skirts?|chinos|culottes)\b/i,
 dresses_one_pieces:/\b(?:dress(?:es)?|jumpsuits?|dungarees|boiler\s+suits?|dungaree\s+shorts|playsuits?)\b/i,
 jackets_coats:/\b(?:jackets?|coats?|parkas?|blazers?|anoraks?|gilets?|windbreakers?|raincoats?|trench(?:\s+coat)?|shackets?|biker\s+jacket|car\s+coat)\b/i,
 shoes:/\b(?:boots?|shoes?|trainers?|sneakers?|sandals?|loafers?|moccasins?|pumps?|espadrilles?|ballet\s+flats?|slip[ -]ons?|high[ -]?tops?|hi[ -]?tops?|court\s+shoes|chelsea\s+boots|ballet\s+pumps?|wedges?|derby\s+shoes|slip[ -]?ons?)\b/i,
 bags_cases:/\b(?:handbags?|shoulder\s+bags?|cross[ -]?body\s+bags?|hobo\s+bags?|shopper(?:\s+bags?)?|tote(?:\s+bags?)?|backpacks?|rucksacks?)\b/i
};
const bagSpecial=/\b(?:laptop|sports?\s+kit|gym|training|hiking|travel\s+gear|school\s+bag|diaper\s+bag|changing\s+bag|camera\s+bag|sports?\s*bag)\b/i;
const specialEvent=/\b(?:wedding|bridal|bridesmaid|bride|prom\s+dress|christening|communion|costume|uniform|workwear\s+uniform|safety\s+(?:wear|boots|shoes)|protective\s+(?:clothing|equipment)|motorcycle\s+gear)\b/i;
const fitAge=/\b(?:maternity|mama|nursing|pregnancy|pregnant|breastfeeding|petite|plus[ -]size(?:d)?|under\s+the\s+tummy|over\s+the\s+tummy|for\s+(?:babies|infants|toddlers|children|kids)|baby\s+(?:bodysuit|romper|pyjamas|garment|bib|shoes)|newborn|toddler\s+sizes|infant\s+sizes|children.s\s+size|kids.\s+size)\b|(?<!\w)HM\+(?!\w)|(?<!\w)&denim\+(?!\w)/i;
const specialUse=/\b(?:pyjamas|pajamas|nightdress|nightgown|sleep\s*wear|swimsuit|bikini|swim\s+shorts|nursing\s+bra|underwear|lingerie|dog\s+(?:coat|jacket|top)|(?:coat|jacket|top|jumper|vest|garment)\s+for\s+(?:a\s+)?dogs?|charging\s+cable|smartphone\s+case|headphones|fancy\s+dress\s+costume|sports?\s+bodysuits?|bodysuits?|body\s+in\s+(?:jersey|lace|mesh|microfibre|stretch)|onesies?|romper\s+suits?)\b/i;
const specialShoe=/\b(?:slippers|house\s+shoes|bedroom\s+shoes|water\s+shoes|pool\s+shoes|dance\s+shoes|ballet\s+shoes\s+for\s+dance|pre[ -]walkers?|soft\s+sole\s+shoes)\b/i;
const sportGarment=/\b(?:sports?\s+(?:top|tank|vest|bra|shorts|trousers|jacket|tights|leggings|shirt|dress|bodysuit|wear)|running\s+(?:top|shorts|trousers|jacket|tights)|(?:training|workout|cycling|yoga|athletic)\s+(?:top|shorts|trousers|jacket|tights|leggings|wear)|fast[ -]drying\s+(?:functional\s+)?(?:fabric|material|jersey|mesh)|quick[ -]drying\s+(?:functional\s+)?(?:fabric|material|jersey|mesh))\b/i;
const athleticShoe=/\b(?:(?:running|training|athletic|sports?|football|tennis|basketball|gym|hiking)\s+(?:shoes|trainers|sneakers|boots)|(?:shoes|trainers|sneakers|boots)\s+(?:designed\s+)?for\s+(?:running|training|sports?|hiking|football|tennis|basketball|gym))\b/i;
const formal=/\b(?:suit\s+trousers|tux(?:edo)?|formal\s+(?:wear|outfit|jacket|dress|shoes)|cocktail\s+dress|evening\s+dress|tailored\s+blazer|tailored\s+suit)\b/i;
const techWeather=/\b(?:windbreaker|water[ -]repellent|waterproof|windproof|rain\s+jacket|raincoat|softshell)\b/i;
const roleText=(p:Product)=>p.description??'';
// Role must be explicit in opening source clause; raw names guard risk only.
export const productRole=(p:Product):Role|undefined=>{
 const role=roots[p.path[0]],child=p.path[1],d=roleText(p),name=p.name??'',negative=name+' '+d;
 if(!role||!child||!roleWords[role].test(d.split(/[.!?;\n]/,1)[0].slice(0,180))||specialEvent.test(negative)||fitAge.test(negative)||specialUse.test(d))return undefined;
 if(role==='bags_cases'&&(!['fresh_bags_cases_handbags','fresh_bags_cases_backpacks'].includes(child)||bagSpecial.test(negative)||/\bbags?\s+for\s+(?:sports?|training|gym|workout)\b/i.test(d)))return undefined;
 if(role==='shoes'&&(['fresh_shoes_slippers','fresh_shoes_dance_shoes','fresh_shoes_water_shoes','fresh_shoes_soft_sole_shoes'].includes(child)||specialShoe.test(d)))return undefined;
 if(role==='dresses_one_pieces'&&/\b(?:bodysuit|playsuit|romper|onesie)\b/i.test(name))return undefined;
 return role;
};
export const packedExactPhoto=exactNativePhoto;
export function eligibleStyleSeed(p:Product,scope:Scope){return !!styleScope(scope)&&adultDepartments.has(p.department)&&!!productRole(p)&&inScope(p,scope)&&packedExactPhoto(p)}
/** Release shards are already independently validated by V5 ranker; these
 * additional client checks prevent category/attachment or obvious technical
 * mismatch if a row is malformed. They do not establish physical fit. */
export function compatibleRolePair(seed:Product,p:Product,seedRole:Role,role:Role){
 if(!allowed[seedRole].includes(role))return false;
 const a=roleText(seed),b=roleText(p);
 const sportA=seedRole!=='shoes'&&sportGarment.test(a),sportB=role!=='shoes'&&sportGarment.test(b);
 const athleticA=seedRole==='shoes'&&athleticShoe.test(a),athleticB=role==='shoes'&&athleticShoe.test(b);
 const formalA=formal.test(a),formalB=formal.test(b);
 if((sportA&&role==='shoes'&&!athleticB)||(sportB&&seedRole==='shoes'&&!athleticA))return false;
 if(sportB&&!sportA&&!athleticA)return false;
 if(sportA&&['tops','bottoms','dresses_one_pieces','jackets_coats'].includes(role)&&!sportB&&!(role==='jackets_coats'&&techWeather.test(b)))return false;
 if((formalA&&(sportB||athleticB))||(formalB&&(sportA||athleticA)))return false;
 return true;
}
export function parseStyleManifest(x:unknown):StyleManifest|null{
 if(!record(x)||x.schemaVersion!==1||x.module!=='style-with'||x.ranker!=='v5'||x.provider!=='exact-profile-grouped'||x.limit!==2||x.publishable!==true||x.complete!==true||
 x.catalogArticles!==CATALOG_ARTICLES||x.shelfSize!==SHARD_SIZE||!sha(x.idOrderSHA256)||(x.idOrderCanonicalSHA256!==undefined&&!sha(x.idOrderCanonicalSHA256))||
 !Array.isArray(x.scopes)||x.scopes.length!==2||!x.scopes.includes('archive')||!x.scopes.includes('historical')||!Number.isSafeInteger(x.computedRows)||Number(x.computedRows)!==62_933||Number(x.computedRows)>CATALOG_ARTICLES*2||
 (!record(x.scopeRows)||x.scopeRows.archive!==47165||x.scopeRows.historical!==15768)||!Array.isArray(x.shards)||!x.shards.length||x.shards.length>Math.ceil(CATALOG_ARTICLES/SHARD_SIZE))return null;
 const seen=new Set<number>();for(const e of x.shards){
  if(!record(e)||!Number.isSafeInteger(e.shard)||Number(e.shard)<0||Number(e.shard)>=Math.ceil(CATALOG_ARTICLES/SHARD_SIZE)||seen.has(Number(e.shard))||
  e.name!=='style-'+e.shard+'.json.gz'||!Number.isSafeInteger(e.bytes)||Number(e.bytes)<=0||Number(e.bytes)>300_000||!sha(e.sha256)||!sha(e.keysSHA256)||(e.canonicalSHA256!==undefined&&!sha(e.canonicalSHA256)))return null;
  seen.add(Number(e.shard));
 }
 return x as unknown as StyleManifest;
}
export function styleOrdinals(shard:unknown,scope:StyleScope,seed:number,size:number):number[]{
 if(!record(shard)||!Number.isSafeInteger(seed)||seed<0||seed>=size)return [];
 const row=shard[scope+':'+seed];
 if(!Array.isArray(row)||row.length>2||row.some(x=>!Number.isSafeInteger(x)||x<0||x>=size||x===seed))return [];
 return [...new Set(row)] as number[];
}
export function validateStyleCandidates(seed:Product,scope:ShelfScope,ids:string[],ordinals:number[],loaded:(Product|null)[]){
 const root=productRole(seed);if(!root||!eligibleStyleSeed(seed,scope))return [];
 const seenFamilies=new Set([distinctFamily(seed)]),seenRoles=new Set<Role>(),out:Product[]=[];
 for(const [i,ordinal] of ordinals.entries()){
  const p=loaded[i],role=p?productRole(p):undefined;
  if(!p||!role||!compatibleRolePair(seed,p,root,role)||seenRoles.has(role)||!validArticle(p.id)||p.id!==ids[ordinal]||
   !inScope(p,scope)||p.department!==seed.department||!packedExactPhoto(p)||seenFamilies.has(distinctFamily(p)))continue;
  seenRoles.add(role);seenFamilies.add(distinctFamily(p));out.push(p);
 }
 return out;
}
