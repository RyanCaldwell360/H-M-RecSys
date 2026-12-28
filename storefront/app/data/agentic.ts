import artifact from "./agentic-tags.json" with { type: "json" };
import { catalog, profiles, recommend, type ProfileId, type Product, type Recommendation } from "./catalog.ts";

export const tagRun=artifact;
export const tagNodes=artifact.nodes;
const byTag=new Map(tagNodes.map(node=>[node.id,node]));
const assignments:Record<string,{path:string[];evidence:string[]}>=artifact.assignments;

export function tagsFor(id:string) {
  const row=assignments[id];
  return (row?.path??[]).map((tag,i)=>({...byTag.get(tag)!,evidence:row.evidence[i]}));
}
export function matchesTag(id:string,tag:string) {
  return tag==="" || (assignments[id]?.path??[]).includes(tag);
}
export function tagSimilarity(a:string,b:string) {
  const left=assignments[a]?.path??[],right=assignments[b]?.path??[];
  if(!left.length||!right.length)return 0;
  let overlap=0;
  while(overlap<Math.min(left.length,right.length)&&left[overlap]===right[overlap]) overlap++;
  return overlap/Math.max(left.length,right.length);
}
export function agenticRecommend(profileId:ProfileId):Recommendation[] {
  const profile=profiles[profileId],maxPopularity=Math.max(...catalog.map(p=>p.popularity));
  return catalog.filter(p=>!profile.purchased.includes(p.id)).map(product=>{
    const closest=profile.purchased.map(id=>({id,score:tagSimilarity(id,product.id)})).sort((a,b)=>b.score-a.score)[0];
    const affinity=closest?.score??0;
    const matching=closest && tagsFor(product.id).filter((tag,i)=>tag.id===tagsFor(closest.id)[i]?.id).at(-1);
    const colourMatch=profile.colours.includes(product.colour);
    const score=.45*affinity+.35*(product.popularity/maxPopularity)+.2*Number(colourMatch);
    const reason=affinity&&matching? `Similar to your ${matching.label.toLowerCase()}`:colourMatch?`In your ${product.colour.toLowerCase()} palette`:"Popular discovery";
    return {product,score,reason};
  }).sort((a,b)=>b.score-a.score||b.product.popularity-a.product.popularity||a.product.id.localeCompare(b.product.id));
}
export function rank(profileId:ProfileId,mode:"baseline"|"agentic") {
  return mode==="baseline"?recommend(profileId):agenticRecommend(profileId);
}
export function searchableText(product:Product){
  return [product.name,product.type,product.colour,product.section,product.description,...tagsFor(product.id).map(tag=>tag.label)].join(" ").toLowerCase();
}
