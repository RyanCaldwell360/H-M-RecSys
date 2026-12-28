// Keep the interaction policy independent of the worker's matching logic.
export type SuggestionStatus='idle'|'loading'|'ready'|'empty'|'error';
export function suggestionsVisible({focused,dismissed,draft,menuOpen,composing,status}:{focused:boolean;dismissed:string|null;draft:string;menuOpen:boolean;composing:boolean;status:SuggestionStatus}):boolean{
 return focused&&!menuOpen&&!composing&&dismissed!==draft&&draft.trim().length>=2&&status!=='idle';
}
export function nextSuggestion(active:number,count:number,direction:'ArrowDown'|'ArrowUp'):number{
 if(count<=0)return -1;
 return direction==='ArrowDown'?(active+1)%count:active<0?count-1:(active-1+count)%count;
}
export function isImeKey(composing:boolean,native:{isComposing?:boolean;keyCode?:number}):boolean{
 return composing||native.isComposing===true||native.keyCode===229;
}
export function suggestionStatusText(status:SuggestionStatus,count:number):string{
 return status==='loading'?'Finding matches…':status==='empty'?'No matching suggestions. You can still submit your search.':status==='error'?'Suggestions unavailable. You can still submit your search.':status==='ready'?count+' '+(count===1?'suggestion':'suggestions')+' available.':'';
}
export function suggestionContextLabel(departments:string[],assortment:string):string{
 const audience=departments.length?departments.join(', ')+' · ':'';
 const scope=assortment==='archive'?'full historical catalog':assortment==='pictured'?'photo collection':assortment==='observed'?'observed purchases':'recent purchase assortment';
 return 'Matching products: '+audience+scope+'.';
}

export function optionScrollOffset(container:{top:number;bottom:number},option:{top:number;bottom:number}):number{
 return option.top<container.top?option.top-container.top:option.bottom>container.bottom?option.bottom-container.bottom:0;
}
