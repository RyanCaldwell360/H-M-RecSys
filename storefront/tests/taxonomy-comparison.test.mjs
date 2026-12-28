import {test} from "node:test";
import assert from "node:assert/strict";
import {readComparison,makeTree,matchingTree,pct,ratio} from "../app/tag-lab/compare/model.ts";
const nodes=[
 {id:"a",label:"Clothing",definition:"Topmost",parent:null,depth:1,trainCount:4,holdoutCount:2},
 {id:"b",label:"Tops",definition:"Upper body",parent:"a",depth:2,trainCount:3,holdoutCount:2},
 {id:"c",label:"Sweaters",definition:"Fine knit",parent:"b",depth:3,trainCount:1,holdoutCount:1}
];
const data={schemaVersion:1,title:"Fixture only",metadata:{trainSize:4,holdoutSize:2,seed:42,scopeNotes:[]},variants:[{id:"A",status:"partial",notes:[],nodes,train:{total:4,assigned:4,distinctRepresentations:2,collisionItems:3,pairCollisionRate:.5,maxDepth:3},holdout:null,audit:null}]};
test("valid partial data and null cohorts",()=>{assert.equal(readComparison(data),data);assert.equal(pct(null),"—");assert.equal(ratio(0,0),null)});
test("tree search exposes ancestors",()=>{assert.equal(makeTree(nodes).byParent.get(null)[0].id,"a");const match=matchingTree(nodes,"fine knit");assert.deepEqual([...match.matches],["c"]);assert.deepEqual(new Set(match.ancestors),new Set(["a","b"]))});
test("duplicate and invalid parents rejected",()=>{assert.throws(()=>makeTree([...nodes,nodes[0]]));assert.throws(()=>makeTree([{...nodes[1],parent:"missing"}]));assert.throws(()=>makeTree([{...nodes[0],parent:"a"}]))});
test("invalid metric and audit rejected",()=>{const corrupt=structuredClone(data);corrupt.variants[0].train.pairCollisionRate=1.01;assert.throws(()=>readComparison(corrupt));const audit=structuredClone(data);audit.variants[0].audit={n:3,supported:1,appropriateStop:1,ambiguous:0,incorrect:0,notes:"invalid"};assert.throws(()=>readComparison(audit))});
test("duplicate variant rejected",()=>{assert.throws(()=>readComparison({...data,variants:[...data.variants,...data.variants]}))});

test("actual frozen comparison: matched 500 holdout, audit denominators, separate facets", async()=>{
 const fs=await import("node:fs/promises");
 const d=readComparison(JSON.parse(await fs.readFile(new URL("../public/data/taxonomy-comparison.json",import.meta.url),"utf8")));
 const by=Object.fromEntries(d.variants.map(v=>[v.id,v]));
 assert.equal(d.metadata.holdoutSize,500);
 for(const v of d.variants){assert.equal(v.status,"complete");assert.equal(v.holdout.total,500);assert.equal(v.audit.n,60)}
 assert.deepEqual(["A","B","C3","C","D"].map(k=>by[k].nodes.length),[360,428,271,390,390]);
 assert.deepEqual(["A","B","C3","C","D"].map(k=>by[k].holdout.distinctRepresentations),[226,256,175,223,477]);
 assert.equal(by.D.train.total,1000);assert.equal(by.C.train.total,5000);
 assert.equal(by.D.facets.length,15);assert.equal(by.D.facets.reduce((n,f)=>n+f.values.length,0),131);
 assert.equal(by.D.holdout.assigned,by.C.holdout.assigned);
 assert.ok(by.D.holdout.pairCollisionRate<by.C.holdout.pairCollisionRate);
 assert.ok(matchingTree(by.C.nodes,"skinny jeans").matches.size>0);
});
