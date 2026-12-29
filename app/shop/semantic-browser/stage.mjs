/** Local staged adapter. Unfiltered query plan fixed by immutable catalog snapshot. No network/user data. */
import {inferSemanticIntent} from './intent.mjs';
export function createExpandedSearch(engine,semantic,{maxPlans=32,guardPlan=null}={}){
 const cache=new Map();
 async function planWithState(q){
  if(cache.has(q))return cache.get(q);let promise=(async()=>{const intent=inferSemanticIntent(q,{});if(!intent.gate)return {plan:undefined,status:'not_applicable'};try{
   const query=new URLSearchParams({q,assortment:'active'}).toString();const warm=(typeof semantic.preloadQuery==='function'?semantic.preloadQuery(q):semantic.loadType(intent.type)).catch(()=>null);const base=typeof engine.seedRanks==='function'?await engine.seedRanks(query,10):(await engine.search(query,0)).results.slice(0,10).map(p=>p.id);await warm;const r=await semantic.search(q,{},base);if(!r.gate)return {plan:undefined,status:r.reason==='semantic_index_unavailable'?'semantic_index_unavailable':'semantic_abstained'};if(r.type!==intent.type||!Array.isArray(r.rank)||r.rank.length>10||new Set(r.rank).size!==r.rank.length)return {plan:undefined,status:'plan_validation_failed'};
   // Use real canonical article lookup independent of model metadata. Fail closed if any mismatch.
   if(typeof engine.semanticEligible==='function'){const allowed=await engine.semanticEligible(r.rank,intent.type,intent.filters);if(allowed.length!==r.rank.length)return {plan:undefined,status:'plan_validation_failed'};}else for(const id of r.rank){if(!/^\d{10}$/.test(id))return {plan:undefined,status:'plan_validation_failed'};const p=await engine.item(id);if(p?.id!==id||p.type!==intent.type||(p.recentPurchaseCount??0)<=0||Object.entries(intent.filters).some(([k,v])=>p[k==='colour'?'colourFamily':k]!==v))return {plan:undefined,status:'plan_validation_failed'};}
   const finalRank=guardPlan?await guardPlan(engine,q,r.rank):r.rank;
   if(!Array.isArray(finalRank)||finalRank.some(id=>!r.rank.includes(id))||new Set(finalRank).size!==finalRank.length||finalRank.some((id,i)=>i>0&&r.rank.indexOf(id)<r.rank.indexOf(finalRank[i-1])))return {plan:undefined,status:'plan_validation_failed'};
   return {plan:Object.freeze({query:q,rank:Object.freeze([...finalRank]),type:intent.type}),status:finalRank.length?'semantic_ready':'semantic_empty'};
  }catch{return {plan:undefined,status:'stage_plan_error'}}})();cache.set(q,promise);while(cache.size>maxPlans)cache.delete(cache.keys().next().value);return promise;
 }
 async function plan(q){return (await planWithState(q)).plan}
 async function search(queryString,offset=0,saved){const p=new URLSearchParams(queryString);const q=p.get('q')??'';if(!q||q.length>200||p.getAll('q').length!==1||p.get('mode')==='text'||(p.get('assortment')&&p.get('assortment')!=='active')||saved||p.has('saved'))return engine.search(queryString,offset,saved);const intent=inferSemanticIntent(q,{});for(const [k,v] of Object.entries(intent.filters??{})){const explicit=p.getAll(k);if(explicit.length&&!explicit.includes(v))return engine.search(queryString,offset,saved)}const s=await plan(q);return engine.search(queryString,offset,saved,s)}
 return {search,plan,planWithState};
}
