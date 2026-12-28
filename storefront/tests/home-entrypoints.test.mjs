import assert from 'node:assert/strict';
import test from 'node:test';
import {readFile} from 'node:fs/promises';
async function render(path,authenticated=false){
 const {default:worker}=await import(new URL('../dist/server/index.js',import.meta.url));
 const headers={accept:'text/html'};
 // Synthetic headers only exercise our app routing. Hosting authentication
 // redirects occur upstream and are deliberately not claimed by this test.
 if(authenticated){headers['oai-authenticated-user-id']='test-owner';headers['oai-authenticated-user-email']='test@example.invalid'}
 return worker.fetch(new Request('https://hm-for-you.test'+path,{headers,redirect:'manual'}),{ASSETS:{fetch:async()=>new Response('Not found',{status:404})}},{waitUntil(){},passThroughOnException(){}});
}
test('bare site entry is the personalized home, not Shop All, regardless of synthetic auth headers',async()=>{
 for(const authenticated of [false,true]){
  const response=await render('/',authenticated);
  assert.equal(response.status,200);assert.equal(response.headers.get('location'),null);
  const html=await response.text();
  assert.match(html,/Find your next/);assert.match(html,/Shop by category/);
  assert.match(html,/<a[^>]*href="\/"[^>]*aria-label="H&amp;M For You home"/);
  assert.match(html,/<a[^>]*href="\/"[^>]*aria-current="page"[^>]*>Home<\/a>/);
  assert.match(html,/href="\/shop"[^>]*>Shop the catalog/);
  assert.doesNotMatch(html,/<h1[^>]*>Find your style/);
 }
});
test('specific browsing and article deep links remain separate destinations',async()=>{
 const shop=await render('/shop?department=Women&q=jeans&assortment=archive',true);
 assert.equal(shop.status,200);assert.equal(shop.headers.get('location'),null);
 const shopHtml=await shop.text();assert.match(shopHtml,/Find your style|Search products/);assert.doesNotMatch(shopHtml,/Find your next/);
 const detail=await render('/product/0892823004?assortment=active',true);
 assert.equal(detail.status,200);assert.equal(detail.headers.get('location'),null);
 assert.match(await detail.text(),/Loading (product|article)|Product details|Historical fashion catalog/i);
});
test('header logo and visible Home links, including footer, lead to bare root while shop remains explicit',async()=>{
 const source=await readFile(new URL('../app/components/store-header.tsx',import.meta.url),'utf8');
 assert.match(source,/<a href="\/" aria-label="H&M For You home"/);
 assert.match(source,/<a href="\/" aria-current=\{current==='home'/);
 assert.match(source,/<strong>Explore<\/strong><a href="\/">Home<\/a><a href="\/shop">Shop catalog<\/a>/);
});
