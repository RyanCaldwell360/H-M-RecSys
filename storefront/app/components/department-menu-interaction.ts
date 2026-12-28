/** Intent-based disclosure controller. A real click/keyboard activation pins the
 * menu; pointer hover only opens on a desktop-capable fine pointer. */
export type MenuMode='hover'|'explicit';
type Callbacks<D>={show:(department:D,mode:MenuMode)=>void;hide:(department:D,restoreFocus:boolean)=>void;focus:(department:D)=>void};
type TimerPort={set:(run:()=>void,ms:number)=>unknown;clear:(id:unknown)=>void};
const realTimer:TimerPort={set:(run,ms)=>setTimeout(run,ms),clear:id=>clearTimeout(id as ReturnType<typeof setTimeout>)};
export const HOVER_OPEN_MS=140,HOVER_CLOSE_MS=260;
export function fineDepartmentHover(pointerType:string,buttons:number,desktop:boolean,fineHover:boolean):boolean{
 return desktop&&fineHover&&(pointerType==='mouse'||pointerType==='pen')&&buttons===0;
}
export function createDepartmentMenuInteraction<D extends string>(cb:Callbacks<D>,timers:TimerPort=realTimer){
 let open:D|null=null,mode:MenuMode|null=null,opening:unknown=null,closing:unknown=null;
 const cancelOpen=()=>{if(opening!==null)timers.clear(opening);opening=null};
 const cancelClose=()=>{if(closing!==null)timers.clear(closing);closing=null};
 const cancel=()=>{cancelOpen();cancelClose()};
 function close(restore=false){cancel();if(open!==null){const old=open;open=null;mode=null;cb.hide(old,restore)}}
 function show(d:D,next:MenuMode){
  cancel();const changed=open!==d;open=d;mode=next;
  if(changed)cb.show(d,next);
  if(next==='explicit')cb.focus(d);
 }
 function delayedClose(){
  cancelOpen();cancelClose();if(open!==null&&mode==='hover')closing=timers.set(()=>{closing=null;close(false)},HOVER_CLOSE_MS)
 }
 return {
  get current(){return open},get mode(){return mode},
  enterTrigger(d:D,allowed:boolean){
   if(!allowed)return;
   cancelClose();cancelOpen();
   // Do not steal focus from a menu pinned by click/keyboard.
   if(mode==='explicit'||open===d)return;
   opening=timers.set(()=>{opening=null;show(d,'hover')},HOVER_OPEN_MS)
  },
  leaveTrigger(allowed:boolean){if(allowed)delayedClose()},
  enterPanel(allowed:boolean){if(allowed)cancel()},
  leavePanel(allowed:boolean){if(allowed)delayedClose()},
  focusPanel(){if(open!==null){cancel();mode='explicit'}},
  toggle(d:D){if(open===d)close(true);else show(d,'explicit')},
  openExplicit(d:D){show(d,'explicit')},
  close,
  dispose(){cancel();open=null;mode=null}
 };
}

/** Abort a superseded load and reject even a loader that ignores AbortSignal.
 * isCurrent covers the brief render-to-effect-cleanup transition as well. */
export function loadDepartmentLatest<T>(load:(signal:AbortSignal)=>Promise<T>,isCurrent:()=>boolean,success:(data:T)=>void,failure:()=>void):()=>void{
 const controller=new AbortController();
 const active=()=>!controller.signal.aborted&&isCurrent();
 Promise.resolve().then(()=>{if(!active())return undefined;return load(controller.signal)}).then(data=>{if(data!==undefined&&active())success(data)}).catch(()=>{if(active())failure()});
 return ()=>controller.abort();
}

/** Serving a small precomputed asset is an optimization, never a change to
 * navigation semantics. Only a genuine non-abort failure uses the worker. */
export async function navigationWithFallback<T>(signal:AbortSignal,preferred:(signal:AbortSignal)=>Promise<T>,fallback:(signal:AbortSignal)=>Promise<T>,valid:(data:T)=>boolean):Promise<T>{
 signal.throwIfAborted();
 try{
  const data=await preferred(signal);signal.throwIfAborted();
  if(!valid(data))throw Error('Navigation snapshot mismatch');
  return data;
 }catch(error){
  if(signal.aborted||(error instanceof Error&&error.name==='AbortError'))throw error;
 }
 const data=await fallback(signal);signal.throwIfAborted();
 if(!valid(data))throw Error('Navigation index mismatch');
 return data;
}
