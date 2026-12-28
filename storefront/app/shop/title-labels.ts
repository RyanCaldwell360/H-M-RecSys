import type {Product} from './model.ts';
import {productTitle} from './card-visuals.ts';
import {TITLE_AUDIT,TITLE_CANDIDATE,TITLE_SNAPSHOT} from './title-overlay-data.ts';
export type ReviewedTitle={descriptor?:string;sleeve?:'long'|'short';readableStyle?:string};
type Entry=ReviewedTitle&{productCode:string;sourceStyle:string;sourceType:string};
const plain=(x:unknown,max:number):x is string=>typeof x==='string'&&x.trim()===x&&x.length>0&&x.length<=max&&!/[<>\u0000-\u001f\u007f]/u.test(x);
const object=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==='object'&&!Array.isArray(x);
const keys=new Set(['productCode','sourceStyle','sourceType','descriptor','sleeve','readableStyle']);
/** Reject incompatible snapshot as a whole, bad records individually. No identity or source data mutation. */
export function parseReviewedTitles(payload:unknown):Map<string,Entry>{
 const out=new Map<string,Entry>();
 if(!object(payload)||payload.schemaVersion!==1||payload.sourceSnapshotSha256!==TITLE_SNAPSHOT||payload.candidateVersion!==TITLE_CANDIDATE||payload.auditSha256!==TITLE_AUDIT||!object(payload.entries))return out;
 for(const [id,v] of Object.entries(payload.entries)){
  if(!/^\d{10}$/.test(id)||!object(v)||Object.keys(v).some(k=>!keys.has(k))||typeof v.productCode!=='string'||v.productCode!==id.slice(0,7)||!plain(v.sourceStyle,200)||!plain(v.sourceType,100))continue;
  const descriptor=v.descriptor,sleeve=v.sleeve,readableStyle=v.readableStyle;
  // Independent approvals are mutually exclusive: either descriptor OR explicit sleeve expansion.
  if(descriptor!==undefined){
   if(!plain(descriptor,100)||sleeve!==undefined||readableStyle!==undefined)continue;
   out.set(id,{productCode:v.productCode,sourceStyle:v.sourceStyle,sourceType:v.sourceType,descriptor});
  }else{
   if((sleeve!=='long'&&sleeve!=='short')||!plain(readableStyle,200)||readableStyle===v.sourceStyle)continue;
   out.set(id,{productCode:v.productCode,sourceStyle:v.sourceStyle,sourceType:v.sourceType,sleeve,readableStyle});
  }
 }
 return out;
}
export function withReviewedTitle(product:Product,titles:ReadonlyMap<string,Entry>):Product{
 const e=titles.get(product.id);
 if(!e||product.productCode!==e.productCode||(product.sourceName??product.name)!==e.sourceStyle||product.type!==e.sourceType)return product;
 const displayLabel:ReviewedTitle=e.descriptor?{descriptor:e.descriptor}:{sleeve:e.sleeve,readableStyle:e.readableStyle};
 return {...product,displayLabel};
}
/** Sleeve-only approval appears as a concise evidence-backed detail, not an awkward rewritten style. */
export function productDisplay(product:Product){
 const sourceStyle=product.sourceName??product.name;
 const name=productTitle(product.name);
 const descriptor=product.displayLabel?.descriptor;
 const hasDescriptor=!!descriptor&&descriptor.toLocaleLowerCase()!==name.toLocaleLowerCase();
 const title=hasDescriptor?descriptor:name;
 const style=hasDescriptor?product.name:undefined; // retain cleaned display when source punctuation was corrected
 const sleeve=product.displayLabel?.sleeve;
 const sleeveDetail=sleeve==='long'?'Long sleeves':sleeve==='short'?'Short sleeves':undefined;
 return {title,style,sleeveDetail,sourceStyle,showExactSource:!!product.displayLabel&&sourceStyle!==title&&sourceStyle!==style};
}
