"use client";
import {useEffect,useMemo,useRef,useState} from 'react';
import report from '../../../data/agentic-study-5000-summary.json';
import {catalogRoot,makeTree,layoutTree,revealPath,subtreeExpansion,nodeWidth,nodeHeight,columnStep,margin,type Descriptor} from './model';
const tree=makeTree(report.nodes,report.sampleSize);
const allNodes=report.nodes;
const num=(n:number)=>n.toLocaleString('en-US');
const levelNames=['Sample','Root descriptors','Child descriptors','Fine descriptors'];
const depthCounts=[report.sampleSize,report.summary.rootAssigned,report.summary.depth2Assigned,report.summary.depth3Assigned];
const rootExpansion=new Set([catalogRoot]);
export default function HierarchyTree(){
 const[expanded,setExpanded]=useState<Set<string>>(()=>new Set(rootExpansion));
 const[selected,setSelected]=useState(catalogRoot),[search,setSearch]=useState(''),[mode,setMode]=useState<'diagram'|'compact'>('diagram');
 const[zoom,setZoom]=useState(1);
 const viewport=useRef<HTMLDivElement>(null),focusRequest=useRef<string|null>(null);
 const layout=useMemo(()=>layoutTree(tree,expanded),[expanded]);
 const pos=new Map(layout.positions.map(p=>[p.node.id,p]));
 const active=tree.lookup.get(selected)??tree.root;
 const path=tree.ancestors(active.id),pathIds=new Set(path.map(n=>n.id));
 const matches=useMemo(()=>{const words=search.trim().toLowerCase().split(/\s+/).filter(Boolean);return words.length?allNodes.filter(n=>words.every(w=>`${n.label} ${n.id}`.toLowerCase().includes(w))).sort((a,b)=>b.count-a.count):[]},[search]);
 // Prefer the concise, vertically readable connected tree on handset-sized screens.
 useEffect(()=>{if(window.matchMedia('(max-width: 760px)').matches)setMode('compact')},[]);
 useEffect(()=>{const id=focusRequest.current;if(!id)return;focusRequest.current=null;const el=viewport.current?.querySelector<HTMLElement>(`[data-tree-node="${id}"]`);el?.scrollIntoView({block:'nearest',inline:'nearest',behavior:'auto'});el?.querySelector<HTMLElement>("button")?.focus({preventScroll:true})},[expanded,mode]);
 function choose(n:Descriptor){setSelected(n.id);}
 function toggle(n:Descriptor){setSelected(n.id);setExpanded(prev=>{const next=new Set(prev);if(n.id===catalogRoot)return next;if(next.has(n.id))next.delete(n.id);else next.add(n.id);return next})}
 function reveal(id:string){setSelected(id);focusRequest.current=id;setExpanded(prev=>revealPath(tree,prev,id));setSearch('')}
 function overview(){setSelected(catalogRoot);setExpanded(new Set(rootExpansion));setSearch('');viewport.current?.scrollTo({top:0,left:0});}
 function focusBranch(){setExpanded(subtreeExpansion(tree,active.id));focusRequest.current=active.id;}
 function nodeCard(n:Descriptor){const hasChildren=tree.child(n.id).length>0,isOpen=expanded.has(n.id),isSelected=selected===n.id;
  return <div className={`ht-node depth-${n.depth}${pathIds.has(n.id)?' ht-path':''}${isSelected?' ht-selected':''}`} data-tree-node={n.id}>
    <button className="ht-node-select" title={n.label} type="button" aria-pressed={isSelected} onClick={()=>choose(n)} aria-label={`${n.label}, ${num(n.count)} ${n.depth?'assigned articles':'sample articles'}`}><span>{n.label}</span><small>{num(n.count)} {n.depth?'articles':'in sample'}</small></button>
    {hasChildren&&n.id!==catalogRoot&&<button type="button" className="ht-node-expand" onClick={()=>toggle(n)} aria-expanded={isOpen} aria-label={`${isOpen?'Collapse':'Expand'} ${n.label}`}>{isOpen?'−':'+'}</button>}
  </div>
 }
 function compactNode(n:Descriptor){return <li key={n.id}>{nodeCard(n)}{expanded.has(n.id)&&tree.child(n.id).length>0&&<ul>{tree.child(n.id).map(compactNode)}</ul>}</li>}
 const remaining=active.depth===0?report.sampleSize-report.summary.rootAssigned:active.count-tree.child(active.id).reduce((sum,c)=>sum+c.count,0);
 const hasChildren=tree.child(active.id).length>0;
 return <main className="pilot-shell study5000 ht-page">
  <header className="pilot-header"><a className="wordmark" href="/">H<span>&</span>M</a><span>RECSYS LAB · HIERARCHY</span><div className="s5-links"><a href="/tag-lab/5000">Study results</a><a href="/">Storefront</a></div></header>
  <section className="ht-intro"><p className="eyebrow">AgenticTagger · 5,000-product experiment</p><h1>Learned hierarchy.</h1><p>Trace every branch of the vocabulary learned from scratch. Click a descriptor to see its definition and assignments; expand its branches with +.</p>
    <div className="ht-legend">{levelNames.map((name,d)=><div className={`ht-legend-item depth-${d}`} key={name}><strong>{d===0?'5,000':allNodes.filter(n=>n.depth===d).length}</strong><span>{name}</span><small>{d===0?`${num(report.sampleSize-report.summary.rootAssigned)} without root tag`:`${num(depthCounts[d])} assigned articles`}</small></div>)}</div>
  </section>
  <div className="ht-workspace">
   <div className="ht-controls"><div className="ht-search"><label htmlFor="ht-search">Find a descriptor</label><input id="ht-search" type="search" value={search} placeholder="Try ‘denim’ or ‘hooded’" onChange={e=>setSearch(e.target.value)} />{search.trim()&&<div className="ht-search-results" role="region" aria-label="Matching descriptors"><div className="ht-search-count">{matches.length} matches</div>{matches.length?matches.slice(0,40).map(n=><button key={n.id} type="button" onClick={()=>reveal(n.id)}><span>{n.label}<small>{tree.ancestors(n.id).slice(1,-1).map(a=>a.label).join(' / ')||'Root descriptor'}</small></span><b>{num(n.count)}</b></button>):<p>No descriptors match your search.</p>}{matches.length>40&&<small>Refine your search to see more results.</small>}</div>}</div>
   <div className="ht-actions"><button type="button" onClick={overview}>Overview</button><button type="button" onClick={()=>setExpanded(new Set(tree.expandable))}>Expand all</button><button type="button" onClick={focusBranch} disabled={active.id===catalogRoot}>Open selected branch</button><div className="ht-mode" aria-label="Tree layout"><button type="button" aria-pressed={mode==='diagram'} onClick={()=>setMode('diagram')}>Diagram</button><button type="button" aria-pressed={mode==='compact'} onClick={()=>setMode('compact')}>Compact</button></div></div></div>
   <div className="ht-inspector" aria-live="polite"><div><p className="eyebrow">{active.depth?`Level ${active.depth} · selected descriptor`:'Entire sample'}</p><h2>{active.label}</h2><p>{active.definition}</p><div className="ht-breadcrumb">{path.map((n,i)=><span key={n.id}>{i>0&&' / '}<button type="button" onClick={()=>reveal(n.id)}>{n.label}</button></span>)}</div></div><div className="ht-inspector-counts"><strong>{num(active.count)}</strong><span>{active.depth?'Articles on this path':'Sampled articles'}</span>{active.depth<3&&<small>{hasChildren?`${num(remaining)} stop at this level`:'No deeper descriptors'}{active.depth===0?' without a tag':''}</small>}<a className="ht-article-link" href={active.depth?`/tag-lab/5000?tag=${encodeURIComponent(active.id)}#assignments`:'/tag-lab/5000#assignments'}>Browse {active.depth?'matching':'all'} articles</a></div></div>
   <div className="ht-toolbar"><span>{num(layout.positions.length-1)} of {num(allNodes.length)} descriptors visible</span>{mode==='diagram'&&<div className="ht-zoom" aria-label="Zoom controls"><button type="button" aria-label="Zoom out" disabled={zoom<=.5} onClick={()=>setZoom(z=>Math.max(.5,Math.round((z-.125)*1000)/1000))}>−</button><button type="button" onClick={()=>setZoom(1)} aria-label="Reset zoom">{Math.round(zoom*100)}%</button><button type="button" aria-label="Zoom in" disabled={zoom>=1.5} onClick={()=>setZoom(z=>Math.min(1.5,Math.round((z+.125)*1000)/1000))}>+</button></div>}</div>
   <div ref={viewport} className={`ht-viewport ${mode==='compact'?'ht-compact-viewport':''}`} aria-label="Learned hierarchy tree" tabIndex={0}>
    {mode==='diagram'?<div className="ht-graph-space" style={{width:layout.width*zoom,height:(layout.height+46)*zoom}}><div className="ht-graph" style={{width:layout.width,height:layout.height+46,transform:`scale(${zoom})`}}>
      {Array.from({length:Math.max(...layout.positions.map(x=>x.node.depth))+1},(_,d)=><div key={d} className={`ht-column-label depth-${d}`} style={{left:margin+d*columnStep,width:nodeWidth}}>{levelNames[d]}</div>)}
      <svg className="ht-edges" width={layout.width} height={layout.height} style={{top:46}} aria-hidden="true">{layout.edges.map(e=>{const a=pos.get(e.from)!,b=pos.get(e.to)!,x1=a.x+nodeWidth,y1=a.y+nodeHeight/2,x2=b.x,y2=b.y+nodeHeight/2;return <path key={e.to} d={`M${x1},${y1} H${x1+(x2-x1)/2} V${y2} H${x2}`} className={pathIds.has(e.from)&&pathIds.has(e.to)?'ht-edge-active':''}/>})}</svg>
      {layout.positions.map(p=><div className="ht-position" key={p.node.id} style={{left:p.x,top:p.y+46,width:nodeWidth,height:nodeHeight}}>{nodeCard(p.node)}</div>)}
    </div></div>:<ul className="ht-compact-tree">{compactNode(tree.root)}</ul>}
   </div>
   <p className="ht-footnote">Counts show articles whose final assigned paths include the node, so parent counts include descendants. Not every article reaches level three. The synthetic sample root is a visual grouping, not a learned descriptor. Coverage is not semantic accuracy.</p>
  </div>
 </main>
}
