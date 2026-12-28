// Algorithmic adaptation of Xie et al., AgenticTagger, arXiv:2602.05945v2, §4.
// Models are injected, so no credentials or network calls are needed by the storefront.
export async function buildVocabulary(items, {architect, annotator, distill, maxDepth=3, splitThreshold=4, maxCycles=3, targetCoverage=.95, maxSiblings=8, batchSize=8}) {
  if (!items.length || new Set(items.map(i=>i.id)).size!==items.length) throw Error("Expected nonempty unique item IDs");
  const nodes=[], rounds=[];
  const queue=[{id:null,items,depth:1}];
  const assign=async (subset, candidates, parent, phase)=>{
    const batches=[];
    for(let i=0;i<subset.length;i+=batchSize) batches.push(subset.slice(i,i+batchSize));
    const rows=(await Promise.all(batches.map(batch=>annotator({items:batch,candidates,parent,phase})))).flat();
    const byId=new Map(rows.map(row=>[row.id,row]));
    if(rows.length!==subset.length || byId.size!==rows.length) throw Error("Annotator must return exactly one row per item");
    return subset.map(item=>{
      const row=byId.get(item.id);
      if(!row || (row.tag!==null && !candidates.some(n=>n.id===row.tag)) || !row.evidence?.trim()) throw Error("Invalid annotation: "+item.id);
      return row;
    });
  };
  while(queue.length){
    const parent=queue.shift();
    const sample=distill(parent.items,parent.id);
    let candidates=[], rows=[];
    for(let cycle=0;cycle<maxCycles;cycle++){
      const reports=rows.filter(row=>row.tag===null);
      const proposed=await architect({parent:parent.id,depth:parent.depth,sample,previous:candidates,reports,cycle});
      if(!Array.isArray(proposed)||!proposed.length||proposed.length>maxSiblings||new Set(proposed.map(n=>n.id)).size!==proposed.length || proposed.some(n=>!n.id||!n.label||!n.definition||nodes.some(old=>old.id===n.id))) throw Error("Invalid vocabulary");
      candidates=proposed.map(n=>({...n,parent:parent.id,depth:parent.depth}));
      rows=await assign(parent.items,candidates,parent.id,"build");
      const misses=rows.filter(r=>r.tag===null);
      const coverage=1-misses.length/parent.items.length;
      rounds.push({parent:parent.id,depth:parent.depth,cycle:cycle+1,sampleIds:sample.map(i=>i.id),candidateIds:candidates.map(n=>n.id),assigned:rows.length-misses.length,total:rows.length,reports:misses});
      if(coverage>=targetCoverage) break;
    }
    // Do not add a split that does not separate the subset into distinct groups.
    const populated=candidates.filter(node=>rows.some(row=>row.tag===node.id));
    if(parent.id!==null && populated.length<2) continue;
    nodes.push(...populated);
    if(parent.depth<maxDepth){
      for(const node of populated){
        const cluster=parent.items.filter(item=>rows.find(row=>row.id===item.id)?.tag===node.id);
        if(cluster.length>=splitThreshold) queue.push({id:node.id,items:cluster,depth:parent.depth+1});
      }
    }
  }
  // A second pass assigns against the frozen tree. One child per level; abstain
  // when no descriptor is warranted, rather than inventing a new vocabulary term.
  const assignments=Object.fromEntries(items.map(item=>[item.id,{path:[],evidence:[]}]));
  async function walk(subset,parent){
    const candidates=nodes.filter(node=>node.parent===parent);
    if(!candidates.length||!subset.length) return;
    const rows=await assign(subset,candidates,parent,"final");
    for(const row of rows){
      if(row.tag!==null){assignments[row.id].path.push(row.tag);assignments[row.id].evidence.push(row.evidence);}
    }
    await Promise.all(candidates.map(node=>walk(subset.filter(item=>rows.find(row=>row.id===item.id)?.tag===node.id),node.id)));
  }
  await walk(items,null);
  return {nodes,rounds,assignments};
}
