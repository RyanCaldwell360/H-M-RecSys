"use client";
import {useEffect,useMemo,useState} from "react";
import pilotData from "../data/agentic-pilot.json";

type Node={id:string;label:string;definition:string;parent:string|null;count:number};
type Item={id:string;name:string;type:string;colour:string;description:string;path:string[];evidence:string[];root_report:string;child_report:string};
type Round={stage:string;assigned:number;total:number;notes:string};
type Pilot={catalogSize:number;sampleSize:number;seed:number;source:string;architect:string;annotator:string;rounds:Round[];nodes:Node[];items:Item[];initialFailures:{id:string;name:string;report:string}[];audit:{reviewed:number;accepted:number;notes:string} | null;notes:string;summary:{rootAssigned:number;fineEligible:number;fineAssigned:number;sharedPath:number;uniquePaths:number}};
const pilot:Pilot=pilotData;
const tags=new Map(pilot.nodes.map(n=>[n.id,n]));
export default function TagLab(){
 const [query,setQuery]=useState(""),[filter,setFilter]=useState(""),[page,setPage]=useState(1),[selected,setSelected]=useState<Item|null>(null);
 useEffect(()=>{if(!selected)return;const onKey=(event:KeyboardEvent)=>{if(event.key==="Escape")setSelected(null)};window.addEventListener("keydown",onKey);const previous=document.body.style.overflow;document.body.style.overflow="hidden";return()=>{window.removeEventListener("keydown",onKey);document.body.style.overflow=previous};},[selected]);
 const matches=useMemo(()=>pilot.items.filter(p=>(!filter||(filter==="__unassigned"?p.path.length===0:p.path.includes(filter)))&&query.trim().toLowerCase().split(/\s+/).every(term=>[p.id,p.name,p.type,p.colour,p.description,...p.path.map(id=>tags.get(id)?.label??id)].join(" ").toLowerCase().includes(term))),[query,filter]);
 const pageSize=24,pages=Math.max(1,Math.ceil(matches.length/pageSize)),shown=matches.slice((Math.min(page,pages)-1)*pageSize,Math.min(page,pages)*pageSize);
 const roots=pilot.nodes.filter(n=>n.parent===null).sort((a,b)=>b.count-a.count);
 return <main className="pilot-shell">
  <header className="pilot-header"><a className="wordmark" href="/">H<span>&</span>M</a><span>RECSYS LAB · RESEARCH</span><div className="s5-links"><a href="/tag-lab/5000">5,000-item experiment</a> · <a href="/">Storefront</a></div></header>
  <section className="pilot-hero">
   <p className="eyebrow">AgenticTagger · catalog experiment</p>
   <h1>A vocabulary<br/>built from data.</h1>
   <p>The first real agent-based run on a random sample of H&M competition articles. Explore how the vocabulary groups products and see the evidence behind each assignment.</p>
   <div className="pilot-stats"><div><b>{pilot.sampleSize.toLocaleString()}</b><span>Random articles</span></div><div><b>{(100*pilot.summary.rootAssigned/pilot.sampleSize).toFixed(1)}%</b><span>Root coverage</span></div><div><b>{pilot.nodes.length}</b><span>Vocabulary descriptors</span></div><div><b>{pilot.summary.uniquePaths}</b><span>Distinct paths</span></div></div>
  </section>
  <section className="pilot-panel">
   <div className="pilot-panel-head"><div><p className="eyebrow">Experiment trace</p><h2>How the vocabulary evolved</h2></div><div className="pilot-downloads"><a href="/data/agentic-pilot.csv" download>Assignments (CSV)</a><a href="/data/agentic-pilot-trace.json" download>Run trace (JSON)</a></div></div>
   <div className="pilot-rounds">{pilot.rounds.map((r,i)=><article key={i}><h3>{r.stage}</h3><b>{r.assigned.toLocaleString()} / {r.total.toLocaleString()}</b><progress value={r.assigned} max={r.total}/><small>{r.notes}</small></article>)}</div>
   <div className="pilot-gaps"><h3>Initial vocabulary gaps</h3>{pilot.initialFailures.map(f=><div key={f.id}><strong>{f.name}</strong><span>{f.report}</span></div>)}</div>
   <div className="pilot-audit"><strong>Coverage ≠ correctness.</strong> {pilot.audit?`Independent model review supported ${pilot.audit.accepted} of ${pilot.audit.reviewed} audited assignments. ${pilot.audit.notes}`:"No independent accuracy estimate is reported."} {pilot.notes}</div>
   <div className="pilot-provenance"><span>Source: <a href={pilot.source} target="_blank" rel="noreferrer">{pilot.catalogSize.toLocaleString()} article records</a></span><span>Seed: {pilot.seed}</span><span>Architect: {pilot.architect}</span><span>Annotator: {pilot.annotator}</span><a href="https://arxiv.org/abs/2602.05945" target="_blank" rel="noreferrer">Paper §4</a></div>
  </section>
  <section className="pilot-panel">
   <div className="pilot-panel-head"><div><p className="eyebrow">Semantic catalog</p><h2>Browse the sample</h2></div><span>{matches.length.toLocaleString()} matching articles</span></div>
   <div className="pilot-browser">
    <aside className="pilot-taxonomy">
      <button className={!filter?"selected":""} onClick={()=>{setFilter("");setPage(1)}}>All products <b>{pilot.sampleSize}</b></button>
      {pilot.sampleSize>pilot.summary.rootAssigned&&<button className={filter==="__unassigned"?"selected":""} onClick={()=>{setFilter("__unassigned");setPage(1)}}>Unassigned <b>{pilot.sampleSize-pilot.summary.rootAssigned}</b></button>}
      {roots.map(n=><div key={n.id} className="pilot-branch"><button className={filter===n.id?"selected":""} onClick={()=>{setFilter(n.id);setPage(1)}}>{n.label}<b>{n.count}</b></button>{(filter===n.id||pilot.nodes.some(c=>c.id===filter&&c.parent===n.id))&&pilot.nodes.filter(c=>c.parent===n.id).sort((a,b)=>b.count-a.count).map(c=><button className={`pilot-child ${filter===c.id?"selected":""}`} key={c.id} onClick={()=>{setFilter(c.id);setPage(1)}}>{c.label}<b>{c.count}</b></button>)}</div>)}
    </aside>
    <div className="pilot-results">
     <label className="pilot-search"><span>Search articles</span><input type="search" value={query} placeholder="Search name, description or tag" onChange={e=>{setQuery(e.target.value);setPage(1)}}/></label>
     {filter&&filter!=="__unassigned"&&<p className="pilot-definition"><b>{tags.get(filter)?.label}</b> · {tags.get(filter)?.definition}</p>}
     <div className="pilot-grid">{shown.map(p=><button type="button" className="pilot-product" key={p.id} onClick={()=>setSelected(p)}><span className="pilot-type">{p.type} · {p.colour}</span><strong>{p.name}</strong><span className="pilot-path">{p.path.map(id=>tags.get(id)?.label??id).join(" / ")||"Unassigned"}</span><small>{p.description||"No source description"}</small><span className="pilot-id">Article {p.id}</span></button>)}</div>
     {!shown.length&&<p>No articles match these filters.</p>}
     <div className="pilot-pagination"><button disabled={page<=1} onClick={()=>setPage(page-1)}>Previous</button><span>Page {Math.min(page,pages)} of {pages}</span><button disabled={page>=pages} onClick={()=>setPage(page+1)}>Next</button></div>
    </div>
   </div>
  </section>
  {selected&&<div className="drawer-backdrop" onClick={()=>setSelected(null)}><section className="model-drawer" role="dialog" aria-modal="true" aria-label={selected.name} onClick={e=>e.stopPropagation()}><button className="modal-close" aria-label="Close" onClick={()=>setSelected(null)}>×</button><p className="eyebrow">Article {selected.id}</p><h2 style={{fontSize:"clamp(36px,5vw,54px)"}}>{selected.name}</h2><p className="drawer-intro">{selected.description||"No source description available."}</p><h3>Ordered descriptor path</h3>{selected.path.map((id,i)=><div className="pilot-evidence" key={id}><span>Level {i+1}</span><strong>{tags.get(id)?.label}</strong><p>{selected.evidence[i]}</p></div>)}{!selected.path.length&&<p>Unassigned: {selected.root_report}</p>}{selected.path.length===1&&<p className="drawer-intro">{selected.child_report}</p>}</section></div>}
 </main>;
}
