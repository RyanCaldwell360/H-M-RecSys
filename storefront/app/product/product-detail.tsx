"use client";
import {useEffect,useMemo,useRef,useState} from 'react';
import {StoreHeader,StoreFooter} from '../components/store-header';
import {blankFilters,ancestors,createIndex,type Catalog,type Filters,type Product} from '../shop/model';
import {openSearchWorker} from '../shop/worker-client';
import {colourPaint} from '../shop/card-visuals';
import {productDisplay} from '../shop/title-labels';
import {validArticle,resolveScope,parseProductLocation,productURL,inScope,optionLabel,familyOptions,productDetails,decodeSaved,SAVED_KEY,type Scope} from './pdp-model';
import './product.css';
import {SimilarShelf} from './similar-shelf';
import {StyleWithShelf} from './style-with-shelf';

type Meta=Omit<Catalog,'products'>;
type Location=ReturnType<typeof parseProductLocation>;
function readLocation():Location{return parseProductLocation(window.location.pathname,window.location.search)}
const labelScope:Record<Scope,string>={active:'recent historical assortment',archive:'full historical catalog',pictured:'photo collection',observed:'observed historical sample'};
function Picture({product,thumbnail=false}:{product:Product;thumbnail?:boolean}){
 const [broken,setBroken]=useState(false);
 useEffect(()=>setBroken(false),[product.id,product.image]);
 return product.image&&!broken?<img key={product.image} src={product.image} alt={thumbnail?'':productDisplay(product).title+' · '+product.colour} loading={thumbnail?'lazy':'eager'} decoding="async" onError={()=>setBroken(true)}/>:<span className="pdp-photo-missing" style={thumbnail?{backgroundColor:colourPaint(product.colour,product.colourFamily)}:undefined}>{thumbnail?'': 'Photo unavailable'}</span>;
}
export default function ProductDetail(){
 const [location,setLocation]=useState<Location|null>(null),[meta,setMeta]=useState<Meta|null>(null),[selected,setSelected]=useState<Product|null>(null),[options,setOptions]=useState<Product[]>([]);
 const [error,setError]=useState(''),[notFound,setNotFound]=useState(false),[retry,setRetry]=useState(0),[optionRetry,setOptionRetry]=useState(0),[optionError,setOptionError]=useState(false),[optionsLoading,setOptionsLoading]=useState(true);
 const [saved,setSaved]=useState(new Set<string>()),[saveError,setSaveError]=useState(false);
 const worker=useRef<ReturnType<typeof openSearchWorker>|null>(null);
 const [ready,setReady]=useState(false);
 const selectedRef=useRef<Product|null>(null);selectedRef.current=selected;
 useEffect(()=>{
  const sync=()=>setLocation(readLocation());sync();window.addEventListener('popstate',sync);
  const syncSaved=()=>{try{setSaved(decodeSaved(localStorage.getItem(SAVED_KEY)))}catch{setSaveError(true)}};syncSaved();window.addEventListener('storage',syncSaved);window.addEventListener('focus',syncSaved);
  return()=>{window.removeEventListener('popstate',sync);window.removeEventListener('storage',syncSaved);window.removeEventListener('focus',syncSaved)}
 },[]);
 useEffect(()=>{
  let client:ReturnType<typeof openSearchWorker>;try{client=openSearchWorker();worker.current=client;setReady(true)}catch{setError('Catalog service could not start.');return}
  return()=>{client.close();if(worker.current===client)worker.current=null;setReady(false)}
 },[retry]);
 useEffect(()=>{
  if(!location||!ready)return;
  const c=new AbortController();
  setError('');setNotFound(false);
  if(!validArticle(location.id)){setSelected(null);setNotFound(true);return}
  const client=worker.current;
  if(!client)return;
  if(selectedRef.current?.id===location.id&&meta)return;
  setSelected(null);
  Promise.all([client.call<Meta>('meta',{},c.signal),client.call<Product|null>('item',{article:location.id},c.signal)]).then(([m,p])=>{
   if(c.signal.aborted)return;
   setMeta(m);if(!p||p.id!==location.id){setNotFound(true);return}setSelected(p);
  }).catch(()=>{if(!c.signal.aborted)setError('Could not load this article.')});
  return()=>c.abort();
 },[location?.id,ready,retry]);
 const scope=resolveScope(location?.scope??null,meta?.assortment?.status==='complete');
 const family=selected?.productCode??selected?.id;
 useEffect(()=>{
  if(!selectedRef.current||!family||!meta||!worker.current)return;
  const c=new AbortController(),article=selectedRef.current.id;
  setOptions([]);setOptionsLoading(true);setOptionError(false);
  worker.current.call<Product[]>('variants',{article,query:'assortment='+scope},c.signal).then(v=>{if(!c.signal.aborted){setOptions(v);setOptionsLoading(false)}}).catch(()=>{if(!c.signal.aborted){setOptionError(true);setOptionsLoading(false)}});
  return()=>c.abort()
 },[family,scope,meta,optionRetry]);
 useEffect(()=>{if(selected)document.title=productDisplay(selected).title+' · '+selected.colour+' | H&M For You'},[selected]);
 const filters:Filters=useMemo<Filters>(()=>({...blankFilters(),assortment:scope,values:selected?{department:[selected.department]}:{} as Record<string,string[]>}),[scope,selected?.department]);
 const trail=selected&&meta?ancestors(createIndex({...meta,products:[]}),selected.path.at(-1)??''):[];
 const opts=selected?familyOptions(selected,options).filter(p=>p.id===selected.id||inScope(p,scope)):[];
 const scopedOptions=opts.filter(p=>inScope(p,scope)),outside=selected&&!inScope(selected,scope);
 const choose=(p:Product)=>{
  if(!selected||!location||p.id===selected.id)return;
  const u=productURL(p.id,scope,location.from);
  window.history.replaceState(window.history.state,'',u);setSelected(p);setLocation(readLocation());
 };
 const seeArchive=()=>{if(!selected||!location)return;window.history.replaceState(window.history.state,'',productURL(selected.id,'archive',location.from));setLocation(readLocation())};
 const toggleSaved=(id=selected?.id)=>{if(!id||!validArticle(id))return;try{const next=decodeSaved(localStorage.getItem(SAVED_KEY));next.has(id)?next.delete(id):next.add(id);localStorage.setItem(SAVED_KEY,JSON.stringify([...next]));setSaved(next);setSaveError(false)}catch{setSaveError(true)}};
 const shopURL=(category?:string,department?:string,q?:string)=>{const p=new URLSearchParams({assortment:scope});if(category)p.set('category',category);if(department)p.set('department',department);if(q?.trim())p.set('q',q.trim());return '/shop?'+p};
 const back=location?.from??shopURL();
 const goBack=(e:React.MouseEvent<HTMLAnchorElement>)=>{
  if(!location?.from||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||e.button!==0)return;
  // Use history only when verified previous referrer matches our same-origin shop destination.
  // Otherwise anchor provides a safe direct return, including legacy deep links.
  if(document.referrer){const prev=new URL(document.referrer);if(prev.origin===window.location.origin&&prev.pathname+prev.search===location.from){e.preventDefault();window.history.back()}}
 };
 const details=selected&&meta?productDetails(selected,meta.dimensions):[];
 const display=selected?productDisplay(selected):null;
 return <main className="pdp">
  <StoreHeader current="shop" filters={filters} savedCount={saved.size} onSearch={q=>{window.location.assign(shopURL(undefined,selected?.department,q))}} onSaved={()=>window.location.assign('/shop?saved=1')}/>
  <div className="pdp-shell">
   <nav aria-label="Product navigation" className="pdp-navigation"><a className="pdp-back" href={back} onClick={goBack}>← {location?.from?'Back to results':'Back to shop'}</a>
    {selected?<ol aria-label="Category breadcrumb"><li><a href={shopURL(undefined,selected.department)}>{selected.department}</a></li>{trail.map(n=><li key={n.id}><a href={shopURL(n.id,selected.department)}>{n.label}</a></li>)}</ol>:null}</nav>
   {notFound?<section className="pdp-status"><h1>Article not found</h1><p>This article is not recorded in the historical catalog.</p><a href={back}>Browse the catalog</a></section>:error?<section className="pdp-status" role="alert"><h1>Could not open product</h1><p>{error}</p><button type="button" onClick={()=>{setError('');setRetry(n=>n+1)}}>Try again</button></section>:!selected?<section className="pdp-status" role="status">Loading product…</section>:<>
    <div className="pdp-main">
     <div className="pdp-title"><p className="pdp-type">{selected.department} · {selected.type}</p><h1>{display?.title}</h1>{display?.style?<p className="pdp-style">Style: {display.style}</p>:null}{display?.sleeveDetail?<p className="pdp-style">{display.sleeveDetail}</p>:null}{display?.showExactSource?<p className="pdp-style">Source style: {display.sourceStyle}</p>:null}<p className="pdp-colour" aria-live="polite">{optionLabel(selected,opts)}</p></div>
     <div className="pdp-feature"><Picture key={selected.id} product={selected}/></div>
     <div className="pdp-buy">
      <section aria-labelledby="pdp-options-title" className="pdp-options">
       <h2 id="pdp-options-title">Colour &amp; style</h2>
       <p className="pdp-muted">{optionsLoading?'Loading article options…':optionError?'Could not load all article options.':scopedOptions.length+' '+(scopedOptions.length===1?'option':'options')+' in this '+labelScope[scope]+'.'}</p>
       {optionError?<button className="pdp-textbutton" onClick={()=>setOptionRetry(x=>x+1)}>Try again</button>:null}
       {opts.length>1?<div className="pdp-thumbnails" role="group" aria-label="Article colour and style options">
        {opts.map(p=><button key={p.id} type="button" className="pdp-option" aria-pressed={p.id===selected.id} aria-label={optionLabel(p,opts)+(inScope(p,scope)?'':' · Outside selected assortment')} onClick={()=>choose(p)}>
          <span className="pdp-thumb"><Picture product={p} thumbnail/></span><span>{optionLabel(p,opts)}</span>{!inScope(p,scope)?<small>Outside assortment</small>:null}
        </button>)}
       </div>:null}
       {outside?<p className="pdp-note">This linked article is outside the selected historical assortment.</p>:null}
       {scope!=='archive'?<button className="pdp-textbutton" type="button" onClick={seeArchive}>See all historical options</button>:null}
      </section>
      <button type="button" className="pdp-save" aria-pressed={saved.has(selected.id)} onClick={()=>toggleSaved()}>{saved.has(selected.id)?'♥ Saved article':'♡ Save article'}</button>
      {saveError?<p role="alert">Could not save on this device.</p>:null}
      <section className="pdp-description"><h2>Description</h2><p>{selected.description||'Description not supplied.'}</p></section>
      <p className="pdp-muted">Article {selected.id} · Historical catalog</p>
     </div>
    </div>
    <section className="pdp-information" aria-labelledby="pdp-details"><h2 id="pdp-details">Product details</h2>
     {details.length?<div className="pdp-detail-grid">{details.map(group=><section key={group.label}><h3>{group.label}</h3><dl>{group.rows.map(row=><div key={row.label}><dt>{row.label}</dt><dd>{row.values.join(', ')}</dd></div>)}</dl></section>)}</div>:<p className="pdp-muted">Details not recorded.</p>}
     <details className="pdp-sources"><summary>Catalog sources</summary><p>Article {selected.id}{selected.productCode?' · Product family '+selected.productCode:''}. Historical catalog record; not current inventory.</p>{meta?.assortment?.status==='complete'?<p>Historical observed transaction window: {meta.assortment.start} – {meta.assortment.end}.</p>:null}</details>
    </section>
    <SimilarShelf key={selected.id+'|'+scope} seed={selected} scope={scope} origin={location?.from??null} ready={!optionsLoading} saved={saved} onSave={toggleSaved} readPreview={(ordinal,signal)=>worker.current?worker.current.call<Product>('preview',{ordinal},signal):Promise.reject(Error('Catalog unavailable'))}/>
    <StyleWithShelf key={'style|'+selected.id+'|'+scope} seed={selected} scope={scope} origin={location?.from??null} ready={!optionsLoading} saved={saved} onSave={toggleSaved} readPreview={(ordinal,signal)=>worker.current?worker.current.call<Product>('preview',{ordinal},signal):Promise.reject(Error('Catalog unavailable'))}/>
   </>}
  </div>
  <StoreFooter/>
 </main>
}
