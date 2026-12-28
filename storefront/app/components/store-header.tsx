"use client";
import {useEffect,useRef,useState,type MouseEvent,type PointerEvent as ReactPointerEvent} from "react";
import "./store-header.css";
import {blankFilters,serializeFilters,type Filters} from "../shop/model";
import {browseURL,departmentSearch,departments,singleDepartment,type Department,type DepartmentNavigation} from "../shop/navigation";
import {suggestionsVisible,nextSuggestion,optionScrollOffset,isImeKey,suggestionStatusText,suggestionContextLabel,type SuggestionStatus} from "./search-interaction";
import {createDepartmentMenuInteraction,fineDepartmentHover,loadDepartmentLatest,navigationWithFallback} from "./department-menu-interaction";
import {megaMenuResolvedScope} from "../shop/mega-menu";
import {loadStaticDepartmentNavigation} from "../shop/static-navigation";
import {DepartmentMegaMenu} from "./department-mega-menu";
import {openSearchWorker} from "../shop/worker-client";
type QuerySuggestion={query:string;count:number};
type HeaderProps={current?:"home"|"shop";savedCount?:number;onSaved?:()=>void;query?:string;onSearch?:(value:string)=>void;onClearSearch?:()=>void;filters?:Filters;onBrowse?:(department?:Department,category?:string)=>void;loadNavigation?:(department:Department,query:string,signal:AbortSignal)=>Promise<DepartmentNavigation>;onPhotoCollection?:()=>void;loadSuggestions?:(prefix:string,context:string,signal:AbortSignal)=>Promise<QuerySuggestion[]>};
export function StoreHeader({current="home",savedCount=0,onSaved,query,onSearch,onClearSearch,filters,onBrowse,loadNavigation,onPhotoCollection,loadSuggestions}:HeaderProps){
 const [draft,setDraft]=useState(query??""),input=useRef<HTMLInputElement>(null);
 const [suggestions,setSuggestions]=useState<QuerySuggestion[]>([]),[searchFocused,setSearchFocused]=useState(false),[dismissedDraft,setDismissedDraft]=useState<string|null>(null),[activeSuggestion,setActiveSuggestion]=useState(-1),[suggestionStatus,setSuggestionStatus]=useState<SuggestionStatus>('idle'),[composing,setComposing]=useState(false);
 const composingRef=useRef(false),keyboardActive=useRef(false),suggestionPanel=useRef<HTMLDivElement>(null);
 const imeSubmit=useRef(false);
 const suggestionSequence=useRef(0),suggestLoader=useRef(loadSuggestions);suggestLoader.current=loadSuggestions;
 const [menu,setMenu]=useState<Department|null>(null),[menuData,setMenuData]=useState<DepartmentNavigation|null>(null),[menuError,setMenuError]=useState(false),[retry,setRetry]=useState(0);
 const [mobile,setMobile]=useState(false),panel=useRef<HTMLElement>(null),firstLink=useRef<HTMLAnchorElement>(null),triggers=useRef(new Map<Department,HTMLElement>());
 const fineHover=useRef(false),activationTarget=useRef<{department:Department;element:HTMLElement}|null>(null);
 const interactionRef=useRef<ReturnType<typeof createDepartmentMenuInteraction<Department>>|null>(null);
 const interaction=interactionRef.current??=createDepartmentMenuInteraction<Department>({
  show:(d,mode)=>{if(mode==='hover')activationTarget.current=null;suggestionSequence.current++;setSearchFocused(false);setSuggestionStatus('idle');setSuggestions([]);setActiveSuggestion(-1);setMenuData(null);setMenu(d)},
  hide:(d,restore)=>{setMenu(null);if(restore)requestAnimationFrame(()=>{if(interactionRef.current?.current===null){const prior=activationTarget.current;const target=prior?.department===d&&prior.element.isConnected?prior.element:triggers.current.get(d);target?.focus()}})},
  focus:d=>requestAnimationFrame(()=>{if(interactionRef.current?.current===d)firstLink.current?.focus()})
 });
 const pointerAllowed=(e:ReactPointerEvent,leaving=false)=>fineDepartmentHover(e.pointerType,leaving?0:e.buttons,!mobile,fineHover.current);
 const activateDepartment=(d:Department,element:HTMLElement,forceOpen=false)=>{activationTarget.current={department:d,element};if(forceOpen)interaction.openExplicit(d);else interaction.toggle(d)};
 const navWorker=useRef<ReturnType<typeof openSearchWorker>|null>(null),loader=useRef(loadNavigation);loader.current=loadNavigation;
 const context=filters??blankFilters(),department=singleDepartment(context),assortment=context.assortment??'active';
 const hasSearchContext=!!context.category||Object.keys(context.values).some(k=>k!=='department');
 const queryScope='assortment='+encodeURIComponent(assortment);
 const queryScopeRef=useRef(queryScope);queryScopeRef.current=queryScope;
 const suggestionContext=serializeFilters(departmentSearch(context,''));
 const suggestionsOpen=suggestionsVisible({focused:searchFocused,dismissed:dismissedDraft,draft,menuOpen:!!menu,composing,status:suggestionStatus});
 const suggestionContextNote=suggestionContextLabel(context.values.department??[],assortment);
 useEffect(()=>{setDraft(query??'');setSuggestions([]);setActiveSuggestion(-1)},[query]);
 useEffect(()=>{const media=window.matchMedia('(max-width:680px)'),hover=window.matchMedia('(any-hover:hover) and (any-pointer:fine)');const change=()=>{const next=media.matches;setMobile(next);fineHover.current=hover.matches;if(next||!hover.matches)interaction.close(false)};change();media.addEventListener('change',change);hover.addEventListener('change',change);return()=>{media.removeEventListener('change',change);hover.removeEventListener('change',change);interaction.dispose()}},[interaction]);
 useEffect(()=>()=>navWorker.current?.close(),[]);
 useEffect(()=>{
  const sequence=++suggestionSequence.current;
  setActiveSuggestion(-1);setSuggestions([]);
  if(!searchFocused||menu||composing||dismissedDraft===draft||draft.trim().length<2){setSuggestionStatus('idle');return}
  const controller=new AbortController();setSuggestionStatus('loading');
  const timer=setTimeout(()=>{
   const call=suggestLoader.current?suggestLoader.current(draft,suggestionContext,controller.signal):(navWorker.current??=openSearchWorker()).call<QuerySuggestion[]>('suggest',{prefix:draft,context:suggestionContext},controller.signal);
   call.then(items=>{if(!controller.signal.aborted&&sequence===suggestionSequence.current){setSuggestions(items.slice(0,6));setSuggestionStatus(items.length?'ready':'empty')}}).catch(()=>{if(!controller.signal.aborted&&sequence===suggestionSequence.current){setSuggestions([]);setSuggestionStatus('error')}});
  },240);
  return()=>{clearTimeout(timer);controller.abort()}
 },[draft,searchFocused,dismissedDraft,suggestionContext,menu,composing]);
 useEffect(()=>{if(suggestionsOpen&&keyboardActive.current&&activeSuggestion>=0){const box=suggestionPanel.current,option=box?.querySelector<HTMLElement>('#retail-suggestion-'+activeSuggestion);if(box&&option)box.scrollTop+=optionScrollOffset(box.getBoundingClientRect(),option.getBoundingClientRect());keyboardActive.current=false}},[activeSuggestion,suggestionsOpen]);
 const chooseQuery=(value:string)=>{
  interaction.close(false);suggestionSequence.current++;setSuggestionStatus('idle');setDismissedDraft(value);setSearchFocused(false);setSuggestions([]);setActiveSuggestion(-1);setDraft(value);
  if(onSearch){onSearch(value);input.current?.blur()}
  else window.location.assign('/shop?'+serializeFilters(departmentSearch(context,value)));
 };
 const closeMenu=(restore=true)=>interaction.close(restore);
 useEffect(()=>{
  if(!menu)return;
  setMenuData(null);setMenuError(false);
  const valid=(d:DepartmentNavigation)=>d.department===menu&&!!megaMenuResolvedScope(context,d);
  return loadDepartmentLatest(signal=>navigationWithFallback(signal,
   s=>loadStaticDepartmentNavigation(menu,queryScope,s),
   s=>loader.current?loader.current(menu,queryScope,s):(navWorker.current??=openSearchWorker()).call<DepartmentNavigation>('navigation',{department:menu,query:queryScope},s),
   valid),
   ()=>interaction.current===menu&&queryScopeRef.current===queryScope,
   setMenuData,()=>setMenuError(true));
 },[menu,queryScope,retry,interaction]);

 useEffect(()=>{
  if(!menu)return;
  const key=(e:KeyboardEvent)=>{
   if(e.key==='Escape'&&!e.defaultPrevented&&!isImeKey(composingRef.current,e)){e.preventDefault();closeMenu(interaction.mode==='explicit'||!!panel.current?.contains(document.activeElement));return}
   if(e.key==='Tab'&&mobile){const targets=Array.from(panel.current?.querySelectorAll<HTMLElement>('button:not([disabled]),a[href],summary')??[]).filter(el=>el.getClientRects().length);if(!targets.length)return;const first=targets[0],last=targets.at(-1)!;if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}}
  };
  const outside=(e:PointerEvent)=>{const target=e.target as Element;if(!panel.current?.contains(target)&&!target.closest?.('.retail-department'))closeMenu(mobile)};
  const focusOutside=(e:FocusEvent)=>{if(!mobile&&panel.current&&!panel.current.contains(e.target as Node)&&!(e.target as HTMLElement).closest?.('.retail-department'))closeMenu(false)};
  document.addEventListener('keydown',key);document.addEventListener('pointerdown',outside);document.addEventListener('focusin',focusOutside);
  const old=document.body.style.overflow;if(mobile)document.body.style.overflow='hidden';
  return()=>{document.removeEventListener('keydown',key);document.removeEventListener('pointerdown',outside);document.removeEventListener('focusin',focusOutside);if(mobile)document.body.style.overflow=old}
 },[menu,mobile,interaction]);
 const follow=(e:MouseEvent<HTMLAnchorElement>,d?:Department,cat?:string)=>{if(onBrowse&&!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey&&e.button===0){e.preventDefault();closeMenu(false);onBrowse(d,cat)}};
 const heart=<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78L12 21.23l8.84-8.84a5.5 5.5 0 0 0 0-7.78Z"/></svg>;
 return <>
 <div className="retail-disclaimer">Historical fashion catalog <span>Research demonstration · No live inventory or checkout</span></div>
 <header className="retail-header">
 <div className="retail-top"><a href="/" aria-label="H&M For You home" className="retail-logo">H<span>&amp;</span>M<span className="retail-logo-sub"> / FOR YOU</span></a>
 <form action="/shop" className="retail-search" role="search" onSubmit={e=>{if(composingRef.current||imeSubmit.current){e.preventDefault();return}if(activeSuggestion>=0&&suggestionsOpen&&suggestions[activeSuggestion]){e.preventDefault();chooseQuery(suggestions[activeSuggestion].query);return}if(onSearch){e.preventDefault();closeMenu(false);chooseQuery(draft)}}}>
 <input ref={input} aria-label={current==='shop'?'Search products':'Search the store'} role="combobox" aria-autocomplete="list" aria-expanded={suggestionsOpen} aria-controls="retail-search-suggestions" aria-activedescendant={suggestionsOpen&&activeSuggestion>=0?'retail-suggestion-'+activeSuggestion:undefined} aria-describedby={hasSearchContext?'retail-search-scope':undefined} name="q" placeholder={department?'Search '+department:'Search styles, fabrics, colours'} value={draft}
 onFocus={()=>{closeMenu(false);setSearchFocused(true);setDismissedDraft(null)}} onBlur={()=>setSearchFocused(false)}
 onCompositionStart={()=>{interaction.close(false);composingRef.current=true;setComposing(true);suggestionSequence.current++;setSuggestions([]);setSuggestionStatus('idle')}} onCompositionEnd={e=>{composingRef.current=false;setComposing(false);setDraft(e.currentTarget.value);setDismissedDraft(null)}}
 onChange={e=>{interaction.close(false);suggestionSequence.current++;setDraft(e.target.value);setDismissedDraft(null);setSearchFocused(true);setSuggestions([]);setActiveSuggestion(-1);setSuggestionStatus(composingRef.current?'idle':'loading')}} onKeyDown={e=>{
  if(isImeKey(composingRef.current,e.nativeEvent)){if(e.key==='Enter'){imeSubmit.current=true;setTimeout(()=>{imeSubmit.current=false},0)}return;}
  if(e.key==='Escape'&&suggestionsOpen){e.preventDefault();e.stopPropagation();suggestionSequence.current++;setDismissedDraft(draft);setActiveSuggestion(-1);setSuggestionStatus('idle')}
  if((e.key==='ArrowDown'||e.key==='ArrowUp')&&suggestionsOpen&&suggestions.length){e.preventDefault();keyboardActive.current=true;const direction=e.key as 'ArrowDown'|'ArrowUp';setActiveSuggestion(old=>nextSuggestion(old,suggestions.length,direction))}
 }}/>
 {hasSearchContext?<span className="retail-visually-hidden" id="retail-search-scope">A new search keeps the department and assortment, but clears current category and detail filters.</span>:null}
 {draft&&onSearch?<button type="button" className="retail-clear-search" aria-label="Clear search" onClick={()=>{suggestionSequence.current++;setDraft('');setSuggestions([]);setSuggestionStatus('idle');setActiveSuggestion(-1);if(query)onClearSearch?.();input.current?.focus()}}>×</button>:null}
 <button type="submit" className="retail-submit-search" aria-label="Search"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></svg></button>
 <div className="retail-search-suggestions" ref={suggestionPanel} hidden={!suggestionsOpen}>
 {suggestionStatus!=='ready'?<p className="retail-suggestion-status">{suggestionStatusText(suggestionStatus,suggestions.length)}</p>:null}
 <div id="retail-search-suggestions" role="listbox" aria-label="Search suggestions with matching product counts">
 {suggestions.map((suggestion,i)=><div key={suggestion.query} id={'retail-suggestion-'+i} role="option" aria-selected={i===activeSuggestion} className="retail-suggestion" onPointerDown={e=>e.preventDefault()} onMouseEnter={()=>{keyboardActive.current=false;setActiveSuggestion(i)}} onClick={()=>chooseQuery(suggestion.query)}><span>{suggestion.query}</span><small>{suggestion.count.toLocaleString('en-US')} {suggestion.count===1?'product':'products'}</small></div>)}
 </div><p className="retail-suggestion-note">{suggestionContextNote}{hasSearchContext?' A new search clears current category and detail filters.':''}</p>
 </div><span className="retail-visually-hidden" role="status" aria-live="polite">{suggestionsOpen?suggestionStatusText(suggestionStatus,suggestions.length):''}</span></form>
 <div className="retail-actions">{onSaved?<button type="button" onClick={()=>{closeMenu(false);onSaved()}} aria-label={'Saved articles'+(savedCount?', '+savedCount:'')}>{heart}<span>Saved</span> {savedCount?<b>{savedCount}</b>:null}</button>:<a href="/shop?saved=1" aria-label={'Saved articles'+(savedCount?', '+savedCount:'')}>{heart}<span>Saved</span> {savedCount?<b>{savedCount}</b>:null}</a>}</div></div>
 {hasSearchContext&&searchFocused&&!menu&&!suggestionsOpen?<p className="retail-search-context-note">A new search keeps the department and assortment, but clears category and detail filters.</p>:null}
 <div className="retail-nav-frame"><nav className="retail-nav" aria-label="Main navigation">
  <a href="/" aria-current={current==='home'?'page':undefined}>Home</a>
  <a href={browseURL(context)} aria-current={current==='shop'&&!(context.values.department?.length)?'page':undefined} onClick={e=>follow(e)}>Shop all</a>
  {departments.map(d=><div className={'retail-department'+(department===d?' retail-department-active':'')} key={d} onPointerEnter={e=>interaction.enterTrigger(d,pointerAllowed(e))} onPointerLeave={e=>interaction.leaveTrigger(pointerAllowed(e,true))}>
   {mobile?<button ref={el=>{if(el)triggers.current.set(d,el);else triggers.current.delete(d)}} type="button" className="retail-department-mobile-trigger" aria-current={current==='shop'&&department===d?'page':undefined} aria-expanded={menu===d} aria-controls={menu===d?'retail-dept-menu':undefined} onClick={e=>activateDepartment(d,e.currentTarget)} onKeyDown={e=>{if(e.key==='ArrowDown'&&!isImeKey(false,e.nativeEvent)){e.preventDefault();activateDepartment(d,e.currentTarget,true)}}}>{d}<svg aria-hidden="true" width="15" height="15" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4"><path d="m4 6 4 4 4-4"/></svg></button>:<><a href={browseURL(context,d)} aria-current={current==='shop'&&department===d?'page':undefined} title="Start a new department browse" onClick={e=>follow(e,d)} onKeyDown={e=>{if(e.key==='ArrowDown'&&!isImeKey(false,e.nativeEvent)){e.preventDefault();activateDepartment(d,e.currentTarget,true)}}}>{d}</a><button ref={el=>{if(el)triggers.current.set(d,el);else triggers.current.delete(d)}} type="button" aria-label={'Show '+d+' categories'} className="retail-menu-trigger" aria-expanded={menu===d} aria-controls={menu===d?'retail-dept-menu':undefined} onClick={e=>activateDepartment(d,e.currentTarget)} onKeyDown={e=>{if(e.key==='ArrowDown'&&!isImeKey(false,e.nativeEvent)){e.preventDefault();activateDepartment(d,e.currentTarget,true)}}}><svg aria-hidden="true" width="15" height="15" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4"><path d="m4 6 4 4 4-4"/></svg></button></>}
  </div>)}
  <a href="/shop?assortment=pictured" onClick={onPhotoCollection?e=>{if(!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey&&e.button===0){e.preventDefault();closeMenu(false);onPhotoCollection()}}:undefined}>Photo collection</a>
 </nav></div>
 {menu?<>{mobile?<div className="retail-menu-backdrop" onClick={()=>closeMenu()}/>:null}<section ref={panel} id="retail-dept-menu" className="retail-dept-menu" onPointerEnter={e=>interaction.enterPanel(pointerAllowed(e))} onPointerLeave={e=>interaction.leavePanel(pointerAllowed(e,true))} onFocusCapture={()=>interaction.focusPanel()} {...(mobile?{role:'dialog','aria-modal':true}:{role:'region'})} aria-labelledby="retail-dept-title">
  <div className="retail-dept-heading"><h2 id="retail-dept-title">{menu}</h2><button type="button" className="retail-dept-close" aria-label="Close department categories" onClick={()=>closeMenu()}>×</button></div>
  <a ref={firstLink} href={browseURL(context,menu)} className="retail-view-dept" onClick={e=>follow(e,menu)}>View all {menu}</a>
  <p className="retail-dept-note">Explore categories in your selected assortment. A new browse clears search and detail filters.</p>
  {menuError?<p role="alert" className="retail-dept-note">Could not load categories. <button type="button" onClick={()=>setRetry(x=>x+1)}>Try again</button></p>:!menuData||menuData.department!==menu||!megaMenuResolvedScope(context,menuData)?<p role="status" className="retail-dept-note">Loading categories…</p>:<DepartmentMegaMenu department={menu} data={menuData} context={context}/>}
 </section></>:null}
 </header></>
}
export function StoreFooter(){return <footer className="retail-footer"><div><strong>H&amp;M / FOR YOU</strong><p>A private research prototype built with historical H&amp;M fashion competition data. Not affiliated with the retailer; no current inventory or prices.</p></div><div><strong>Explore</strong><a href="/">Home</a><a href="/shop">Shop catalog</a><a href="/shop?assortment=pictured">Photo collection</a><a href="/shop?saved=1">Saved articles</a></div><div><strong>Research</strong><a href="/tag-lab/compare">Taxonomy study</a><a href="/tag-lab/5000">5,000 article benchmark</a><a href="/tag-lab">Original tagging pilot</a></div></footer>}
