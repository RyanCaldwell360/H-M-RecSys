import {build} from 'esbuild';
import {mkdirSync} from 'node:fs';
mkdirSync('public/data/shop-bits',{recursive:true});
await build({entryPoints:['app/shop/search-worker.ts'],outfile:'public/data/shop-bits/worker.js',bundle:true,minify:true,format:'esm',target:'es2022',platform:'browser'});
