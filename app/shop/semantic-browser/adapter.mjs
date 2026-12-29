import {WorkerSemanticService} from './worker-semantic.mjs';
import {createExpandedSearch} from './stage.mjs';
import {inferSemanticIntent} from './intent.mjs';
import {sleeveGuard} from './sleeve-guard.mjs';
// Private static product-derived assets are requested lazily inside browser's
// existing catalog worker, never the shared server/photo-serving isolate.
export function createBrowserSemanticSearch(engine,fetchAsset){
 const semantic=new WorkerSemanticService(fetchAsset,{cacheBytes:16*1024*1024});
 const expanded=createExpandedSearch(engine,semantic,{maxPlans:12,guardPlan:sleeveGuard});
 // Warm only on unambiguous feature queries, never for ordinary browsing.
 let prefetching=null;
 function warm(prefix,queryContext){
  const intent=inferSemanticIntent(prefix,{});
  if(!intent.gate||!['active',null].includes(new URLSearchParams(queryContext).get('assortment')))return;
  if(prefetching)return;
  prefetching=semantic.loadType(intent.type).catch(()=>null).finally(()=>{prefetching=null});
 }
 return {search:expanded.search,warm,planWithState:expanded.planWithState};
}
