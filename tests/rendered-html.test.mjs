import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";
import test from "node:test";

const root = new URL("../", import.meta.url);

async function render(path="/") {
  const workerUrl = new URL("../dist/server/index.js", import.meta.url);
  workerUrl.searchParams.set("test", `${process.pid}-${Date.now()}`);
  const { default: worker } = await import(workerUrl.href);
  return worker.fetch(
    new Request("https://hm-for-you.test"+path, { headers: { accept: "text/html" } }),
    { ASSETS: { fetch: async () => new Response("Not found", { status: 404 }) } },
    { waitUntil() {}, passThroughOnException() {} },
  );
}

test("server-renders the finished personalized storefront", async () => {
  const response = await render();
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /^text\/html\b/i);
  const html = await response.text();
  assert.match(html, /H&amp;M For You/);
  assert.match(html, /Find your next/);
  assert.match(html, /Your daily edit/);
  assert.match(html, /Shop all/);
  assert.doesNotMatch(html, /codex-preview|Your site is taking shape|react-loading-skeleton/);
});

test("ships the real sample catalog and social metadata", async () => {
  const [page, layout, catalog, productImages, packageJson] = await Promise.all([
    readFile(new URL("../app/page.tsx", import.meta.url), "utf8"),
    readFile(new URL("../app/layout.tsx", import.meta.url), "utf8"),
    readFile(new URL("../app/data/catalog.ts", import.meta.url), "utf8"),
    readdir(new URL("../public/products/", import.meta.url)),
    readFile(new URL("../package.json", import.meta.url), "utf8"),
  ]);
  assert.equal(productImages.filter((name) => name.endsWith(".jpg")).length, 20);
  assert.match(page, /rank\(profileId,mode\)/);
  assert.match(catalog, /Recent popularity|maximumPopularity/);
  assert.match(layout, /\/og\.webp/);
  assert.doesNotMatch(packageJson, /react-loading-skeleton/);
  assert.doesNotMatch(page, /_sites-preview|SkeletonPreview/);
  assert.ok(root);
});


test("renders the research pilot lab, independent of the 20-product storefront", async () => {
 const response=await render("/tag-lab");
 assert.equal(response.status,200);
 const html=await response.text();
 assert.match(html,/1,000/);
 assert.match(html,/How the vocabulary evolved/);
 assert.match(html,/Browse the sample/);
 assert.match(html,/agentic-pilot\.csv/);
});

test("renders separate 5,000-article fresh study while keeping original pilot", async () => {
 const a=await render("/tag-lab/5000");
 assert.equal(a.status,200);
 const html=await a.text();
 assert.match(html,/5,000/);
 assert.match(html,/blank vocabulary/);
 assert.match(html,/Iteration record/);
 assert.match(html,/Frozen hierarchy/);
 assert.match(html,/agentic-study-5000\.csv/);
 const b=await render("/tag-lab");assert.equal(b.status,200);
 assert.match(await b.text(),/5,000-item experiment/);
});

test('research lab exposes an interactive node-link hierarchy and links back to assignments', async () => {
 const response=await render('/tag-lab/5000/tree');assert.equal(response.status,200);
 const html=await response.text();
 assert.match(html,/Learned hierarchy/);assert.match(html,/Find a descriptor/);assert.match(html,/Expand all/);
 assert.match(html,/H&amp;M sample/);assert.match(html,/ht-edges/);assert.match(html,/data-tree-node="__catalog"/);
 assert.match(html,/19/);assert.match(html,/360/);assert.match(html,/Browse .*all.* articles/);
 const study=await render('/tag-lab/5000');assert.match(await study.text(),/\/tag-lab\/5000\/tree/);
});

test('customer shop route loads and storefront routes new search into it',async()=>{
 const response=await render('/shop');assert.equal(response.status,200);const html=await response.text();assert.match(html,/Find your style/);assert.match(html,/Search products/);assert.match(html,/Historical fashion catalog/);
 const home=await render('/');const text=await home.text();assert.match(text,/href="\/shop"/);assert.match(text,/Shop the catalog/);assert.match(text,/Explore the photo collection/);
});

test('canonical product route resolves on direct server navigation',async()=>{
 const response=await render('/product/0892823004?assortment=active');assert.equal(response.status,200);
 assert.match(response.headers.get("content-type")??"",/^text\/html\b/i);const html=await response.text();
 assert.match(html,/Loading (product|article)|Product details|Historical fashion catalog/i);
 const home=await render('/');assert.match(await home.text(),/href="\/product\/\d{10}\?assortment=pictured"/);
});

test("home server-render has unique family cards in each shelf and real Ohlsson entry", async () => {
 const response=await render("/");assert.equal(response.status,200);const html=await response.text();
 const bottom=html.match(/<section class="retail-section retail-photo-section"[^>]*>([\s\S]*?)<\/section>/)?.[1];
 const daily=html.match(/<section class="retail-section" id="for-you"[^>]*>([\s\S]*?)<\/section>/)?.[1];
 assert.ok(bottom);assert.ok(daily);
 const codes=s=>[...s.matchAll(/data-product-family="([0-9]+)"/g)].map(m=>m[1]);
 const b=codes(bottom),d=codes(daily);assert.equal(b.length,18);assert.equal(new Set(b).size,18);assert.equal(d.length,8);assert.equal(new Set(d).size,8);
 assert.equal(b.filter(x=>x==='0924243').length,1);assert.equal(b.filter(x=>x==='0915529').length,1);
 assert.match(bottom,/\/products\/0924243001\.jpg/);assert.match(bottom,/\/product\/0924243001\?assortment=pictured/);assert.match(bottom,/Preview Beige/);assert.match(bottom,/Preview Black/);assert.match(bottom,/Style: (?:<!-- -->)?Ohlsson/);
 assert.match(bottom,/\/shop\?assortment=pictured/);
});
