// Captured catalog-specific decisions from an offline ChatGPT architect/annotation
// pass. These are not API transcripts or independently executed model agents.
// Replaying the decisions runs the same validation, hierarchy and assignment code.
import { catalog } from "../app/data/catalog.ts";
import { buildVocabulary } from "./agentic-tagger.mjs";
import { writeFile } from "node:fs/promises";

const n=(id,label,definition)=>({id,label,definition});
const initial=[
  n("knits","Knitwear","Knitted tops and layering pieces, including vests, jumpers and cardigans."),
  n("woven-tops","Shirts & blouses","Shirts and blouses, including cotton, woven and lace tops."),
  n("trousers","Trousers & jeans","Tailored trousers, twill trousers and denim jeans; excludes performance tights."),
  n("dresses","Dresses","One-piece dresses."),
  n("outerwear","Outerwear","Padded or protective jackets."),
];
const sports=n("activewear","Activewear","Exercise-oriented garments with performance fabric or mobility details.");
const branches={
  knits:[
    n("sleeved-knit","Sleeved knitwear","Knitted tops with sleeves, including pullovers and cardigans."),
    n("knit-vest","Sleeveless knit layers","Sleeveless knit vests and slipovers designed for layering."),
  ],
  "woven-tops":[
    n("structured-shirt","Structured shirts","Collared or tailored shaped shirts and blouses with defined fronts."),
    n("relaxed-blouse","Relaxed & draped tops","Loose or gathered tops whose descriptions emphasize fullness or drape."),
  ],
  trousers:[
    n("denim","Denim jeans","Cotton denim jeans, including washed and stretch denim."),
    n("woven-trouser","Woven trousers","Non-denim trousers in twill or stretch weave."),
  ],
  "sleeved-knit":[
    n("fine-knit-pullover","Fine-knit pullovers","Fine-knit jumpers with shaped necklines, not front-opening cardigans."),
    n("soft-cardigan","Soft cardigans","Front-opening knitted cardigans."),
  ],
};
const samples={
  root:["0448509014","0673677002","0751471001","0762846027","0889550002","0896169005","0909370001","0924243001"],
};
// Root, child, optional finer child, and grounded evidence at each level.
const decisions={
 "0448509014":[["trousers","5-pocket, ankle-length jeans"],["denim","washed, sturdy cotton denim"]],
 "0673677002":[["knits","soft, fine knit"],["sleeved-knit","jumper with ribbed cuffs"],["fine-knit-pullover","fine knit with ribbed polo neck"]],
 "0714790020":[["trousers","5-pocket, ankle-length jeans"],["denim","washed stretch cotton denim"]],
 "0751471001":[["trousers","ankle-length cigarette trousers"],["woven-trouser","stretch weave; tapered legs"]],
 "0762846027":[["woven-tops","long-sleeved blouse in woven fabric"],["structured-shirt","collar, V-neck, buttons down the front"]],
 "0850917001":[["woven-tops","shirt in stretch cotton-blend weave"],["structured-shirt","gently fitted shirt, peak lapels and buttoned cuffs"]],
 "0865799006":[["trousers","ankle-length trousers"],["woven-trouser","washed cotton twill"]],
 "0866731001":[["activewear","sports tights in fast-drying fabric"]],
 "0889550002":[["outerwear","knee-length padded jacket with hood"]],
 "0896169005":[["knits","soft wool-blend cardigan"],["sleeved-knit","cardigan with dropped shoulders"],["soft-cardigan","cardigan with decorative buttons"]],
 "0909370001":[["dresses","short A-line jacquard dress"]],
 "0915529003":[["knits","soft fine-knit wool-blend jumper"],["sleeved-knit","long puff sleeves"],["fine-knit-pullover","fine-knit jumper with square neckline"]],
 "0915529005":[["knits","soft fine-knit wool-blend jumper"],["sleeved-knit","long puff sleeves"],["fine-knit-pullover","fine-knit jumper with square neckline"]],
 "0918292001":[["activewear","fast-drying sports tights; minimal seams for mobility"]],
 "0918522001":[["knits","soft cable knit"],["knit-vest","V-neck slipover; named vest"]],
 "0919273002":[["woven-tops","cotton-blend lace blouse"],["relaxed-blouse","draped gathers and puff sleeves"]],
 "0923758001":[["woven-tops","wide cotton shirt"],["relaxed-blouse","wide shirt and dropped shoulders"]],
 "0924243001":[["knits","soft rib knit"],["knit-vest","relaxed-fit sweater vest"]],
 "0924243002":[["knits","soft rib knit"],["knit-vest","relaxed-fit sweater vest"]],
 "0935541001":[["dresses","fitted calf-length dress"]],
};
const items=catalog.map(({id,name,type,group,appearance,colour,indexName,section,garmentGroup,description})=>({id,name,type,group,appearance,colour,indexName,section,garmentGroup,description}));
const result=await buildVocabulary(items,{
  // Deliberately smaller than the corpus. The rest of the catalog is checked
  // during annotation, exposing a vocabulary gap in the activewear segment.
  distill:(subset,parent)=>parent===null?samples.root.map(id=>subset.find(i=>i.id===id)):subset,
  architect:async({parent,cycle,reports})=>{
    if(parent===null){
      if(cycle===0)return initial;
      if(reports.some(r=>r.id==="0866731001"||r.id==="0918292001"))return [...initial,sports];
      return initial;
    }
    return branches[parent];
  },
  annotator:async({items,candidates,parent})=>items.map(item=>{
    const path=decisions[item.id];
    if(!path)throw Error("No captured model judgment for "+item.id);
    const at=parent===null?0:path.findIndex(([tag])=>tag===parent)+1;
    const decision=path[at];
    if(!decision || !candidates.some(c=>c.id===decision[0]))return {id:item.id,tag:null,evidence:decision?"No permitted descriptor fits: "+decision[1]:"No supported finer descriptor"};
    return {id:item.id,tag:decision[0],evidence:decision[1]};
  }),
  // Paper uses larger corpora. Lower split threshold permits meaningful branches
  // in this 20-item sample. Maximum three descriptor levels.
  maxDepth:3,splitThreshold:4,maxCycles:3,targetCoverage:.95,maxSiblings:8,batchSize:5,
});
const counts=Object.fromEntries(result.nodes.map(node=>[node.id,0]));
for(const row of Object.values(result.assignments)) for(const id of row.path) counts[id]++;
const paths=Object.values(result.assignments).map(row=>row.path.join("/")).filter(Boolean);
const pathCounts=Object.fromEntries(paths.map(path=>[path,paths.filter(p=>p===path).length]));
await writeFile(new URL("../app/data/agentic-tags.json",import.meta.url),JSON.stringify({
  version:"hm-agentic-v1",paper:"https://arxiv.org/abs/2602.05945",method:"Offline ChatGPT-assisted architect and annotation passes; replayable decisions, not a live independent-model ensemble.",config:{maxDepth:3,splitThreshold:4,maxCycles:3,targetCoverage:.95,batchSize:5},
  ...result,counts,metrics:{catalogSize:items.length,assigned:paths.length,descriptors:result.nodes.length,uniquePaths:Object.keys(pathCounts).length,itemsWithSharedPath:paths.filter(path=>pathCounts[path]>1).length,usedByMultipleItems:Object.values(counts).filter(n=>n>1).length}
},null,2)+"\n");
