import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {validArticle,resolveScope,originURL,productURL,legacyProductURL,parseProductLocation,inScope,optionLabel,familyOptions,productDetails,decodeSaved,saveBrowseSnapshot,readBrowseSnapshot} from '../app/product/pdp-model.ts';
const root=new URL('../public/data/shop-bits/',import.meta.url);
const read=name=>JSON.parse(gunzipSync(readFileSync(new URL(name+'.json.gz',root))));
const ids=read('ids'),meta=read('meta');
const family=ids.map((id,i)=>({id,i})).filter(x=>x.id.startsWith('0892823')).map(({i})=>read('products-'+Math.floor(i/meta.shardSize))[i%meta.shardSize]);
const blue=family.find(x=>x.id==='0892823001'),beige=family.find(x=>x.id==='0892823002');
test('exact article URLs retain leading zero, scope and repeated origin parameters',()=>{
 const from='/shop?assortment=active&department=Baby&colour=Pink&colour=Red&q=tee';
 const u=new URL(productURL('0892823001','active',from),'https://example.com');
 assert.equal(u.pathname,'/product/0892823001');
 assert.deepEqual(parseProductLocation(u.pathname,u.search),{id:'0892823001',scope:'active',from});
 assert.equal(validArticle('892823001'),false);assert.throws(()=>productURL('bad','active'))
});
test('legacy URLs preserve exact origin and invalid item goes to explicit not found route',()=>{
 const u=new URL(legacyProductURL('?item=0892823002&assortment=active&department=Baby&colour=Pink&colour=Red',true),'https://example.com');
 assert.equal(u.pathname,'/product/0892823002');assert.equal(u.searchParams.get('from'),'/shop?assortment=active&department=Baby&colour=Pink&colour=Red');
 assert.match(legacyProductURL('?item=bogus',true),/^\/product\/invalid\?/);
 assert.equal(legacyProductURL('?q=shirt',true),null);
});
test('return targets are strictly local /shop; scope current vs historical sample normalized',()=>{
 for(const x of ['https://evil.com/shop','//evil.com/shop','/shop/../../foo','/shop-product','/shop\\..\\foo'])assert.equal(originURL(x),null);
 assert.equal(originURL('/shop?item=0892823002&saved=1'),'/shop?saved=1');
 assert.equal(resolveScope('observed',true),'active');assert.equal(resolveScope('observed',false),'observed');assert.equal(resolveScope(null,false),'archive');
});
test('family fixture exact scope and authentic option images',()=>{
 assert.equal(family.length,5);assert.equal(family.filter(x=>inScope(x,'active')).length,4);assert.equal(family.filter(x=>inScope(x,'archive')).length,5);assert.equal(family.filter(x=>inScope(x,'pictured')).length,5);
 assert.equal(inScope(beige,'active'),false);
 assert.ok(family.every(x=>x.image.endsWith('/'+x.id+'.webp')));
 assert.equal(familyOptions(blue,[...family,{...blue,id:'0000000001',productCode:'wrong'},blue]).length,5);
 assert.equal(optionLabel(blue,family),'Dark Blue · Stripe');
});
test('groups expose only literal supported values and omit empty fit groups or unknown evidence',()=>{
 const groups=productDetails({...blue,facets:[...blue.facets,{dimension:'fit',value:'regular',evidence:'not supplied'}]},meta.dimensions);
 const values=groups.flatMap(g=>g.rows.flatMap(r=>r.values)).join(' ');
 assert.match(values,/cotton/i);assert.match(values,/jersey/i);assert.match(values,/long/i);assert.doesNotMatch(values,/regular/i);
});
test('saved IDs and browse snapshot safe exact state',()=>{
 assert.deepEqual([...decodeSaved('["0892823001","0892823001","bad",2]')],['0892823001']);
 const map=new Map(),storage={setItem:(k,v)=>map.set(k,v),getItem:k=>map.get(k)};
 const s={url:'/shop?q=tee&assortment=active',limit:108,scrollY:2170,family:'0892823',article:'0892823001',timestamp:Date.now()};
 saveBrowseSnapshot(s,storage);assert.deepEqual(readBrowseSnapshot(s.url,storage),s);assert.equal(readBrowseSnapshot('/shop?q=dress',storage),null);
});
