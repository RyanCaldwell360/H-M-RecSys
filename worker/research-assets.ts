/** Preserve exact research download URLs while storing source payloads gzip-compressed.
 * No catalog/photo routes, auth policy or user data changed. */
const types:Record<string,string>={
 '/data/agentic-study-5000.csv':'text/csv; charset=utf-8',
 '/data/agentic-pilot.csv':'text/csv; charset=utf-8',
 '/data/agentic-study-5000-items.json':'application/json; charset=utf-8',
 '/data/agentic-study-5000-trace.json':'application/json; charset=utf-8',
 '/data/taxonomy-comparison.json':'application/json; charset=utf-8',
 '/data/agentic-pilot-trace.json':'application/json; charset=utf-8'
};
const cap=4*1024*1024;
async function limited(body:ReadableStream<Uint8Array>){
 const reader=body.getReader(),chunks:Uint8Array[]=[];let size=0;
 try{for(;;){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>cap){await reader.cancel();throw Error('research asset exceeds limit')}chunks.push(value)}}finally{reader.releaseLock()}
 const bytes=new Uint8Array(size);let i=0;for(const chunk of chunks){bytes.set(chunk,i);i+=chunk.byteLength}return bytes;
}
export async function researchAssetsRoute(request:Request,env:{ASSETS?:Fetcher}):Promise<Response|null>{
 const url=new URL(request.url),type=types[url.pathname];if(!type||!Object.hasOwn(types,url.pathname))return null;
 if(!['GET','HEAD'].includes(request.method))return new Response(null,{status:405,headers:{Allow:'GET, HEAD'}});
 try{
  if(!env.ASSETS)throw Error('asset storage unavailable');
  const res=await env.ASSETS.fetch(new Request(new URL(url.pathname+'.gz',url.origin)));
  if(!res.ok||!res.body)throw Error('asset unavailable');
  let bytes=await limited(res.body);
  if(bytes[0]===31&&bytes[1]===139)bytes=await limited(new Response(bytes).body!.pipeThrough(new DecompressionStream('gzip')));
  return new Response(request.method==='HEAD'?null:bytes,{headers:{'Content-Type':type,'Content-Length':String(bytes.byteLength),'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'}});
 }catch{return new Response(null,{status:503,headers:{'Cache-Control':'private, no-store'}})}
}
