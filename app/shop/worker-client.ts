import {createBitSearch,staticLoad} from './bitset-search.ts';
type WorkerAction='meta'|'search'|'item'|'variants'|'preview'|'navigation'|'suggest';
type Pending={resolve:(result:any)=>void;reject:(error:Error)=>void;action:WorkerAction;args:Record<string,unknown>;signal?:AbortSignal;cleanup:()=>void};
export function openSearchWorker(){
 const local=()=>createBitSearch(staticLoad);
 let fallback:ReturnType<typeof local>|undefined;
 let w:Worker|null=null;
 try{w=new Worker('/data/shop-bits/worker.js?v=semantic-browser-sleeve-v1',{type:'module'})}catch{fallback=local()}
 let id=0,closed=false;const pending=new Map<number,Pending>();
 const complete=(id:number,result:any,error?:Error)=>{const p=pending.get(id);if(!p)return;pending.delete(id);p.cleanup();if(error)p.reject(error);else p.resolve(result)};
 const runLocal=async(key:number,p:Pending)=>{
  try{const engine=fallback??=local();const a=p.args;
   const result=p.action==='meta'?await engine.meta():p.action==='item'?await engine.item(String(a.article)):p.action==='variants'?await engine.variants(String(a.article),String(a.query??'')):p.action==='preview'?await engine.preview(Number(a.ordinal)):p.action==='navigation'?await engine.navigation(String(a.department),String(a.query??'')):p.action==='suggest'?await engine.suggest(String(a.prefix??''),String(a.context??''),()=>!!p.signal?.aborted):await engine.search(String(a.query??''),Number(a.offset??0),a.saved as string[]|undefined);
   complete(key,result);
  }catch(err){complete(key,null,err instanceof Error?err:Error('Search unavailable'))}
 };
 if(w){
  w.onmessage=e=>{const r=e.data;complete(r.id,r.result,r.error?Error(r.error):undefined)};
  w.onerror=()=>{w?.terminate();w=null;fallback=local();for(const [key,p] of pending)void runLocal(key,p)};
 }
 return {call<T>(action:WorkerAction,args:Record<string,unknown>={},signal?:AbortSignal):Promise<T>{
    if(closed||signal?.aborted)return Promise.reject(Error('Search cancelled'));
    const key=++id;return new Promise((resolve,reject)=>{
     const stop=()=>{w?.postMessage({id:key,action:'cancel'});complete(key,null,Error('Search cancelled'))};
     const p={resolve,reject,action,args,signal,cleanup:()=>signal?.removeEventListener('abort',stop)};
     pending.set(key,p);signal?.addEventListener('abort',stop,{once:true});
     if(w)w.postMessage({id:key,action,...args});else void runLocal(key,p);
    });
 },close(){closed=true;w?.terminate();w=null;for(const key of pending.keys())complete(key,null,Error('Search closed'))}};
}
