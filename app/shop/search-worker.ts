import {createBitSearch,staticLoad} from './bitset-search.ts';
import {createBrowserSemanticSearch} from './semantic-browser/adapter.mjs';
const engine=createBitSearch(staticLoad), active=new Set<number>(),cancelled=new Set<number>();
const semantic=createBrowserSemanticSearch(engine,(name:string)=>fetch('/data/semantic-stage/'+name,{credentials:'same-origin'}));
self.onmessage=async(e:MessageEvent)=>{
 const {id,action,query,offset,saved,article,ordinal,department,prefix,context}=e.data;
 if(action==="cancel"){if(active.has(id))cancelled.add(id);return}
 active.add(id);
 if(action==='suggest'&&typeof prefix==='string')semantic.warm(prefix,String(context??''));
 try{
  const result=action==='meta'?await engine.meta():action==='item'?await engine.item(article):action==='variants'?await engine.variants(article,query??''):action==='preview'?await engine.preview(ordinal):action==='navigation'?await engine.navigation(department,query??''):action==='suggest'?await engine.suggest(prefix??'',context??'',()=>cancelled.has(id)):await semantic.search(query,offset,saved);
  if(!cancelled.has(id))self.postMessage({id,result});
 }catch(err){if(!cancelled.has(id))self.postMessage({id,error:err instanceof Error?err.message:'Search unavailable'})}
 finally{active.delete(id);cancelled.delete(id)}
};
