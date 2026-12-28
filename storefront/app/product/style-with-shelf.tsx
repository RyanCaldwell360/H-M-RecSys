"use client";
import {useEffect,useRef,useState} from 'react';
import type {Product} from '../shop/model';
import {productDisplay} from '../shop/title-labels';
import {productURL,type Scope} from './pdp-model';
import {eligibleStyleSeed} from './style-shelf-model';
import {loadStyleShelf} from './style-shelf-loader';

type Props={seed:Product;scope:Scope;origin:string|null;ready:boolean;saved:Set<string>;onSave:(id:string)=>void;readPreview:(ordinal:number,signal:AbortSignal)=>Promise<Product>};
const scopeText={active:'recent historical assortment',archive:'full historical catalog'};
function ShelfImage({product}:{product:Product}){
 const [broken,setBroken]=useState(false);
 const title=productDisplay(product).title;
 return product.image&&!broken?<img loading="lazy" decoding="async" src={product.image} alt={title+' · '+product.colour} onError={()=>setBroken(true)}/>:<span className="pdp-similar-placeholder">Photo unavailable</span>;
}
export function StyleWithShelf({seed,scope,origin,ready,saved,onSave,readPreview}:Props){
 const marker=useRef<HTMLDivElement>(null);
 const reader=useRef(readPreview);reader.current=readPreview;
 const [near,setNear]=useState(false),[resolved,setResolved]=useState<{key:string;products:Product[]}|null>(null);
 const key=seed.id+'|'+scope;
 const eligible=eligibleStyleSeed(seed,scope);
 useEffect(()=>{
  if(!eligible||!ready||near)return;
  if(typeof IntersectionObserver==='undefined'){setNear(true);return}
  if(!marker.current)return;
  const observer=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){setNear(true);observer.disconnect()}},{rootMargin:'500px 0px'});
  observer.observe(marker.current);return()=>observer.disconnect();
 },[eligible,ready,near]);
 useEffect(()=>{
  setResolved(null);
  if(!eligible||!ready||!near)return;
  const controller=new AbortController();
  loadStyleShelf(seed,scope,(ordinal,signal)=>reader.current(ordinal,signal),controller.signal).then(products=>{if(!controller.signal.aborted)setResolved({key,products})});
  return()=>controller.abort();
 },[key,near,ready,eligible]);
 if(!eligible||(scope!=='active'&&scope!=='archive'))return null;
 const products=resolved?.key===key?resolved.products:[];
 if(!products.length)return <div ref={marker} className="pdp-similar-marker" aria-hidden="true"/>;
 return <section className="pdp-similar pdp-style-with" aria-labelledby="pdp-style-with-heading">
  <header><h2 id="pdp-style-with-heading">Style with</h2><p>Editorial pairing ideas from the {scopeText[scope]}, based on catalog categories and descriptions.</p></header>
  <ul className="pdp-similar-grid">
   {products.map(p=>{const display=productDisplay(p),isSaved=saved.has(p.id),label=display.title+' · '+p.colour,href=productURL(p.id,scope,origin);
    return <li key={p.id} className="pdp-similar-card">
     <div className="pdp-similar-media"><a href={href} aria-label={'View '+label} className="pdp-similar-image"><ShelfImage product={p}/></a>
      <button type="button" aria-pressed={isSaved} aria-label={(isSaved?'Remove saved ':'Save ')+label} className="pdp-similar-save" onClick={()=>onSave(p.id)}><svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill={isSaved?'currentColor':'none'} stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78L12 21.23l8.84-8.84a5.5 5.5 0 0 0 0-7.78Z"/></svg></button></div>
     <h3><a href={href}>{display.title}</a></h3>{display.style?<p className="pdp-similar-style">Style: {display.style}</p>:null}{display.sleeveDetail?<p className="pdp-similar-style">{display.sleeveDetail}</p>:null}
     <p className="pdp-similar-colour">{p.colour}{p.appearance&&p.appearance!=='Solid'&&p.appearance!=='Unknown'?' · '+p.appearance:''}</p>
    </li>
   })}
  </ul>
 </section>;
}
