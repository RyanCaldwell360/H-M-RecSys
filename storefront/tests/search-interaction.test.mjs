import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {suggestionsVisible,nextSuggestion,isImeKey,suggestionStatusText,suggestionContextLabel,optionScrollOffset} from '../app/components/search-interaction.ts';
test('popup stays closed when composing, dismissed, unfocused, a department menu is open, or input too short',()=>{
 const base={focused:true,dismissed:null,draft:'red',menuOpen:false,composing:false,status:'ready'};
 assert(suggestionsVisible(base));
 for(const changes of [{focused:false},{dismissed:'red'},{menuOpen:true},{composing:true},{draft:'r'},{status:'idle'}])assert(!suggestionsVisible({...base,...changes}));
 for(const status of ['loading','empty','error'])assert(suggestionsVisible({...base,status}));
});
test('keyboard wraps from first and last and never activates absent options',()=>{
 assert.equal(nextSuggestion(-1,6,'ArrowDown'),0);assert.equal(nextSuggestion(-1,6,'ArrowUp'),5);
 assert.equal(nextSuggestion(5,6,'ArrowDown'),0);assert.equal(nextSuggestion(0,6,'ArrowUp'),5);
 assert.equal(nextSuggestion(-1,0,'ArrowDown'),-1);assert.equal(nextSuggestion(3,6,'ArrowUp'),2);
});
test('only clipped options request scrolling, confined to popover',()=>{
 let box={top:100,bottom:240};assert.equal(optionScrollOffset(box,{top:110,bottom:160}),0);
 assert.equal(optionScrollOffset(box,{top:210,bottom:260}),20);
 assert.equal(optionScrollOffset(box,{top:75,bottom:125}),-25);
});
test('IME composition does not route normal ArrowDown, Enter or Escape handlers',()=>{
 assert(isImeKey(true,{}));assert(isImeKey(false,{isComposing:true}));assert(isImeKey(false,{keyCode:229}));assert(!isImeKey(false,{keyCode:13,isComposing:false}));
});
test('no match and network errors are distinct polite states with manual submit recovery',()=>{
 assert.notEqual(suggestionStatusText('empty',0),suggestionStatusText('error',0));
 for(const state of ['empty','error'])assert.match(suggestionStatusText(state,0),/still submit/);
 assert.equal(suggestionStatusText('ready',1),'1 suggestion available.');
 assert.equal(suggestionStatusText('ready',6),'6 suggestions available.');
});
test('counts describe exact scope, including multidepartment and historical collection',()=>{
 assert.equal(suggestionContextLabel(['Women','Men'],'archive'),'Matching products: Women, Men · full historical catalog.');
 assert.equal(suggestionContextLabel([],'pictured'),'Matching products: photo collection.');
 assert.match(suggestionContextLabel(['Sport'],'active'),/Sport.*recent purchase assortment/);
});
test('rendering wires state helpers, a single polite status, controlled overlap, and visible explanation',()=>{
 const source=fs.readFileSync(new URL('../app/components/store-header.tsx',import.meta.url),'utf8');
 assert.match(source,/onCompositionStart/);assert.match(source,/onCompositionEnd/);
 assert.match(source,/if\(composingRef.current\|\|imeSubmit.current\)/);
 assert.match(source,/isImeKey\(composingRef.current,e.nativeEvent\)/);
 assert.match(source,/box.scrollTop\+=optionScrollOffset/);
 assert.match(source,/suggestionsVisible\(\{focused:searchFocused.*menuOpen:!!menu/);
 assert.match(source,/role="status" aria-live="polite"/);
 assert.match(source,/retail-suggestion-note.*A new search clears current category and detail filters/);
});
