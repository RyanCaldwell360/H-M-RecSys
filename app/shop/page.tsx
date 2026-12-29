"use client";

import {useEffect,useMemo,useRef,useState} from "react";
import {ancestors,blankFilters,createIndex,evaluate,parseFilters,serializeFilters,toggleValue,type Catalog,type Filters,type Product,type CardSwatch,type Index} from "./model";
import "./shop.css";
import {openSearchWorker} from "./worker-client";
import {StoreHeader,StoreFooter} from "../components/store-header";
import {ProductCard} from "./product-card";
import {colourPaint as dot} from "./card-visuals";
import type {QueryIntent} from "./query-intent";
import {browseDepartment,browseURL,contextualFacetOrder,departmentSearch,isDepartmentLanding,prioritizeFacets,quickDepartmentNodes,singleDepartment,type Department,type DepartmentNavigation} from "./navigation";

import {productURL,legacyProductURL,originURL,saveBrowseSnapshot,readBrowseSnapshot,decodeSaved,SAVED_KEY,type BrowseSnapshot} from '../product/pdp-model';

const number=(n:number)=>n.toLocaleString("en-US");
const initialFields=['department','colour','material','fit','fabric','neckline','sleeve_length'];

export default function Shop(){
 type Meta=Omit<Catalog,'products'>&{fields:Index['fields']};
 type SearchResult={semanticExpanded?:boolean;interpretation?:QueryIntent;results:Product[];variantCounts:Record<string,number>;cardOptions:Record<string,CardSwatch[]>;total:number;categoryCounts:Record<string,number>;categoryTotal:number;facetCounts:Record<string,Record<string,number>>;facetKnown:Record<string,number>;reviewed:number};
 const [data,setData]=useState<Meta|null>(null),[error,setError]=useState(false),[retry,setRetry]=useState(0);
 const [filters,setFilters]=useState<Filters>(blankFilters),[limit,setLimit]=useState(36),[drawer,setDrawer]=useState(false),[expanded,setExpanded]=useState<Set<string>>(new Set(initialFields)),[more,setMore]=useState<Set<string>>(new Set()),[saved,setSaved]=useState<Set<string>>(new Set());
 const [showSaved,setShowSaved]=useState(false),[showMoreFacets,setShowMoreFacets]=useState(false),[departmentSummary,setDepartmentSummary]=useState<DepartmentNavigation|null>(null);
 const initializedFacetContext=useRef('');
 const rememberedBrowse=useRef<{filters:Filters;limit:number;scroll:number}|null>(null),restoreScroll=useRef<number|null>(null);
 const [restoration,setRestoration]=useState<BrowseSnapshot|null>(null);
 const categorySidebar=useRef<HTMLElement>(null),filterButton=useRef<HTMLButtonElement>(null),closeRef=useRef<HTMLButtonElement>(null);
 const [evaluation,setEvaluation]=useState<SearchResult|null>(null),[resolvedKey,setResolvedKey]=useState(''),[searchPending,setSearchPending]=useState(false),[searchError,setSearchError]=useState('');
 const workerRef=useRef<ReturnType<typeof openSearchWorker>|null>(null);
 const pageCache=useRef(new Map<string,SearchResult>());
 const makeIndex=(d:Meta)=>({...createIndex({...d,products:[]}),fields:d.fields});
 useEffect(()=>{let done=false;setError(false);let client:ReturnType<typeof openSearchWorker>;try{client=openSearchWorker();workerRef.current=client}catch{setError(true);return}
  client.call<Meta>('meta').then(d=>{if(d.schemaVersion!==1||!Array.isArray(d.fields))throw Error('catalog');if(!done){const params=new URLSearchParams(window.location.search),legacy=legacyProductURL(window.location.search,d.assortment?.status==='complete');if(legacy){window.location.replace(legacy);return}setFilters(parseFilters(params,makeIndex(d)));setShowSaved(params.get('saved')==='1');const remembered=window.history.state?.hmBrowseContext;if(params.get('saved')==='1'&&remembered?.filters?.values)try{rememberedBrowse.current={filters:parseFilters(new URLSearchParams(serializeFilters(remembered.filters)),makeIndex(d)),limit:Math.max(36,Math.min(50000,Number(remembered.limit)||36)),scroll:Math.max(0,Number(remembered.scroll)||0)}}catch{}const snapshot=readBrowseSnapshot(window.location.pathname+window.location.search,sessionStorage,window.history.state?.hmPdpBrowse);setLimit(snapshot?.limit??Math.max(36,Math.min(50000,Number(window.history.state?.hmLimit)||36)));if(snapshot)setRestoration(snapshot);setData(d);}}).catch(()=>{if(!done)setError(true)});return()=>{done=true;client.close();if(workerRef.current===client)workerRef.current=null}},[retry]);
 useEffect(()=>{const sync=()=>{try{setSaved(decodeSaved(localStorage.getItem(SAVED_KEY)))}catch{}};const restore=(e:PageTransitionEvent)=>{sync();if(!e.persisted)return;const snapshot=readBrowseSnapshot(window.location.pathname+window.location.search,sessionStorage,window.history.state?.hmPdpBrowse);if(snapshot){setLimit(snapshot.limit);setRestoration(snapshot)}};sync();window.addEventListener('storage',sync);window.addEventListener('focus',sync);window.addEventListener('pageshow',restore);return()=>{window.removeEventListener('storage',sync);window.removeEventListener('focus',sync);window.removeEventListener('pageshow',restore)}},[]);
 const index=useMemo(()=>data?makeIndex(data):null,[data]);
 const query=serializeFilters(filters),savedQuery=showSaved?JSON.stringify([...saved].sort()):'';
 useEffect(()=>{
  if(!index)return;
  const controller=new AbortController(),key=query+'|'+savedQuery;
  const previous=pageCache.current.get(key);
  if(previous&&previous.results.length>=Math.min(limit,previous.total)){pageCache.current.delete(key);pageCache.current.set(key,previous);setEvaluation(previous);setResolvedKey(key);setSearchPending(false);setSearchError('');return}
  setSearchPending(true);setSearchError('');
  const load=async()=>{
   let next=previous;
   const worker=workerRef.current;if(!worker)throw Error('Catalog unavailable');
   do{
    const offset=next?.results.length??0,x=await worker.call<SearchResult>('search',{query,offset,...(savedQuery?{saved:JSON.parse(savedQuery)}:{})},controller.signal);
    if(controller.signal.aborted)return;
    next={...x,results:[...(next?.results??[]),...x.results],variantCounts:{...(next?.variantCounts??{}),...x.variantCounts},cardOptions:{...(next?.cardOptions??{}),...x.cardOptions}};
    if(!x.results.length)break;
   }while(next.results.length<Math.min(limit,next.total));
   if(controller.signal.aborted||!next)return;
   pageCache.current.delete(key);pageCache.current.set(key,next);while(pageCache.current.size>8)pageCache.current.delete(pageCache.current.keys().next().value!);
   setEvaluation(next);setResolvedKey(key);setSearchPending(false)
  };
  const timer=setTimeout(()=>load().catch(e=>{if(!controller.signal.aborted){setSearchError(e.message);setSearchPending(false)}}),previous?0:160);
  return()=>{clearTimeout(timer);controller.abort()};
 },[index,query,savedQuery,limit,retry]);
 const path=useMemo(()=>index?ancestors(index,filters.category):[],[index,filters.category]);
 const department=singleDepartment(filters),departmentLanding=isDepartmentLanding(filters,showSaved);
 const facetOrder=contextualFacetOrder(path,department);
 const contextKey=(department??'')+'|'+filters.category;
 const activeFieldKey=Object.keys(filters.values).filter(k=>filters.values[k]?.length).sort().join('|');
 useEffect(()=>{setExpanded(new Set(['department','colour',...facetOrder.slice(0,5),...activeFieldKey.split('|').filter(Boolean)]));setShowMoreFacets(false);setMore(new Set())},[contextKey]);
 useEffect(()=>{setExpanded(old=>new Set([...old,...activeFieldKey.split('|').filter(Boolean)]))},[activeFieldKey]);
 const evaluationCurrent=resolvedKey===query+'|'+savedQuery;
 const result=evaluationCurrent?evaluation?.results.slice(0,limit)??[]:[],total=evaluationCurrent?evaluation?.total??0:0;
 useEffect(()=>{if(!evaluationCurrent||restoreScroll.current===null||result.length<Math.min(limit,total))return;const y=restoreScroll.current;restoreScroll.current=null;requestAnimationFrame(()=>window.scrollTo({top:y,behavior:'instant'}))},[resolvedKey,evaluationCurrent,result.length,limit,total]);
 useEffect(()=>{const old=window.history.scrollRestoration;window.history.scrollRestoration='manual';return()=>{window.history.scrollRestoration=old}},[]);
 useEffect(()=>{if(!index)return;const pop=()=>{const p=new URLSearchParams(window.location.search);const legacy=legacyProductURL(window.location.search,data?.assortment?.status==='complete');if(legacy){window.location.replace(legacy);return}setFilters(parseFilters(p,index));setShowSaved(p.get('saved')==='1');const remembered=window.history.state?.hmBrowseContext;if(p.get('saved')==='1'&&remembered?.filters?.values)try{rememberedBrowse.current={filters:parseFilters(new URLSearchParams(serializeFilters(remembered.filters)),index),limit:Math.max(36,Math.min(50000,Number(remembered.limit)||36)),scroll:Math.max(0,Number(remembered.scroll)||0)}}catch{}const snapshot=readBrowseSnapshot(window.location.pathname+window.location.search,sessionStorage,window.history.state?.hmPdpBrowse);setLimit(snapshot?.limit??Math.max(36,Math.min(50000,Number(window.history.state?.hmLimit)||36)));if(snapshot)setRestoration(snapshot);else restoreScroll.current=Math.max(0,Number(window.history.state?.hmScrollY)||0);setDrawer(false)};window.addEventListener('popstate',pop);return()=>window.removeEventListener('popstate',pop)},[index]);
 useEffect(()=>{if(!drawer)return;const media=window.matchMedia('(max-width: 680px)');const change=()=>{if(!media.matches)setDrawer(false)};media.addEventListener('change',change);return()=>media.removeEventListener('change',change)},[drawer]);
 const rememberScroll=()=>window.history.replaceState({...window.history.state,hmScrollY:window.scrollY,hmLimit:limit},'',window.location.pathname+window.location.search);
 const commit=(next:Filters,history:'push'|'replace'='push',nextShowSaved=showSaved,options:{top?:boolean;limit?:number;scroll?:number}={})=>{
  const nextLimit=options.limit??36;setFilters(next);setShowSaved(nextShowSaved);setLimit(nextLimit);
  const params=new URLSearchParams(serializeFilters(next));if(nextShowSaved)params.set('saved','1');const qs=params.toString(),url='/shop'+(qs?'?'+qs:'');
  const target=options.scroll??(options.top?0:window.scrollY);
  if(window.location.pathname+window.location.search!==url){if(history==='push'){rememberScroll();window.history.pushState({hmScrollY:target,hmLimit:nextLimit,...(nextShowSaved&&rememberedBrowse.current?{hmBrowseContext:rememberedBrowse.current}:{})},'',url)}else window.history.replaceState({...window.history.state,hmPdpBrowse:undefined,hmScrollY:target,hmLimit:nextLimit,...(nextShowSaved&&rememberedBrowse.current?{hmBrowseContext:rememberedBrowse.current}:{})},'',url)}
  if(options.top||options.scroll!==undefined){restoreScroll.current=target;if(options.top)window.scrollTo({top:0,behavior:'instant'})}
 };
 const clear=()=>{commit({...blankFilters(),assortment:filters.assortment},'push',false,{top:true})};
 const clearDetails=()=>commit({...filters,q:'',values:filters.values.department?.length?{department:[...filters.values.department]}:{},sort:'relevance'});
 const clearPinned=()=>commit({...filters,values:Object.fromEntries(Object.entries(filters.values).filter(([key])=>key==='department'||key==='colour'))});
 const pickCategory=(id:string)=>{commit({...filters,category:id},'push',showSaved,{top:!drawer})};
 const browse=(d?:Department,category='')=>{setDrawer(false);commit(browseDepartment(filters,d,category),'push',false,{top:true})};
 const toggleSavedView=()=>{
  if(!showSaved){rememberedBrowse.current={filters,limit,scroll:window.scrollY};commit({...blankFilters(),assortment:'archive'},'push',true,{top:true})}
  else{const previous=rememberedBrowse.current;if(previous)commit(previous.filters,'push',false,{limit:previous.limit,scroll:previous.scroll});else commit({...blankFilters(),assortment:data?.assortment?.status==='complete'?'active':'archive'},'push',false,{top:true})}
 };
 const seeAllCategories=()=>{setMore(old=>new Set([...old,'__categories']));if(window.matchMedia('(max-width:680px)').matches)setDrawer(true);else{categorySidebar.current?.scrollIntoView({block:'nearest'});categorySidebar.current?.querySelector('button')?.focus()}};
 const toggleSaved=(id:string)=>{setSaved(old=>{const next=new Set(old);next.has(id)?next.delete(id):next.add(id);try{localStorage.setItem('hm-shop-saved-v1',JSON.stringify([...next]))}catch{}return next})};
 const openProduct=(p:Product)=>{rememberScroll();const url=originURL(window.location.pathname+window.location.search);if(url){const snapshot={url,limit,scrollY:window.scrollY,family:p.productCode??p.id,article:p.id,expanded:[...expanded],more:[...more],showMoreFacets,timestamp:Date.now()};saveBrowseSnapshot(snapshot);window.history.replaceState({...window.history.state,hmPdpBrowse:snapshot},'',window.location.href)}};
 const closeDrawer=()=>{setDrawer(false);requestAnimationFrame(()=>filterButton.current?.focus())};
 useEffect(()=>{if(!drawer)return;closeRef.current?.focus();const old=document.body.style.overflow;document.body.style.overflow='hidden';const key=(e:KeyboardEvent)=>{if(e.key==='Escape')closeDrawer();if(e.key==='Tab'){const dialog=document.querySelector('.shop-sidebar.is-drawer');const tabbables=Array.from(dialog?.querySelectorAll<HTMLElement>('button:not([disabled]),a[href],input:not([disabled]),select:not([disabled])')??[]).filter(el=>el.getClientRects().length);if(tabbables.length){const first=tabbables[0],last=tabbables.at(-1)!;if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}}}};window.addEventListener('keydown',key);return()=>{document.body.style.overflow=old;window.removeEventListener('keydown',key)}},[drawer]);
 const activeValues=Object.entries(filters.values).flatMap(([field,ids])=>ids.map(id=>({field,id,label:index?.fields.find(f=>f.id===field)?.values.find(v=>v.id===id)?.label??id})));
 const chipCount=activeValues.length+Number(!!filters.category);
 const interpretation=evaluationCurrent?evaluation?.interpretation:undefined;
 const conflicts=interpretation?.constraints.filter(c=>c.kind!=='type'&&(filters.values[c.kind]?.length??0)>0&&!filters.values[c.kind].includes(c.value))??[];
 const rootOptions=data?.nodes.filter(n=>!n.parent)??[];
 const children=data?.nodes.filter(n=>n.parent===filters.category&&filters.category)??[];
 const categoryLabel=path.at(-1)?.label??(filters.category==='__uncategorized'?'Uncategorized':filters.assortment==='pictured'?'Photo collection':filters.assortment==='observed'?'Observed purchase sample':filters.assortment==='active'?'Historical recent assortment':'Shop all');
 const currentScope=filters.assortment??(data?.assortment?.status==='complete'?'active':'archive');
 const articleScopeCount=data?(currentScope==='pictured'?data.scope.photos:(currentScope==='active'||currentScope==='observed')&&data.assortment?data.assortment.observedArticleCount:data.scope.products):0;
 const scopeCount=data?.productScope?.[currentScope]??articleScopeCount;
 useEffect(()=>{if(!department||!data||!workerRef.current)return;const controller=new AbortController();workerRef.current.call<DepartmentNavigation>('navigation',{department,query:'assortment='+currentScope},controller.signal).then(d=>{if(!controller.signal.aborted)setDepartmentSummary(d)}).catch(()=>{});return()=>controller.abort()},[department,currentScope,data]);
 const departmentTotal=departmentSummary&&departmentSummary.department===department&&departmentSummary.assortment===currentScope?departmentSummary.total:departmentLanding&&evaluationCurrent?total:null;
 const scopeLabel=currentScope==='active'?'Recent 30 days (2020)':currentScope==='pictured'?'Photo collection':currentScope==='observed'?'Observed purchase sample':'Historical archive';
 const scopeDescription=currentScope==='pictured'?'with authentic photographs':currentScope==='active'?'purchased in historical window':currentScope==='observed'?'observed in purchase sample':'historical article records';
 const showCategoryCount=(id:string)=>evaluationCurrent?evaluation?.categoryCounts[id]??0:0;
 const categoryChoices=(nodes:typeof rootOptions)=>nodes.filter(n=>showCategoryCount(n.id)>0||path.some(p=>p.id===n.id)).sort((a,b)=>showCategoryCount(b.id)-showCategoryCount(a.id)||a.label.localeCompare(b.label));
 const sideFields=index?.fields??[];
 const visibleRoots=categoryChoices(rootOptions);
 const contextual=prioritizeFacets(sideFields,facetOrder,evaluationCurrent?evaluation?.facetCounts??{}:{},evaluationCurrent?evaluation?.facetKnown??{}:{},filters.values);
 const facetContext=contextKey+'|'+currentScope;
 useEffect(()=>{if(!evaluationCurrent||initializedFacetContext.current===facetContext)return;initializedFacetContext.current=facetContext;setExpanded(new Set(['department','colour',...contextual.preferred.map(f=>f.id),...contextual.pinned.map(f=>f.id)]))},[evaluationCurrent,facetContext]);
 useEffect(()=>{if(!restoration||!evaluationCurrent||result.length<Math.min(limit,total))return;const snapshot=restoration;setRestoration(null);if(snapshot.expanded)setExpanded(new Set(snapshot.expanded));if(snapshot.more)setMore(new Set(snapshot.more));if(snapshot.showMoreFacets!==undefined)setShowMoreFacets(snapshot.showMoreFacets);try{sessionStorage.removeItem('hm-pdp-browse-v1')}catch{}requestAnimationFrame(()=>requestAnimationFrame(()=>{window.scrollTo({top:snapshot.scrollY,behavior:'instant'});const card=Array.from(document.querySelectorAll<HTMLElement>('[data-product-family]')).find(el=>el.dataset.productFamily===snapshot.family);const target=card?.querySelector<HTMLElement>('a.shop-card-main[href]')??document.querySelector<HTMLElement>('.shop-result-heading h2');if(target){if(!card)target.tabIndex=-1;target.focus({preventScroll:true})}}))},[restoration,evaluationCurrent,result.length,limit,total]);
 const quickNodes=departmentLanding&&department&&data?quickDepartmentNodes(department,data.nodes,evaluationCurrent?evaluation?.categoryCounts??{}:{}):categoryChoices(filters.category?children:rootOptions).slice(0,8);
 const renderField=(f:typeof sideFields[number])=>{
  const counts=evaluationCurrent?evaluation?.facetCounts[f.id]??{}:{};const options=f.values.filter(v=>counts[v.id]||(filters.values[f.id]??[]).includes(v.id)).sort((a,b)=>Number((filters.values[f.id]??[]).includes(b.id))-Number((filters.values[f.id]??[]).includes(a.id))||(counts[b.id]??0)-(counts[a.id]??0)||a.label.localeCompare(b.label));
  if(!options.length)return null;
  const open=expanded.has(f.id),visibleCount=Math.max(7,(filters.values[f.id]??[]).length);
  return <section className="shop-filter-group" key={f.id}><button className="shop-filter-title" type="button" aria-expanded={open} onClick={()=>setExpanded(old=>{const n=new Set(old);n.has(f.id)?n.delete(f.id):n.add(f.id);return n})}><span>{f.label}{(filters.values[f.id]??[]).length?<span className="shop-selected-num"> {(filters.values[f.id]??[]).length}</span>:null}</span><span aria-hidden="true">{open?'−':'+'}</span></button>{open?<div className="shop-check-list">{(more.has(f.id)?options:options.slice(0,visibleCount)).map(v=><label key={v.id}><input type="checkbox" checked={(filters.values[f.id]??[]).includes(v.id)} onChange={()=>commit(toggleValue(filters,f.id,v.id))}/>{f.id==='colour'?<span className="shop-swatch" style={{background:dot(v.label)}}/>:null}<span>{v.label}</span><span className="shop-option-count">{evaluationCurrent?number(counts[v.id]??0):'…'}</span></label>)}{options.length>visibleCount?<button className="shop-more" type="button" onClick={()=>setMore(old=>{const n=new Set(old);n.has(f.id)?n.delete(f.id):n.add(f.id);return n})}>{more.has(f.id)?'Show fewer':`Show all ${options.length}`}</button>:null}{index?.dims.has(f.id)?<p className="shop-known">{evaluationCurrent?number(evaluation?.facetKnown[f.id]??0):'…'} matching products have a known value</p>:null}</div>:null}</section>
 };
 return <main className="shop-page">
 <StoreHeader current="shop" query={filters.q} onSearch={q=>commit(departmentSearch(filters,q),'push',false,{top:true})} onClearSearch={()=>commit({...filters,q:''})} filters={filters} savedCount={saved.size} onSaved={toggleSavedView} onBrowse={browse} onPhotoCollection={()=>commit({...blankFilters(),assortment:'pictured'},'push',false,{top:true})} loadNavigation={(department,query,signal)=>workerRef.current?workerRef.current.call<DepartmentNavigation>('navigation',{department,query},signal):Promise.reject(Error('Catalog unavailable'))} loadSuggestions={(prefix,context,signal)=>workerRef.current?workerRef.current.call<{query:string;count:number}[]>('suggest',{prefix,context},signal):Promise.reject(Error('Catalog unavailable'))}/>
 <section className="shop-shell">
 <div className="shop-heading"><div><p className="shop-eyebrow">THE COLLECTION</p><h1>{department??'Find your style.'}</h1><p>{department?'Explore styles in '+department:'Explore styles, colours and fabrics.'}</p></div><div className="shop-scope">{data?<>{department?<><strong>{departmentTotal===null?'Department assortment':number(departmentTotal)+' products'}</strong><span>{department} · {scopeLabel}</span></>:<><strong>{number(scopeCount)} products in this assortment</strong><span>{number(articleScopeCount)} article variants {scopeDescription}</span></>}</>:<span>Loading catalog…</span>}</div></div>
 {data?.assortment?<div className="shop-assortment"><div><p>{data.assortment.status==='complete'?`Historical assortment: ${data.assortment.start}–${data.assortment.end}. Not current stock.`:`Recent-month view awaiting complete transaction history. Observed sample: ${data.assortment.start} to ${data.assortment.end}.`}</p></div><div role="group" aria-label="Choose assortment scope">{(data.assortment.status==='complete'?[['active','Recent 30 days (2020)'],['archive','Full historical catalog'],['pictured','Photo collection']]:[['archive','Historical archive'],['pictured','Photo collection'],['observed','Observed purchase sample']]).map(([id,label])=><button key={id} type="button" aria-pressed={(filters.assortment??(data.assortment?.status==='complete'?'active':'archive'))===id} onClick={()=>commit({...filters,assortment:id as Filters['assortment']},'push',showSaved,{top:true})}>{label}</button>)}</div></div>:null}
 <div className="shop-examples" aria-label="Suggested searches"><span>Try:</span>{['black jeans','cotton shirts','linen trousers','puff sleeve dress'].map(q=><button type="button" key={q} onClick={()=>commit(departmentSearch(filters,q),'push',false,{top:true})}>{q}</button>)}</div>
 {error?<div className="shop-empty"><h2>We couldn't load the catalog.</h2><button onClick={()=>setRetry(x=>x+1)}>Try again</button></div>:!data||!index||!evaluation?<div className="shop-loading" role="status">{searchError||"Loading the learned categories and products…"}{searchError?<button onClick={()=>setRetry(x=>x+1)}>Try again</button>:null}</div>:<>
 <nav aria-label="Category breadcrumb" className="shop-breadcrumb"><a href={browseURL(filters)} onClick={e=>{if(!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey){e.preventDefault();browse()}}}>Shop all</a>{department?<span><span aria-hidden="true">/</span><button type="button" onClick={()=>pickCategory('')} aria-current={!filters.category?'page':undefined}>{department}</button></span>:null}{path.map(n=><span key={n.id}><span aria-hidden="true">/</span><button type="button" onClick={()=>pickCategory(n.id)} aria-current={n.id===filters.category?'page':undefined}>{n.label}</button></span>)}{filters.category==='__uncategorized'?<span> / Uncategorized</span>:null}</nav>
 <div className="shop-layout">
 {drawer?<div className="shop-filter-overlay" onClick={closeDrawer}/>:null}
 <aside className={'shop-sidebar'+(drawer?' is-drawer':'')} aria-label="Product filters" {...(drawer?{role:'dialog','aria-modal':true}: {})}>
 <div className="shop-sidebar-top"><h2>Filters</h2><button className="shop-reset" type="button" onClick={clear}>Clear all</button><button ref={closeRef} className="shop-drawer-close" type="button" onClick={closeDrawer} aria-label="Close filters">×</button></div>
 <section className="shop-filter-group shop-category-group" ref={categorySidebar}><h3>Category</h3><button type="button" className={!filters.category?'shop-category active':'shop-category'} onClick={()=>pickCategory('')}><span>All categories</span><small>{evaluationCurrent?number(evaluation.categoryTotal):'…'}</small></button>
 {path.length?<div className="shop-path-choices">{path.map((n,i)=><button key={n.id} type="button" className={'shop-category'+(n.id===filters.category?' active':'')} style={{paddingInlineStart:12+i*10}} onClick={()=>pickCategory(n.id)}><span>{n.label}</span><small>{evaluationCurrent?number(showCategoryCount(n.id)):'…'}</small></button>)}{categoryChoices(children).map(n=><button key={n.id} type="button" className="shop-category child" onClick={()=>pickCategory(n.id)}><span>{n.label}</span><small>{evaluationCurrent?number(showCategoryCount(n.id)):'…'}</small></button>)}{!children.length?<p className="shop-known">You've reached the most specific category.</p>:null}</div>:(more.has('__categories')?visibleRoots:visibleRoots.slice(0,8)).map(n=><button key={n.id} type="button" className="shop-category" onClick={()=>pickCategory(n.id)}><span>{n.label}</span><small>{evaluationCurrent?number(showCategoryCount(n.id)):'…'}</small></button>)}
 {!path.length&&visibleRoots.length>8?<button className="shop-more" type="button" onClick={()=>setMore(old=>{const n=new Set(old);n.has('__categories')?n.delete('__categories'):n.add('__categories');return n})}>{more.has('__categories')?'Show fewer categories':`Show all ${visibleRoots.length} categories`}</button>:null}
 {(!path.length&&(showCategoryCount('__uncategorized')>0||filters.category==='__uncategorized'))?<button type="button" className={'shop-category'+(filters.category==='__uncategorized'?' active':'')} onClick={()=>pickCategory('__uncategorized')}><span>Uncategorized</span><small>{number(showCategoryCount('__uncategorized'))}</small></button>:null}
 </section>
 {contextual.primary.map(renderField)}
 <div className="shop-facet-caption"><h3>{filters.category?categoryLabel+' details':'Product details'}</h3></div>
 {contextual.pinned.length?<div className="shop-pinned-heading">Selected detail filters <button type="button" onClick={clearPinned}>Remove</button></div>:null}
 {contextual.pinned.map(renderField)}
 {contextual.preferred.map(renderField)}
 {contextual.more.length?<><button type="button" className="shop-more-facets" aria-expanded={showMoreFacets} aria-controls="shop-more-detail-filters" onClick={()=>setShowMoreFacets(v=>!v)}>{showMoreFacets?'Fewer detail filters':'More filters ('+contextual.more.length+')'} <span aria-hidden="true">{showMoreFacets?'−':'+'}</span></button>{showMoreFacets?<div id="shop-more-detail-filters">{contextual.more.map(renderField)}</div>:null}</>:null}
 <p className="shop-known">Product detail filters match known values only.</p>
 <div className="shop-drawer-footer"><button type="button" onClick={closeDrawer}>{evaluationCurrent?'Show '+number(total)+' products':'View products'}</button></div>
 </aside>
 <section className="shop-results" aria-label="Search results">
 <div className="shop-result-heading"><div><h2>{showSaved?'Saved products':filters.q?`Results for “${filters.q}”`:filters.category?categoryLabel:department?department+' products':categoryLabel}</h2><p aria-live="polite">{evaluationCurrent?number(total)+' '+(total===1?'product':'products'):'Updating results…'}{filters.category&&filters.q?` in ${categoryLabel}`:''}</p></div><div className="shop-result-controls"><button type="button" ref={filterButton} className="shop-mobile-filter" onClick={()=>setDrawer(true)}>Filters {chipCount?`(${chipCount})`:''}</button><label className="shop-sort"><span>Sort</span><select aria-label="Sort results" value={filters.sort} onChange={e=>commit({...filters,sort:e.target.value==='name'?'name':'relevance'})}><option value="relevance">Best match</option><option value="name">Name A–Z</option></select></label></div></div>
 {chipCount||filters.q?<div className="shop-chips" aria-label="Applied filters">{filters.q?<button type="button" onClick={()=>commit({...filters,q:''})}>“{filters.q}” <span>×</span></button>:null}{filters.category?<button type="button" onClick={()=>pickCategory('')}>{categoryLabel} <span>×</span></button>:null}{activeValues.map(v=><button type="button" key={v.field+v.id} onClick={()=>commit(toggleValue(filters,v.field,v.id))}>{v.label} <span>×</span></button>)}<button type="button" className="shop-clear-all" onClick={clear}>Clear all</button></div>:null}
 {filters.q&&evaluationCurrent&&(interpretation||filters.searchMode==='text')?<section className="shop-query-interpretation" aria-label="Search interpretation">
 {filters.searchMode==='text'?<><span>Searching the original wording.</span><button type="button" onClick={()=>commit({...filters,searchMode:undefined})}>Use interpreted search</button></>:<><strong>Search matches</strong>{interpretation?.constraints.map(c=><span className="shop-query-chip" key={c.kind+':'+c.value}>{c.kind==='type'?'Source type':c.kind==='department'?'Department':'Colour'}: {c.value}</span>)}{interpretation?.normalized!==interpretation?.raw?<span>Interpreted wording: {interpretation?.normalized}</span>:null}{interpretation&&!interpretation.fullyTyped&&interpretation.residual.length?<span>Other words matched as search text.</span>:null}<button type="button" onClick={()=>commit({...filters,searchMode:'text'})}>Search original text</button></>}
 {conflicts.length?<p className="shop-query-conflict" role="status">The search requests {conflicts.map(c=>c.value).join(' and ')}, which conflicts with your selected {conflicts.map(c=>c.kind).join(' and ')} filter. Remove the conflicting filter to broaden results.</p>:null}</section>:null}
 {evaluationCurrent&&evaluation?.semanticExpanded?<p className="shop-attribute-note">Includes approximate matches from product descriptions. {!interpretation?<button type="button" onClick={()=>commit({...filters,searchMode:'text'})}>Search original wording</button>:null}</p>:null}
 {Object.keys(filters.values).some(k=>index.dims.has(k))?<p className="shop-attribute-note">Product detail filters match known values only. Unevaluated and unknown attributes are excluded.</p>:null}
 {quickNodes.length||departmentLanding?<div className="shop-quick-categories" aria-label={departmentLanding?'Explore '+department+' categories':'Explore categories'}>{quickNodes.map(n=><a key={n.id} href={'/shop?'+serializeFilters({...filters,category:n.id})+(showSaved?'&saved=1':'')} onClick={e=>{if(!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey){e.preventDefault();pickCategory(n.id)}}}><span>{n.label}</span><small>{evaluationCurrent?number(showCategoryCount(n.id)):'…'}</small></a>)}{!filters.category?<button type="button" className="shop-all-category-link" onClick={seeAllCategories}>All categories</button>:null}</div>:null}
  {searchError?<div className="shop-empty" role="alert"><p>{searchError}</p><button onClick={()=>setRetry(x=>x+1)}>Try again</button></div>:!evaluationCurrent?<div className="shop-grid shop-grid-skeleton" aria-busy="true" aria-label="Updating products">{Array.from({length:8},(_,i)=><div className="shop-skeleton-card" key={i}><div/><span/></div>)}</div>:result.length?<><div className="shop-grid" aria-busy={searchPending}>{result.map(p=><ProductCard
  key={query+'|'+savedQuery+'|'+(p.productCode??p.id)} representative={p}
  optionCount={evaluation?.variantCounts?.[p.id]??1} swatches={evaluation?.cardOptions?.[p.id]??[]}
  saved={saved} onSave={toggleSaved} onOpen={openProduct} productHref={article=>productURL(article.id,currentScope,typeof window!=='undefined'?window.location.pathname+window.location.search:null)}
  readPreview={(ordinal,signal)=>workerRef.current?workerRef.current.call<Product>('preview',{ordinal},signal):Promise.reject(Error('Catalog unavailable'))}
 />)}</div><div className="shop-pagination"><p>Showing {number(result.length)} of {number(total)}</p>{result.length<total?<button type="button" disabled={searchPending} onClick={()=>setLimit(n=>n+36)}>{searchPending?'Loading…':'Show more products'}</button>:null}</div></>:<div className="shop-empty"><span aria-hidden="true">⌕</span><h3>No matching products</h3><p>{Object.keys(filters.values).some(k=>index.dims.has(k))?'Try removing a product-detail filter. Not every article has learned attributes yet.':'Try a shorter search, a broader category, or fewer filters.'}</p><div><button type="button" onClick={clearDetails}>Clear search and detail filters</button><button type="button" onClick={()=>commit({...blankFilters(),assortment:'archive'},'push',false)}>Browse full catalog</button></div></div>}
 <p className="shop-sample-note">Assortment totals across all departments: {number(scopeCount)} products and {number(articleScopeCount)} article variants. {data.scope.products===data.scope.catalogSize?"Browse the full historical catalog of "+number(data.scope.catalogSize)+" articles.":"Browse "+number(data.scope.products)+" individually reviewed historical articles out of "+number(data.scope.catalogSize)+"."} All {data.scope.photos} available project photographs are included. Products are grouped by the source product code; filters match individual variants, not combined attributes. No current prices or stock are implied. Search uses source descriptions, learned paths, and explicit attributes. <a href="/tag-lab/compare">How the tags were learned</a>.</p>
 </section></div></>}
 </section>

 <StoreFooter/>
 </main>
}
