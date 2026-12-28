import test from "node:test";
import assert from "node:assert/strict";
import pilot from "../app/data/agentic-pilot.json" with {type:"json"};
import trace from "../public/data/agentic-pilot-trace.json" with {type:"json"};

test("random sample contains exactly 1,000 source article IDs and valid ordered descriptor paths",()=>{
 assert.equal(pilot.catalogSize,105542);
 assert.equal(pilot.sampleSize,1000);
 assert.equal(pilot.items.length,1000);
 assert.equal(new Set(pilot.items.map(r=>r.id)).size,1000);
 const tags=new Map(pilot.nodes.map(n=>[n.id,n]));
 assert.equal(tags.size,pilot.nodes.length);
 const counts={};
 for(const row of pilot.items){
   assert.ok(row.path.length<=2);
   assert.equal(row.path.length,row.evidence.length);
   row.path.forEach((id,i)=>{
     const node=tags.get(id);
     assert.ok(node,row.id);
     assert.equal(node.parent,i===0?null:row.path[i-1]);
     counts[id]=(counts[id]??0)+1;
     assert.ok(row.evidence[i].trim());
   });
 }
 for(const node of pilot.nodes)assert.equal(node.count,counts[node.id]??0);
 assert.equal(pilot.summary.rootAssigned,pilot.items.filter(p=>p.path.length).length);
 assert.equal(pilot.summary.fineAssigned,pilot.items.filter(p=>p.path.length===2).length);
 assert.equal(pilot.summary.uniquePaths,new Set(pilot.items.filter(p=>p.path.length).map(p=>p.path.join("/"))).size);
});
test("pilot reports actual coverage and uncertainty, not claimed recommendation performance",()=>{
 assert.equal(trace.initial_failure_reports.length,4);
 assert.equal(pilot.rounds[0].assigned,996);
 assert.equal(pilot.rounds[0].total,1000);
 assert.equal(trace.final_root_failures.length,1000-pilot.summary.rootAssigned);
 assert.equal(trace.final_child_failures.length,pilot.summary.fineEligible-pilot.summary.fineAssigned);
 assert.equal(trace.summary.rootAssigned,pilot.summary.rootAssigned);
 assert.ok(pilot.audit.reviewed>0);
 assert.ok(pilot.audit.accepted<=pilot.audit.reviewed);
});
