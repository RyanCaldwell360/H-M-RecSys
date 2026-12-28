"use client";

import {useEffect,useRef,useState,type MouseEvent} from "react";
import {familyKey,type CardSwatch,type Product} from "./model";
import {colourPaint,patternSymbol,swatchLabel} from "./card-visuals";

import {productDisplay} from "./title-labels";

type Props={
 representative:Product;
 swatches:CardSwatch[];
 optionCount:number;
 saved:Set<string>;
 onSave:(id:string)=>void;
 onOpen:(p:Product)=>void;
 productHref:(p:Product)=>string;
 readPreview:(ordinal:number,signal:AbortSignal)=>Promise<Product>;
};
export function ProductCard({representative,swatches,optionCount,saved,onSave,onOpen,productHref,readPreview}:Props){
 // The component is scoped by search + representative at the page level. Only
 // options returned by that search's complete article mask can be previewed.
 const initial=swatches[0]?.ordinal??-1;
 const [pinned,setPinned]=useState(initial),[hovered,setHovered]=useState<number|null>(null),[focused,setFocused]=useState<number|null>(null);
 const [shown,setShown]=useState({ordinal:initial,product:representative}),[previewError,setPreviewError]=useState(false);
 const cache=useRef(new Map<number,Product>([[initial,representative]]));
 const desired=hovered??focused??pinned;
 const reader=useRef(readPreview);reader.current=readPreview;
 useEffect(()=>{
  if(desired<0||shown.ordinal===desired)return;
  // Avoid a stale request replacing a newly hovered or pinned option.
  const controller=new AbortController();
  const cached=cache.current.get(desired);
  if(cached){setShown({ordinal:desired,product:cached});setPreviewError(false);return()=>controller.abort();}
  if(!swatches.some(s=>s.ordinal===desired))return;
  reader.current(desired,controller.signal).then(product=>{
   if(controller.signal.aborted)return;
   if(familyKey(product)!==familyKey(representative))throw Error('This option does not match the product family');
   cache.current.set(desired,product);setShown({ordinal:desired,product});setPreviewError(false);
  }).catch(()=>{if(!controller.signal.aborted){setPreviewError(true);setHovered(null);setFocused(null);setPinned(initial);setShown({ordinal:initial,product:representative})}});
  return()=>controller.abort();
 },[desired]);
 const product=shown.product,busy=shown.ordinal!==desired,isSaved=saved.has(product.id);
 const display=productDisplay(product),label=display.title,remaining=Math.max(0,optionCount-Math.max(1,swatches.length));
 const open=(e:MouseEvent<HTMLAnchorElement>)=>{if(busy){e.preventDefault();return}if(!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey&&e.button===0)onOpen(product)};
 const href=busy?undefined:productHref(product);
 return <article data-product-family={representative.productCode??representative.id} className="shop-card photo-first-card" aria-busy={busy||undefined}>
  <div className="shop-card-media">
   <a href={href} className="shop-card-main" aria-label={'View '+label+' · '+product.colour} onClick={open} aria-disabled={busy||undefined}>
    <div className="shop-card-visual">{product.image?<img key={product.image} src={product.image} alt={label+' · '+product.colour} loading="lazy" decoding="async"/>:<div className="shop-card-no-photo"><svg aria-hidden="true" viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" strokeWidth="1.2"><rect x="3" y="4" width="18" height="16" rx="1"/><path d="m3 17 5-5 3 3 3-4 7 6"/><circle cx="8" cy="9" r="1.5"/></svg><span>Photo unavailable</span></div>}</div>
   </a>
   <button type="button" className="shop-heart" aria-pressed={isSaved} aria-label={(isSaved?'Remove from saved ':'Save ')+label+' · '+product.colour} onClick={()=>{if(!busy)onSave(product.id)}} disabled={busy}><svg aria-hidden="true" viewBox="0 0 24 24" width="22" height="22" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" fill={isSaved?'currentColor':'none'}><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78Z"/></svg></button>
   {busy?<span className="shop-card-preview-status" role="status">Loading option…</span>:null}
  </div>
  <div className="shop-card-copy">
   <h3><a href={href} className="shop-card-title" onClick={open} aria-disabled={busy||undefined}>{label}</a></h3>
   {display.style?<p className="shop-card-style">Style: {display.style}</p>:null}
   {display.sleeveDetail?<p className="shop-card-style">{display.sleeveDetail}</p>:null}
   {swatches.length===1&&remaining===0?<div className="shop-card-swatches" aria-hidden="true"><span className="shop-card-swatch shop-single-swatch"><span className={'shop-card-paint paint-'+patternSymbol(swatches[0])} style={{backgroundColor:colourPaint(swatches[0].colour,swatches[0].colourFamily)}}/></span></div>:swatches.length>1||remaining>0?<div className="shop-card-swatches" role="group" aria-label={'Colour and style options for '+productDisplay(representative).title}>
    {swatches.map(s=>{const same=swatches.filter(v=>v.colour===s.colour&&v.appearance===s.appearance),optionLabel=swatchLabel(s,same.length>1?same.findIndex(v=>v.ordinal===s.ordinal):undefined);return <button type="button" key={s.ordinal} className="shop-card-swatch" aria-label={'Preview '+optionLabel} title={optionLabel}
     aria-pressed={pinned===s.ordinal} data-previewing={desired===s.ordinal||undefined}
     onPointerEnter={e=>{if(e.pointerType==='mouse'||e.pointerType==='pen')setHovered(s.ordinal)}} onPointerLeave={()=>setHovered(null)}
     onFocus={()=>setFocused(s.ordinal)} onBlur={()=>setFocused(null)}
     onClick={()=>{setPinned(s.ordinal);setPreviewError(false)}}><span aria-hidden="true" className={'shop-card-paint paint-'+patternSymbol(s)} style={{backgroundColor:colourPaint(s.colour,s.colourFamily)}}/></button>})}
    {remaining>0?<a href={href} className="shop-more-options" title="View all family options, including other variants in this assortment" aria-label={'View '+remaining+' more options in this product family'} onClick={open} aria-disabled={busy||undefined}>+{remaining}</a>:null}
   </div>:null}
   <p className="shop-card-colour-name">{product.colour}{product.appearance&&product.appearance!=='Solid'&&product.appearance!=='Unknown'?' · '+product.appearance:''}</p>
   {previewError?<p role="status" className="shop-card-preview-error">Option could not load. Try again.</p>:null}
  </div>
 </article>;
}
