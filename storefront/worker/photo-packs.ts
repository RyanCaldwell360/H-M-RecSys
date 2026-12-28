/** Owner-private catalog photos, content-addressed R2 bundles. */
type Allowlist={schemaVersion:number;allowUploads:boolean;packs:Record<string,number>;embeddedPacks?:Record<string,number>};
type PhotoEnv={BUCKET?:R2Bucket;ASSETS?:Fetcher};
const MAGIC='HMIMG1!!', HEADER=90, MAX_IMAGE=1048576, MAX_BUNDLE=4194304;
const decoder=new TextDecoder('ascii');
const baseHeaders={'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff','Cross-Origin-Resource-Policy':'same-origin'};
const error=(status:number)=>new Response(null,{status,headers:baseHeaders});
const hex=(bytes:ArrayBuffer)=>Array.from(new Uint8Array(bytes),x=>x.toString(16).padStart(2,'0')).join('');
const sha=async(bytes:ArrayBuffer)=>hex(await crypto.subtle.digest('SHA-256',bytes));
async function boundedBody(request:Request|Response, expected:number){
 if(!request.body)return null;
 const raw=request.headers.get('Content-Length');
 if(raw!==null&&(!/^\d+$/.test(raw)||Number(raw)!==expected))return null;
 const data=new Uint8Array(expected),reader=request.body.getReader();let offset=0;
 try {while(true){const {value,done}=await reader.read();if(done)break;if(offset+value.byteLength>expected){await reader.cancel();return null}data.set(value,offset);offset+=value.byteLength}}
 finally{reader.releaseLock()}
 return offset===expected?data.buffer:null;
}
function packHeaders(hash:string,size:number){
 return {...baseHeaders,'X-HM-Pack-SHA256':hash,'X-HM-Pack-Bytes':String(size)};
}
/**
 * Sites dispatch MUST be owner-private; identity-and-secrets.md explicitly
 * permits shared private service endpoints via native Site access boundary.
 * Native service tokens are consumed by dispatch, not handled in this Worker.
 * No generic upload, external URL, object listing, arbitrary key, range, delete,
 * overwrite of valid content, or direct bucket access is exposed.
 */
export async function photoPackRoute(request:Request,env:PhotoEnv,allowlist:Allowlist):Promise<Response|null>{
 const path=new URL(request.url).pathname;
 if(!path.startsWith('/_hm/photo/')&&!path.startsWith('/_hm/photo-pack/'))return null;
 const method=request.method,bucket=env.BUCKET;
 if(allowlist.schemaVersion!==1)return error(503);
 const packMatch=/^\/_hm\/photo-pack\/([a-f0-9]{64})$/.exec(path);
 if(packMatch){
  const hash=packMatch[1],expected=Object.hasOwn(allowlist.packs,hash)?allowlist.packs[hash]:undefined;
  if(!expected||!Number.isSafeInteger(expected)||expected>MAX_BUNDLE||expected<HEADER)return error(404);
  const key='hm-photo/v1/'+hash;
  if(method!=='HEAD'&&method!=='PUT')return error(405);
  if(method==='PUT'&&!allowlist.allowUploads)return error(405);
  if(!bucket)return error(503);
  const old=await bucket.head(key);
  const valid=old?.size===expected&&old?.customMetadata?.sha256===hash;
  if(method==='HEAD')return valid?new Response(null,{status:200,headers:packHeaders(hash,expected)}):error(404);
  if(old&&!valid)return error(409); // Never overwrite an inconsistent existing object.
  if(request.headers.get('Content-Type')!=='application/octet-stream')return error(415);
  const data=await boundedBody(request,expected);
  if(!data||await sha(data)!==hash)return error(400);
  if(valid)return new Response(null,{status:204,headers:packHeaders(hash,expected)});
  await bucket.put(key,data,{httpMetadata:{contentType:'application/octet-stream'},customMetadata:{sha256:hash}});
  const written=await bucket.head(key);
  if(written?.size!==expected||written?.customMetadata?.sha256!==hash)return error(502);
  return new Response(null,{status:201,headers:packHeaders(hash,expected)});
 }
 const match=/^\/_hm\/photo\/([a-f0-9]{64})\/(0|[1-9][0-9]{0,6})\/([1-9][0-9]{0,6})\/([0-9]{10})\.webp$/.exec(path);
 if(!match)return error(404);
 if(method!=='GET'&&method!=='HEAD')return error(405);
 const [,hash,offsetRaw,lengthRaw,article]=match,offset=Number(offsetRaw),length=Number(lengthRaw);
 const embedded=!!allowlist.embeddedPacks&&Object.hasOwn(allowlist.embeddedPacks,hash);
 const size=embedded?allowlist.embeddedPacks![hash]:Object.hasOwn(allowlist.packs,hash)?allowlist.packs[hash]:undefined;
 if(!size||size>(embedded?96*1024:MAX_BUNDLE)||length>MAX_IMAGE||offset+HEADER+length>size)return error(404);
 let record:ArrayBuffer;
 if(embedded){
  if(!env.ASSETS)return error(503);
  // The static asset provider ignores Range; bound the entire object to 96KiB.
  const res=await env.ASSETS.fetch(new Request(new URL('/_hm/embedded/'+hash+'.bin',request.url)));
  if(!res.ok)return error(404);
  const bytes=await boundedBody(res,size);
  if(!bytes||await sha(bytes)!==hash)return error(404);
  record=bytes.slice(offset,offset+HEADER+length);
 }else{
  if(!bucket)return error(503);
  const ob=await bucket.get('hm-photo/v1/'+hash,{range:{offset,length:HEADER+length}});
  if(!ob||ob.size!==size||ob.customMetadata?.sha256!==hash)return error(404);
  record=await ob.arrayBuffer();
 }
 if(record.byteLength!==HEADER+length)return error(404);
 const recordHeader=decoder.decode(new Uint8Array(record,0,HEADER));
 const headerMatch=/^HMIMG1!!([0-9]{10})([0-9]{8})([a-f0-9]{64})$/.exec(recordHeader);
 if(!headerMatch||!recordHeader.startsWith(MAGIC)||headerMatch[1]!==article||Number(headerMatch[2])!==length)return error(404);
 const image=record.slice(HEADER),b=new Uint8Array(image);
 if(b.byteLength<20||decoder.decode(b.slice(0,4))!=='RIFF'||decoder.decode(b.slice(8,12))!=='WEBP'||await sha(image)!==headerMatch[3])return error(404);
 return new Response(method==='HEAD'?null:image,{status:200,headers:{'Content-Type':'image/webp','Content-Length':String(length),'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff','Cross-Origin-Resource-Policy':'same-origin','ETag':'"'+headerMatch[3]+'"'}});
}
