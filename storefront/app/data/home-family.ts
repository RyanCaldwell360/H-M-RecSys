import snapshot from "./home-family-cards.json" with {type:"json"};
import type {CardSwatch,Product} from '../shop/model.ts';
export type HomeFamilyCard={family:string;representativeOrdinal:number;optionCount:number;swatches:CardSwatch[]};
type HomeCatalog={schemaVersion:1;scope:'pictured';idsSha256:string;cards:Record<string,HomeFamilyCard>;articles:Record<string,Product>};
export const homeCatalog=snapshot as unknown as HomeCatalog;
const family=(p:Product)=>p.productCode?'product:'+p.productCode:'article:'+p.id;
export function homeCard(id:string):HomeFamilyCard|undefined{
 const c=homeCatalog.cards[id],p=c&&homeCatalog.articles[c.representativeOrdinal];
 return c&&p?.id===id&&p.image&&family(p)===c.family&&c.swatches[0]?.ordinal===c.representativeOrdinal?c:undefined;
}
export function homeRepresentative(card:HomeFamilyCard):Product{
 const p=homeCatalog.articles[card.representativeOrdinal];
 if(!p?.image||family(p)!==card.family)throw Error('Invalid pictured product');
 return p;
}
/** First input wins, preserving curated/ranked order. Dedupe BEFORE applying shelf limit. */
export function distinctHomeFamilies<T>(rows:readonly T[],id:(row:T)=>string,limit=Infinity):{row:T;card:HomeFamilyCard}[]{
 const seen=new Set<string>(),out:{row:T;card:HomeFamilyCard}[]=[];
 for(const row of rows){if(out.length>=limit)break;const card=homeCard(id(row));if(!card||seen.has(card.family))continue;seen.add(card.family);out.push({row,card})}
 return out;
}
/** Only an exact, already available pictured article belonging to this card may be previewed. */
export async function homePreview(card:HomeFamilyCard,ordinal:number,signal:AbortSignal):Promise<Product>{
 if(signal.aborted)throw Error('Preview cancelled');
 const swatch=card.swatches.find(x=>x.ordinal===ordinal),p=homeCatalog.articles[ordinal];
 if(!swatch||!p?.image||family(p)!==card.family||p.colour!==swatch.colour||p.colourFamily!==swatch.colourFamily||p.appearance!==swatch.appearance)throw Error('This option is not in the pictured family preview');
 return p;
}
export function homeProductHref(product:Product):string{return '/product/'+product.id+'?assortment=pictured';}
