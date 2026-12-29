/** Required before any private release: embedded photo packs are generated,
 * excluded from Git, and must be recovered from authorized private backups. */
import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
const root=process.argv[2]??'dist/client';
const allowlist=JSON.parse(await fs.readFile('worker/photo-packs.generated.json','utf8'));
if(allowlist.schemaVersion!==1||allowlist.allowUploads!==false)throw Error('Invalid production photo allowlist');
const expected=allowlist.embeddedPacks??{};
const location=path.join(root,'_hm','embedded');
const found=(await fs.readdir(location)).filter(n=>n.endsWith('.bin'));
if(found.length!==Object.keys(expected).length)throw Error('Embedded photo bundle count differs from the release allowlist');
let total=0;
for(const [hash,size] of Object.entries(expected)){
 if(!/^[a-f0-9]{64}$/.test(hash)||size<=0||size>96*1024)throw Error('Invalid photo bundle specification');
 const bytes=await fs.readFile(path.join(location,hash+'.bin'));
 if(bytes.length!==size||createHash('sha256').update(bytes).digest('hex')!==hash)throw Error('Photo bundle failed its exact content hash: '+hash.slice(0,12));
 total+=bytes.length;
}
console.log(JSON.stringify({root,embeddedBundles:found.length,embeddedBytes:total,r2Bundles:Object.keys(allowlist.packs).length,uploadsDisabled:!allowlist.allowUploads}));
