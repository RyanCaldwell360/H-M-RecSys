import fs from 'node:fs/promises';import {gunzipSync} from 'node:zlib';import {prepare,parse,match} from './candidate.mjs';import {suggestions,exactArticleFilter} from './suggestions.mjs';
const idx='../v12-baseline/public/data/shop-bits',products=[];
for(const f of (await fs.readdir(idx)).filter(f=>/^products-.*\.json\.gz$/.test(f)))products.push(...JSON.parse(gunzipSync(await fs.readFile(idx+'/'+f))).map(prepare));
const active=products.filter(p=>p.recentPurchaseCount);
const prefixes=['men','mens ','black h','swim','linen ','pad','women ','kids ','grey ','white b','high wa','crossb','nonexist'];
const rows=prefixes.map(prefix=>({prefix,values:suggestions(active,prefix)}));
for(const r of rows)for(const v of r.values){
 const parsed=parse(v.query),matches=active.filter(p=>match(p,parsed)!==null);
 v.exact= new Set(matches.map(p=>p.productCode??p.id)).size===v.count&&v.count>0&&matches.some(p=>p.id===v.articleId);
}
const traps=JSON.parse(await fs.readFile('../baseline/cross-variant-traps.json')).map(t=>{const members=active.filter(p=>p.productCode===t.family),filters={colour:t.colour,[t.field]:t.value};return {family:t.family,pass:!members.some(p=>exactArticleFilter(p,filters)),isolatedMatches:members.some(p=>exactArticleFilter(p,{colour:t.colour}))&&members.some(p=>exactArticleFilter(p,{[t.field]:t.value}))}});
await fs.writeFile('suggestion-results.json',JSON.stringify({rows,traps},null,2));
console.log(JSON.stringify({suggestions:rows.map(r=>({prefix:r.prefix,values:r.values.map(v=>[v.query,v.count,v.exact])})),trapPass:traps.filter(t=>t.pass&&t.isolatedMatches).length},null,2));
