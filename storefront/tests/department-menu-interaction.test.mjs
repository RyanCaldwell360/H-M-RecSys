import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {createDepartmentMenuInteraction,fineDepartmentHover,loadDepartmentLatest,navigationWithFallback,HOVER_OPEN_MS,HOVER_CLOSE_MS} from '../app/components/department-menu-interaction.ts';
function harness(){
 let time=0,counter=0;const jobs=new Map(),events=[];
 const port={set:(run,ms)=>{let id=++counter;jobs.set(id,{run,at:time+ms});return id},clear:id=>jobs.delete(id)};
 const controller=createDepartmentMenuInteraction({show:(d,m)=>events.push(['show',d,m]),hide:(d,restore)=>events.push(['hide',d,restore]),focus:d=>events.push(['focus',d])},port);
 function advance(ms){const target=time+ms;while(true){const next=[...jobs].filter(([,x])=>x.at<=target).sort((a,b)=>a[1].at-b[1].at)[0];if(!next)break;const [id,job]=next;jobs.delete(id);time=job.at;job.run()}time=target}
 return {controller,events,advance,jobs};
}
test('desktop mouse/fine pointer opens after intent, not on brief traversal',()=>{
 const {controller:c,events,advance}=harness();
 c.enterTrigger('Women',true);advance(HOVER_OPEN_MS-1);assert.equal(c.current,null);c.leaveTrigger(true);advance(500);assert.deepEqual(events,[]);
 c.enterTrigger('Women',true);advance(HOVER_OPEN_MS);assert.equal(c.current,'Women');assert.deepEqual(events,[['show','Women','hover']]);
});
test('gap tolerance transfers from trigger to panel without collapsing or stealing focus',()=>{
 const {controller:c,events,advance}=harness();
 c.enterTrigger('Men',true);advance(HOVER_OPEN_MS);c.leaveTrigger(true);advance(HOVER_CLOSE_MS-1);c.enterPanel(true);advance(1000);
 assert.equal(c.current,'Men');assert.deepEqual(events,[['show','Men','hover']]);
 c.leavePanel(true);advance(HOVER_CLOSE_MS-1);assert.equal(c.current,'Men');advance(1);assert.deepEqual(events.at(-1),['hide','Men',false]);
});
test('rapid transfers cancel stale open/close callbacks; last intent wins',()=>{
 const {controller:c,events,advance}=harness();
 c.enterTrigger('Women',true);advance(HOVER_OPEN_MS-1);c.leaveTrigger(true);c.enterTrigger('Men',true);advance(HOVER_OPEN_MS);assert.equal(c.current,'Men');
 c.leaveTrigger(true);c.enterTrigger('Kids',true);advance(HOVER_OPEN_MS-1);c.leaveTrigger(true);c.enterPanel(true);advance(1000);
 assert.deepEqual(events,[['show','Men','hover']]);assert.equal(c.current,'Men');
 c.leavePanel(true);c.enterTrigger('Sport',true);advance(HOVER_OPEN_MS);assert.equal(c.current,'Sport');assert.deepEqual(events.at(-1),['show','Sport','hover']);
});
test('touch/coarse/mobile or drag never creates hover-open jobs',()=>{
 assert(fineDepartmentHover('mouse',0,true,true));assert(fineDepartmentHover('pen',0,true,true));
 for(const args of [['touch',0,true,true],['mouse',0,false,true],['mouse',0,true,false],['mouse',1,true,true]])assert(!fineDepartmentHover(...args));
 const {controller:c,events,advance}=harness();c.enterTrigger('Women',false);advance(1000);assert.deepEqual(events,[]);
 c.toggle('Women');assert.deepEqual(events,[['show','Women','explicit'],['focus','Women']]);c.toggle('Women');assert.deepEqual(events.at(-1),['hide','Women',true]);
});
test('explicit keyboard or tap pins focus; outside close, Escape, and new explicit department remain deterministic',()=>{
 const {controller:c,events,advance}=harness();
 c.enterTrigger('Women',true);advance(HOVER_OPEN_MS);c.openExplicit('Women');
 assert.deepEqual(events.at(-1),['focus','Women']);assert.equal(c.mode,'explicit');
 c.leaveTrigger(true);c.enterTrigger('Men',true);advance(2000);assert.equal(c.current,'Women');
 c.openExplicit('Men');assert.equal(c.current,'Men');assert.deepEqual(events.slice(-2),[['show','Men','explicit'],['focus','Men']]);
 c.close(true);assert.deepEqual(events.at(-1),['hide','Men',true]);
 c.openExplicit('Kids');c.close(false);assert.deepEqual(events.at(-1),['hide','Kids',false]);
});
test('focus moving into hover panel keeps it open; closing or unmount cancels all pending work',()=>{
 const {controller:c,events,advance,jobs}=harness();c.enterTrigger('Women',true);advance(HOVER_OPEN_MS);
 c.leaveTrigger(true);c.focusPanel();advance(1000);assert.equal(c.current,'Women');assert.equal(c.mode,'explicit');
 c.close(false);c.enterTrigger('Men',true);c.close(false);advance(1000);assert.equal(c.current,null);
 c.enterTrigger('Kids',true);c.dispose();advance(1000);assert.equal(jobs.size,0);assert.equal(c.current,null);
 assert.deepEqual(events,[['show','Women','hover'],['hide','Women',false]]);
});
test('header uses actual pointer/tap/keyboard wiring, native department hrefs, focus restoration, and mutual exclusion',async()=>{
 const source=await fs.readFile(new URL('../app/components/store-header.tsx',import.meta.url),'utf8');
 assert.match(source,/\(any-hover:hover\) and \(any-pointer:fine\)/);
 assert.match(source,/onPointerEnter=\{e=>interaction.enterTrigger\(d,pointerAllowed\(e\)\)\}/);
 assert.match(source,/onPointerLeave=\{e=>interaction.leaveTrigger\(pointerAllowed\(e,true\)\)\}/);
 assert.match(source,/onPointerEnter=\{e=>interaction.enterPanel/);
 assert.match(source,/onFocusCapture=\{\(\)=>interaction.focusPanel\(\)\}/);
 assert.match(source,/className="retail-department-mobile-trigger"[^\n]*aria-expanded/);
 assert.match(source,/href=\{browseURL\(context,d\)\}/);
 assert.match(source,/activateDepartment\(d,e.currentTarget,true\)/);
 assert.match(source,/prior\.element\.isConnected/);
 assert.match(source,/if\(e.key==='Escape'&&!e.defaultPrevented&&!isImeKey/);
 assert.match(source,/onChange=\{e=>\{interaction.close\(false\)/);
 assert.match(source,/menuOpen:!!menu/);
 assert.match(source,/new browse clears search and detail filters/i);
 assert.match(source,/aria-modal':true/);
});

test('latest department load ignores stale results, aborts pending requests, and reports only current errors',async()=>{
 let current='Women|active',events=[],pending=[];
 const start=key=>loadDepartmentLatest(signal=>new Promise((resolve,reject)=>pending.push({key,signal,resolve,reject})),()=>current===key,data=>events.push(['loaded',data]),()=>events.push(['error',key]));
 const settle=()=>new Promise(resolve=>setImmediate(resolve));
 const closeA=start(current);await settle();assert.equal(pending.length,1);
 current='Men|archive';const closeB=start(current);await settle();
 // Even in transition before cleanup, obsolete A resolving cannot update B.
 pending[0].resolve('old A');await settle();assert.deepEqual(events,[]);closeA();assert(pending[0].signal.aborted);
 pending[1].resolve('new B');await settle();assert.deepEqual(events,[['loaded','new B']]);closeB();
 current='Kids|active';const closeC=start(current);await settle();closeC();pending[2].reject(Error('stale failure'));await settle();assert.equal(events.length,1);
 current='Sport|pictured';const closeD=start(current);await settle();pending[3].reject(Error('current failure'));await settle();assert.deepEqual(events.at(-1),['error','Sport|pictured']);closeD();
});

test('static counts fall back only on a current non-abort asset or identity failure',async()=>{
 const controller=new AbortController(),signal=controller.signal,valid=x=>x==='right';let preferred=0,worker=0;
 const good=async s=>{assert.equal(s,signal);preferred++;return 'right'};
 const fallback=async s=>{assert.equal(s,signal);worker++;return 'right'};
 assert.equal(await navigationWithFallback(signal,good,fallback,valid),'right');assert.equal(worker,0);
 assert.equal(await navigationWithFallback(signal,async()=>{throw Error('bad asset')},fallback,valid),'right');
 assert.equal(await navigationWithFallback(signal,async()=> 'wrong scope',fallback,valid),'right');assert.equal(worker,2);
 await assert.rejects(navigationWithFallback(signal,async()=>{throw new DOMException('Canceled','AbortError')},fallback,valid),{name:'AbortError'});assert.equal(worker,2);
 await assert.rejects(navigationWithFallback(signal,async()=>{controller.abort();throw Error('fetch canceled')},fallback,valid));assert.equal(worker,2);
 assert.equal(preferred,1);
});
