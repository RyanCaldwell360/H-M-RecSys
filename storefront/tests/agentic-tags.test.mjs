import test from "node:test";
import assert from "node:assert/strict";
import { catalog, profiles, recommend } from "../app/data/catalog.ts";
import { rank, tagRun, tagsFor, matchesTag, tagSimilarity, searchableText } from "../app/data/agentic.ts";
import {buildVocabulary} from "../scripts/agentic-tagger.mjs";

test("full catalog has one vocabulary-constrained parent-linked descriptor per level",()=>{
  const counts={};
  assert.equal(Object.keys(tagRun.assignments).length,catalog.length);
  for(const item of catalog){
    const path=tagsFor(item.id);
    assert.ok(path.length>=1&&path.length<=3,item.id);
    path.forEach((tag,i)=>{
      assert.equal(tag.depth,i+1);
      assert.equal(tag.parent,i?path[i-1].id:null);
      assert.ok(tag.evidence.length);
      counts[tag.id]=(counts[tag.id]??0)+1;
    });
  }
  assert.deepEqual(counts,tagRun.counts);
  assert.equal(tagRun.metrics.assigned,20);
  assert.equal(tagRun.metrics.descriptors,14);
});
test("coverage gaps lead to a real refinement and frozen assignment",()=>{
  const rounds=tagRun.rounds.filter(r=>r.parent===null);
  assert.equal(rounds.length,2);
  assert.equal(rounds[0].assigned,18);
  assert.deepEqual(rounds[0].reports.map(r=>r.id),["0866731001","0918292001"]);
  assert.equal(rounds[1].assigned,20);
  assert.equal(tagsFor("0866731001")[0].id,"activewear");
  assert.equal(tagsFor("0918292001")[0].id,"activewear");
});
test("shared descriptors join variants, permit fine filters and recover unknown catalog type",()=>{
  assert.equal(tagSimilarity("0915529003","0915529005"),1);
  assert.equal(tagSimilarity("0448509014","0714790020"),1);
  assert.equal(tagSimilarity("0448509014","0865799006"),.5);
  assert.equal(tagSimilarity("0448509014","0866731001"),0);
  assert.equal(tagsFor("0923758001")[1].id,"relaxed-blouse");
  assert.equal(catalog.filter(p=>matchesTag(p.id,"denim")).length,2);
  assert.equal(catalog.filter(p=>matchesTag(p.id,"knits")).length,7);
  assert.match(searchableText(catalog.find(p=>p.id==="0923758001")),/relaxed & draped tops/);
});
test("recommendation toggle retains original baseline; tag scores are bounded and exclude purchases",()=>{
  for(const id of Object.keys(profiles)){
    assert.deepEqual(rank(id,"baseline"),recommend(id));
    const rows=rank(id,"agentic");
    assert.equal(rows.length,catalog.length-profiles[id].purchased.length);
    assert.ok(rows.every(r=>r.score>=0&&r.score<=1&&!profiles[id].purchased.includes(r.product.id)));
    assert.ok(rows.every((r,i)=>i===0||rows[i-1].score>=r.score));
  }
});
test("pipeline batches annotations, refines on anomalies, and constrains final output",async()=>{
  const items=[{id:"1"},{id:"2"}];
  const events=[];
  const result=await buildVocabulary(items,{
    distill:items=>items.slice(0,1),batchSize:1,splitThreshold:3,
    architect:async({cycle,reports})=>{
      if(cycle)assert.equal(reports.length,1);
      const labels=[{id:"a",label:"A",definition:"first"}];
      return cycle?[...labels,{id:"b",label:"B",definition:"second"}]:labels;
    },
    annotator:async({items,candidates,phase})=>{events.push(phase);return items.map(i=>({id:i.id,tag:i.id==="1"?"a":candidates.some(n=>n.id==="b")?"b":null,evidence:"fixture"}));}
  });
  assert.deepEqual(result.assignments["2"].path,["b"]);
  assert.equal(events.filter(x=>x==="final").length,2);
  await assert.rejects(buildVocabulary(items,{distill:x=>x,architect:async()=>[{id:"a",label:"A",definition:"a"}],annotator:async({items})=>items.map(i=>({id:i.id,tag:"invented",evidence:"fixture"}))}),/Invalid annotation/);
});

test("new-corpus role adapters and representative sampler have explicit contracts",async()=>{
  const {semanticAgentRoles,diverseSample}=await import("../scripts/agentic-tagger-roles.mjs");
  const sample=diverseSample(catalog,8);
  assert.equal(sample.length,8);
  assert.equal(new Set(sample.map(x=>x.id)).size,8);
  const calls=[];
  const roles=semanticAgentRoles(async call=>{calls.push(call);return []});
  await roles.architect({parent:null,depth:1,sample,previous:[],reports:[],cycle:0});
  await roles.annotator({items:sample,candidates:[],parent:null,phase:"final"});
  assert.deepEqual(calls.map(c=>c.role),["architect","annotator"]);
  assert.match(calls[1].instruction,/exactly one/);
});
