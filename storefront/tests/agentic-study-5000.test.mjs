import test from "node:test";
import assert from "node:assert/strict";
import summary from "../app/data/agentic-study-5000-summary.json" with {type:"json"};
import items from "../public/data/agentic-study-5000-items.json" with {type:"json"};
test("fresh 5K AgenticTagger export has all records, constrained hierarchy, traceable paths",()=>{
 assert.equal(summary.sampleSize,5000);
 assert.equal(summary.sourceSize,105542);
 assert.equal(summary.provenance.blankVocabulary,true);
 assert.equal(items.length,5000);
 assert.equal(new Set(items.map(i=>i.id)).size,5000);
 const tags=new Map(summary.nodes.map(n=>[n.id,n]));
 assert.equal(tags.size,summary.nodes.length);
 const counts={};
 for(const i of items){
  assert.ok(i.path.length<=3);
  assert.ok(i.evidence.length>=i.path.length);
  i.path.forEach((id,idx)=>{
   const n=tags.get(id);assert.ok(n,i.id);
   assert.equal(n.parent,idx?i.path[idx-1]:null);
   assert.equal(n.depth,idx+1);
   assert.ok(i.evidence[idx].trim());
   counts[id]=(counts[id]??0)+1;
  });
 }
 for(const n of summary.nodes)assert.equal(n.count,counts[n.id]??0);
 assert.equal(summary.summary.rootAssigned,items.filter(i=>i.path.length>0).length);
 assert.equal(summary.summary.depth2Assigned,items.filter(i=>i.path.length>1).length);
 assert.equal(summary.summary.depth3Assigned,items.filter(i=>i.path.length>2).length);
 assert.equal(summary.summary.distinctPaths,new Set(items.filter(i=>i.path.length).map(i=>i.path.join("/"))).size);
});
test("audit counts, eligible coverage, and build stage history remain separate",()=>{
 const audit=summary.audit;assert.equal(audit.n,100);assert.equal(audit.supported+audit.ambiguous+audit.incorrect+audit.appropriateStop,audit.n);
 assert.match(audit.notes,/human|model/i);
 assert.ok(summary.stages.every(s=>s.assigned>=0&&s.assigned<=s.total));
 assert.equal(summary.stages[0].assigned,4842);assert.equal(summary.stages[1].assigned,4981);
 assert.match(summary.stages.at(-1).name,/Frozen final/);
});
