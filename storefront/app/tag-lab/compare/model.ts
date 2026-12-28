export const variantIds = ["A","B","C3","C","D"] as const;
export type VariantId=typeof variantIds[number];
export const variantsInfo:Record<VariantId,{label:string;description:string}>={
 A:{label:"A · Original hierarchy",description:"Frozen three-level study; the reference baseline."},
 B:{label:"B · Depth extension",description:"Original roots with additional splits."},
 C3:{label:"C3 · Fresh three-level prefix",description:"Fresh, broader hierarchy truncated at depth three."},
 C:{label:"C · Full fresh hierarchy",description:"Broader roots with additional depth where supported."},
 D:{label:"D · Hierarchy + facets",description:"Fresh full hierarchy and separate product attributes."}
};
export type Node={id:string;label:string;definition:string;parent:string|null;depth:number;trainCount:number|null;holdoutCount:number|null};
export type Metrics={total:number;assigned:number;distinctRepresentations:number;collisionItems:number;pairCollisionRate:number|null;mostFrequentRootShare?:number|null;maxDepth:number;depthCoverage?:{depth:number;assigned:number;eligible:number}[]};
export type Audit={n:number;supported:number;ambiguous:number;incorrect:number;appropriateStop:number;notes:string};
export type Facet={id:string;label:string;values:{label:string;trainCount:number|null;holdoutCount:number|null}[]};
export type Variant={id:VariantId;status:"complete"|"partial"|"unavailable";notes:string[];nodes:Node[];train:Metrics|null;holdout:Metrics|null;audit:Audit|null;facets?:Facet[]};
export type Comparison={schemaVersion:1;title:string;metadata:{trainSize:number;holdoutSize:number;seed:number;scopeNotes:string[]};variants:Variant[]};
export const pct=(value:number|null)=>value===null?"—":(100*value).toFixed(2)+"%";
export const counts=(value:number|null|undefined)=>value==null?"—":value.toLocaleString("en-US");
export const ratio=(a:number,b:number)=>b?a/b:null;
export function makeTree(nodes:Node[]){
 const lookup=new Map(nodes.map(n=>[n.id,n]));
 const byParent=new Map<string|null,Node[]>();
 if(lookup.size!==nodes.length)throw Error("Duplicate descriptor IDs");
 for(const n of nodes){
  const parent=n.parent===null?null:lookup.get(n.parent);
  if((n.parent!==null&&!parent)||n.depth!==(parent?parent.depth+1:1))throw Error("Invalid parent/depth");
  const children=byParent.get(n.parent)??[];children.push(n);byParent.set(n.parent,children);
 }
 for(const children of byParent.values())children.sort((a,b)=>(b.trainCount??-1)-(a.trainCount??-1)||a.label.localeCompare(b.label));
 return {lookup,byParent};
}
export function matchingTree(nodes:Node[],query:string){
 const {lookup}=makeTree(nodes),visible=new Set<string>(),matches=new Set<string>(),ancestors=new Set<string>();
 const words=query.toLowerCase().trim().split(/\s+/).filter(Boolean);
 for(const n of nodes)if(words.every(w=>[n.id,n.label,n.definition].join(" ").toLowerCase().includes(w))){
  matches.add(n.id);visible.add(n.id);
  let ancestor=n.parent?lookup.get(n.parent):undefined;
  while(ancestor){visible.add(ancestor.id);ancestors.add(ancestor.id);ancestor=ancestor.parent?lookup.get(ancestor.parent):undefined;}
 }
 return {visible,matches,ancestors};
}
const integer=(n:unknown)=>typeof n==="number"&&Number.isSafeInteger(n)&&n>=0;
const fraction=(n:unknown)=>n===null||(typeof n==="number"&&Number.isFinite(n)&&n>=0&&n<=1);
const optionalCount=(n:unknown)=>n===null||integer(n);
export function readComparison(value:unknown):Comparison{
 const d=value as Comparison;
 if(!d||d.schemaVersion!==1||typeof d.title!=="string"||!d.metadata||!integer(d.metadata.trainSize)||!integer(d.metadata.holdoutSize)||!Array.isArray(d.metadata.scopeNotes)||!Array.isArray(d.variants))throw Error("Invalid comparison metadata");
 const seen=new Set<string>();
 for(const v of d.variants){
  if(!variantIds.includes(v.id)||seen.has(v.id)||!["complete","partial","unavailable"].includes(v.status)||!Array.isArray(v.nodes)||!Array.isArray(v.notes))throw Error("Invalid variant");
  seen.add(v.id);
  for(const n of v.nodes)if(typeof n.id!=="string"||typeof n.label!=="string"||typeof n.definition!=="string"||!integer(n.depth)||!optionalCount(n.trainCount)||!optionalCount(n.holdoutCount))throw Error("Invalid descriptor");
  makeTree(v.nodes);
  for(const m of [v.train,v.holdout])if(m!==null&&(!m||![m.total,m.assigned,m.distinctRepresentations,m.collisionItems,m.maxDepth].every(integer)||m.assigned>m.total||m.distinctRepresentations>m.assigned||m.collisionItems>m.assigned||!fraction(m.pairCollisionRate)||m.mostFrequentRootShare!==undefined&&!fraction(m.mostFrequentRootShare)))throw Error("Invalid metric");
  if(v.audit!==null&&(!v.audit||![v.audit.n,v.audit.supported,v.audit.ambiguous,v.audit.incorrect,v.audit.appropriateStop].every(integer)||v.audit.supported+v.audit.ambiguous+v.audit.incorrect+v.audit.appropriateStop!==v.audit.n))throw Error("Invalid audit");
  if(v.facets!==undefined&&(!Array.isArray(v.facets)||v.facets.some(f=>!f||typeof f.id!=="string"||typeof f.label!=="string"||!Array.isArray(f.values)||f.values.some(x=>typeof x.label!=="string"||!optionalCount(x.trainCount)||!optionalCount(x.holdoutCount)))))throw Error("Invalid facets");
 }
 return d;
}
