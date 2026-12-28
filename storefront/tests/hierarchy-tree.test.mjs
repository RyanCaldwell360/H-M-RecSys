import {test} from 'node:test';
import assert from 'node:assert/strict';
import summary from '../app/data/agentic-study-5000-summary.json' with {type:'json'};
import {makeTree,layoutTree,revealPath,subtreeExpansion,catalogRoot,nodeHeight,nodeWidth} from '../app/tag-lab/5000/tree/model.ts';
const tree=makeTree(summary.nodes,summary.sampleSize);
const roots=tree.child(catalogRoot);
const grand=summary.nodes.find(n=>n.depth===3);
test('tree overview contains exactly nineteen learned roots and a synthetic sample parent',()=>{
 const l=layoutTree(tree,new Set([catalogRoot]));
 assert.equal(roots.length,19);assert.equal(l.positions.length,20);assert.equal(l.edges.length,19);
 assert.equal(l.positions[0].node.count,5000);
 assert.equal(roots.reduce((sum,n)=>sum+n.count,0),4975);
 assert(l.edges.every(e=>e.from===catalogRoot));
});
test('expanded tree is one connected graph with all 360 real nodes and accurate parent links',()=>{
 const l=layoutTree(tree,tree.expandable);const ids=new Set(l.positions.map(p=>p.node.id));
 assert.equal(ids.size,361);assert.equal(l.edges.length,360);
 assert.deepEqual(summary.nodes.map(n=>n.id).filter(id=>!ids.has(id)),[]);
 for(const e of l.edges)assert.equal(e.from,tree.lookup.get(e.to).parent??catalogRoot);
 for(const depth of [0,1,2,3]){
  const col=l.positions.filter(p=>p.node.depth===depth).sort((a,b)=>a.y-b.y);
  for(let i=1;i<col.length;i++)assert(col[i].y>=col[i-1].y+nodeHeight,`${col[i].node.id} overlaps`);
 }
 for(const p of l.positions){assert(p.x+nodeWidth<=l.width);assert(p.y+nodeHeight<=l.height)}
});
test('revealing a grandchild opens its ancestors, while branch mode opens that subtree only',()=>{
 const expanded=revealPath(tree,new Set([catalogRoot]),grand.id);
 const path=tree.ancestors(grand.id);assert.equal(path.length,4);
 assert(path.slice(0,-1).every(n=>expanded.has(n.id)));
 assert(layoutTree(tree,expanded).positions.some(p=>p.node.id===grand.id));
 const selected=path[1];const focused=subtreeExpansion(tree,selected.id);
 assert(tree.descendants(selected.id).every(n=>layoutTree(tree,focused).positions.some(p=>p.node.id===n.id)));
 assert(roots.filter(n=>n.id!==selected.id).every(n=>!focused.has(n.id)));
 for(const n of summary.nodes)assert(tree.child(n.id).reduce((sum,c)=>sum+c.count,0)<=n.count);
});
