"use client";
import {useEffect,useMemo,useState} from "react";
import {counts,pct,ratio,readComparison,makeTree,matchingTree,variantIds,variantsInfo,type Comparison,type Variant,type VariantId,type Node,type Metrics} from "./model";
import "./compare.css";

function MetricTable({data,cohort}:{data:Comparison;cohort:"train"|"holdout"}){
 const available=Object.fromEntries(data.variants.map(v=>[v.id,v])) as Partial<Record<VariantId,Variant>>;
 const rows:[string,(m:Metrics,v:Variant)=>string][]=[
 ["Products evaluated",m=>counts(m.total)],
 ["Learned hierarchy nodes",(_,v)=>counts(v.nodes.length)],
 ["Maximum assigned depth",m=>counts(m.maxDepth)],
 ["Root coverage",m=>pct(ratio(m.assigned,m.total))],
 ["Distinct non-empty representations",m=>counts(m.distinctRepresentations)],
 ["Assigned products sharing a representation",m=>counts(m.collisionItems)+" / "+counts(m.assigned)],
 ["Pair collision probability",m=>pct(m.pairCollisionRate)],
 ["Most frequent root share",m=>pct(m.mostFrequentRootShare??null)]
 ];
 return <><div className="tc-scroll" tabIndex={0} aria-label="Scrollable comparison table"><table className="tc-table"><caption>{cohort==="train"?"Discovery / calibration cohorts":"Frozen evaluation holdout"}</caption><thead><tr><th scope="col">Metric</th>{variantIds.map(id=><th scope="col" key={id}>{variantsInfo[id].label}<small>{available[id]?.status??"unavailable"}</small></th>)}</tr></thead><tbody>{rows.map(([label,fn])=><tr key={label}><th scope="row">{label}</th>{variantIds.map(id=>{const v=available[id],m=v?.[cohort]; return <td key={id}>{m&&v?fn(m,v):"—"}</td>})}</tr>)}</tbody></table></div>
 <p className="tc-note">Coverage = assigned root / evaluated articles. Collision items count assigned articles whose complete representation is shared with at least one other assigned article. Pair collision probability is the chance that two different randomly drawn assigned articles share the same representation. For D the representation includes path + sorted typed facet values; other variants use only the path. Missing values are not zero. More tags or lower collision alone does not establish better recommendations.</p></>;
}
function Explorer({variant}:{variant:Variant}){
 const [query,setQuery]=useState(""),[expanded,setExpanded]=useState<Set<string>>(new Set()),[selected,setSelected]=useState<string|null>(null);
 const {lookup,byParent}=useMemo(()=>makeTree(variant.nodes),[variant.nodes]);
 const matches=useMemo(()=>query.trim()?matchingTree(variant.nodes,query):null,[variant.nodes,query]);
 const current=selected?lookup.get(selected):null;
 function toggle(id:string){setExpanded(prev=>{const next=new Set(prev);next.has(id)?next.delete(id):next.add(id);return next;});}
 function list(nodes:Node[]){return <ul>{nodes.filter(n=>!matches||matches.visible.has(n.id)).map(n=>{
  const children=byParent.get(n.id)??[],open=expanded.has(n.id)||!!matches?.ancestors.has(n.id);
  return <li key={n.id}><div className={"tc-node"+(selected===n.id?" active":"")}><button type="button" aria-pressed={selected===n.id} onClick={()=>setSelected(n.id)}><strong>{n.label}</strong><small>Level {n.depth} · discovery {counts(n.trainCount)} · holdout {counts(n.holdoutCount)}</small></button>{children.length>0&&<button className="tc-toggle" disabled={!!matches?.ancestors.has(n.id)} aria-expanded={open} aria-label={(open?"Collapse ":"Expand ")+n.label} onClick={()=>toggle(n.id)}>{open?"−":"+"}</button>}</div>{open&&children.length>0&&list(children)}</li>;
 })}</ul>;}
 return <><p>{variantsInfo[variant.id].description}</p>{variant.notes.map((n,i)=><p className="tc-note" key={i}>{n}</p>)}
 {variant.nodes.length?<><div className="tc-actions"><label>Search tags or definitions<input type="search" placeholder="e.g. sweater" value={query} onChange={e=>setQuery(e.target.value)}/></label><button onClick={()=>setExpanded(new Set(variant.nodes.map(n=>n.id)))}>Expand all</button><button onClick={()=>{setQuery("");setExpanded(new Set());}}>Collapse all</button><span role="status">{matches?matches.matches.size+" matching tags":variant.nodes.length+" tags"}</span></div>
 <div className="tc-explorer"><div className="tc-tree">{matches&&matches.matches.size===0?<p>No matching tags.</p>:list(byParent.get(null)??[])}</div><aside className="tc-inspector">{current?<><p className="eyebrow">Level {current.depth}</p><h3>{current.label}</h3><p>{current.definition}</p><dl><dt>Discovery / calibration</dt><dd>{counts(current.trainCount)}</dd><dt>Holdout</dt><dd>{counts(current.holdoutCount)}</dd></dl><p className="tc-note">Counts include descendants. Cohorts may differ by variant; see study scope.</p></>:<p>Select a tag to view its definition and counts.</p>}</aside></div></>:<p role="status">No published vocabulary for this variant yet.</p>}
 {variant.facets?.length?<section className="tc-facets"><h3>Independent facets</h3><p className="tc-note">Facet counts can overlap because a product can have multiple values. Unknown attributes are not inferred.</p>{variant.facets.map(f=><details key={f.id}><summary>{f.label} · {f.values.length} values</summary><div className="tc-values">{f.values.map((x,i)=><span key={i}>{x.label}<small>Discovery {counts(x.trainCount)} · Holdout {counts(x.holdoutCount)}</small></span>)}</div></details>)}</section>:null}
 {variant.audit?<section className="tc-audit"><h3>Independent audit · {variant.audit.n} reviewed</h3><dl>{(["supported","appropriateStop","ambiguous","incorrect"] as const).map(key=><div key={key}><dt>{{supported:"Supported",appropriateStop:"Appropriate abstention",ambiguous:"Ambiguous",incorrect:"Incorrect"}[key]}</dt><dd>{variant.audit!.hasOwnProperty(key)?variant.audit![key]:"—"}</dd></div>)}</dl><p>{variant.audit.notes}</p><p className="tc-note">Model adjudication is not human-validated accuracy.</p></section>:<p className="tc-note">No published independent audit for this variant.</p>}</>;
}
export default function ComparisonPage(){
 const [data,setData]=useState<Comparison|null>(null),[error,setError]=useState(false),[variant,setVariant]=useState<VariantId>("A"),[cohort,setCohort]=useState<"train"|"holdout">("holdout");
 useEffect(()=>{const ctrl=new AbortController();fetch("/data/taxonomy-comparison.json",{signal:ctrl.signal}).then(r=>{if(!r.ok)throw Error("Not available");return r.json();}).then(readComparison).then(setData).catch(e=>{if(e.name!=="AbortError")setError(true);});return()=>ctrl.abort();},[]);
 const selected=data?.variants.find(v=>v.id===variant);
 return <main className="pilot-shell tc-page"><header className="pilot-header"><a className="wordmark" href="/">H<span>&</span>M</a><span>RECSYS LAB · RESEARCH</span><nav className="tc-nav"><a href="/tag-lab/5000">Original study</a><a href="/tag-lab/5000/tree">Original tree</a><a href="/">Storefront</a></nav></header><section className="tc-hero"><p className="eyebrow">Taxonomy experiment · version comparison</p><h1>One catalog.<br/>Five representations.</h1><p>Compare structure, specificity and reuse across frozen experimental vocabularies. The original research stays unchanged.</p></section>
 {error?<section className="pilot-panel"><h2>Comparison unavailable</h2><p role="alert">The comparison dataset is not yet available or failed validation. No experimental results are displayed.</p><a href="/tag-lab/5000">Open original study</a></section>:!data?<p role="status">Loading comparison data…</p>:<>
 <section className="pilot-panel"><div className="pilot-panel-head"><div><p className="eyebrow">What was evaluated</p><h2>{data.title}</h2></div><a href="/data/taxonomy-comparison.json" download>Download research data</a></div><p>{counts(data.metadata.trainSize)} discovery items; {counts(data.metadata.holdoutSize)} evaluation holdout items. Seed {data.metadata.seed}.</p>{data.metadata.scopeNotes.map((n,i)=><p className="tc-note" key={i}>{n}</p>)}<p className="tc-warning">No purchase-based recommendation lift or actual shopper usability is established by this comparison.</p></section>
 <section className="pilot-panel"><h2>Compare representations</h2><div className="tc-switch" aria-label="Select metric cohort">{(["holdout","train"] as const).map(c=><button key={c} aria-pressed={cohort===c} onClick={()=>setCohort(c)}>{c==="holdout"?"Holdout":"Discovery / calibration"}</button>)}</div><MetricTable data={data} cohort={cohort}/>
 {data.variants.filter(v=>v[cohort]?.depthCoverage?.length).map(v=><details key={v.id}><summary>{variantsInfo[v.id].label}: coverage by depth</summary><div className="tc-depth">{v[cohort]!.depthCoverage!.map(d=><div key={d.depth}><span>Level {d.depth}</span><b>{counts(d.assigned)} / {counts(d.eligible)} · {pct(ratio(d.assigned,d.eligible))}</b><progress value={d.assigned} max={Math.max(1,d.eligible)}/></div>)}</div></details>)}</section>
 <section className="pilot-panel"><p className="eyebrow">Interactive vocabulary</p><h2>Inspect the trees</h2><div className="tc-switch" aria-label="Choose taxonomy variant">{variantIds.map(id=><button key={id} aria-pressed={variant===id} onClick={()=>setVariant(id)}>{variantsInfo[id].label}</button>)}</div>{selected?<Explorer key={selected.id} variant={selected}/>:<p role="status">This variant has not been published yet.</p>}</section>
 </>}</main>;
}
