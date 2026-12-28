export type Descriptor = { id:string; label:string; definition:string; parent:string|null; depth:number; count:number };
export const catalogRoot = '__catalog';
export const nodeWidth = 224;
export const nodeHeight = 64;
export const columnStep = 268;
export const rowStep = 82;
export const margin = 24;
export type Positioned = { node: Descriptor; x:number; y:number };
export function makeTree(nodes:Descriptor[],sampleSize:number){
 const root:Descriptor={id:catalogRoot,label:'H&M sample',definition:'The complete random sample, including articles without a supported root tag.',parent:null,depth:0,count:sampleSize};
 const lookup=new Map(nodes.map(n=>[n.id,n]));lookup.set(root.id,root);
 const children=new Map<string,Descriptor[]>();
 for(const n of nodes){const p=n.parent??catalogRoot;const a=children.get(p)??[];a.push(n);children.set(p,a)}
 for(const a of children.values())a.sort((a,b)=>b.count-a.count||a.label.localeCompare(b.label)||a.id.localeCompare(b.id));
 const child=(id:string)=>children.get(id)??[];
 const ancestors=(id:string)=>{const result:Descriptor[]=[];let n=lookup.get(id);while(n){result.unshift(n);if(n.id===catalogRoot)break;n=lookup.get(n.parent??catalogRoot)}return result};
 const descendants=(id:string):Descriptor[]=>child(id).flatMap(n=>[n,...descendants(n.id)]);
 const expandable=new Set([...children.keys()]);
 return {root,lookup,child,ancestors,descendants,expandable};
}
export function layoutTree(tree:ReturnType<typeof makeTree>,expanded:ReadonlySet<string>){
 const positions:Positioned[]=[];const edges:{from:string;to:string}[]=[];let row=0,depth=0;
 function visit(node:Descriptor){
  const x=margin+node.depth*columnStep,y=margin+row*rowStep;positions.push({node,x,y});depth=Math.max(depth,node.depth);
  const children=expanded.has(node.id)?tree.child(node.id):[];
  if(children.length){for(const c of children){edges.push({from:node.id,to:c.id});visit(c)}}else row++;
 }
 visit(tree.root);
 // A parent aligns to the first visible descendant. This keeps expansion anchored
 // without recentering (and jumping) the current branch every time it is opened.
 return {positions,edges,width:margin*2+depth*columnStep+nodeWidth,height:margin*2+Math.max(0,row-1)*rowStep+nodeHeight};
}
export function revealPath(tree:ReturnType<typeof makeTree>,expanded:ReadonlySet<string>,id:string){
 const next=new Set(expanded);for(const n of tree.ancestors(id))if(tree.expandable.has(n.id))next.add(n.id);return next;
}
export function subtreeExpansion(tree:ReturnType<typeof makeTree>,id:string){
 return new Set([...tree.ancestors(id),...tree.descendants(id)].filter(n=>tree.expandable.has(n.id)).map(n=>n.id));
}
