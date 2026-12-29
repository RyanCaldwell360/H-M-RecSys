/** Offline Worker API compatibility adapter. No Node builtins, no live routing. */
import {inferSemanticIntent} from './intent.mjs';
const typed={'|i1':Int8Array,'|u1':Uint8Array,'<i4':Int32Array,'<u2':Uint16Array,'<f4':Float32Array};
const MAX_DECODED=16*1024*1024;
const allowAsset=name=>name==='manifest.json'||name==='vocabulary.json.gz'||name==='projection.bin.gz'||/^[0-9a-f]{16}\.(?:bin|json)\.gz$/.test(name);
// Asset transports may transparently decode .gz objects. Only decompress
// when the stream actually starts with gzip magic. Retain decoded-size cap
// and avoid buffering a second whole copy of the compressed payload.
export async function maybeGunzip(body){
 const source=body.getReader();const pref=[];let prefix=[];
 try{while(prefix.length<2){const {done,value}=await source.read();if(done)break;if(!value?.length)continue;pref.push(value);for(const b of value){prefix.push(b);if(prefix.length===2)break}}}
 catch(e){source.releaseLock();throw e}
 let ended=false;const release=()=>{if(!ended){ended=true;source.releaseLock()}};
 const replay=new ReadableStream({async pull(c){try{if(pref.length){c.enqueue(pref.shift());return}const {done,value}=await source.read();if(done){release();c.close()}else c.enqueue(value)}catch(e){release();c.error(e)}},async cancel(r){try{await source.cancel(r)}finally{release()}}});
 return prefix[0]===31&&prefix[1]===139?replay.pipeThrough(new DecompressionStream('gzip')):replay;
}
export async function readAsset(fetchAsset,name,gzip){
 if(!allowAsset(name))throw Error('unexpected asset name');
 const response=await fetchAsset(name);if(!response.ok||!response.body)throw Error('asset unavailable');
 const stream=gzip?await maybeGunzip(response.body):response.body;
 const reader=stream.getReader();let n=0,chunks=[];
 try{for(;;){const {done,value}=await reader.read();if(done)break;n+=value.byteLength;if(n>MAX_DECODED)throw Error('decoded asset exceeds cap');chunks.push(value)}}
 catch(e){await reader.cancel().catch(()=>{});throw e}finally{reader.releaseLock()}
 const bytes=new Uint8Array(n);let o=0;for(const part of chunks){bytes.set(part,o);o+=part.byteLength}return bytes;
}
const decoder=new TextDecoder('utf-8',{fatal:true});
const json=bytes=>JSON.parse(decoder.decode(bytes));
export function decodeBinary(bytes){
 if(bytes.byteLength<8)throw Error('invalid binary header');
 const len=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength).getUint32(0,true),start=Math.ceil((4+len)/8)*8;
 if(len<=0||start>bytes.byteLength)throw Error('invalid binary header');
 const h=json(bytes.subarray(4,4+len)),out={};const raw=bytes.subarray(start);
 for(const [k,v] of Object.entries(h)){
  const T=typed[v.dtype];if(!T||!Number.isSafeInteger(v.offset)||v.offset<0||!Number.isSafeInteger(v.size)||v.size<0||v.offset%T.BYTES_PER_ELEMENT||v.offset+v.size>raw.length||!Array.isArray(v.shape)||v.shape.some(x=>!Number.isSafeInteger(x)||x<0)||v.size!==v.shape.reduce((a,b)=>a*b,1)*T.BYTES_PER_ELEMENT)throw Error('bad binary field');
  out[k]=new T(raw.buffer,raw.byteOffset+v.offset,v.size/T.BYTES_PER_ELEMENT);
 }return out;
}
const wordTokens=q=>q.toLowerCase().match(/[\p{L}\p{N}_]{2,}/gu)??[];
export function wordNgrams(q){
 const w=wordTokens(q),n=[...w];for(let i=1;i<w.length;i++)n.push(w[i-1]+' '+w[i]);return n;
}
export function charNgrams(q){
 const out=[];for(const term of q.toLowerCase().trim().split(/\s+/u).filter(Boolean)){
  const w=Array.from(' '+term+' ');for(let n=3;n<=5;n++){
   // scikit char_wb emits single short padded term when shorter than n.
   if(w.length<=n){out.push(w.join(''));break;}
   for(let i=0;i<=w.length-n;i++)out.push(w.slice(i,i+n).join(''));
  }
 }return out;
}
function tfidf(tokens,vocab,idf,offset,weight){
 const counts=new Map();for(const t of tokens){if(!Object.hasOwn(vocab,t))continue;const i=vocab[t];counts.set(i,(counts.get(i)??0)+1);}
 let norm=0;const x=[];for(const [i,n] of counts){const z=(1+Math.log(n))*idf[i];norm+=z*z;x.push([i+offset,z]);}
 norm=Math.sqrt(norm);if(!norm)return[];
 return x.map(([i,v])=>[i,weight*v/norm]);
}
export function encodeQuery(q,v){
 const x=[...tfidf(wordNgrams(q),v.word,v.idf_word,0,.8),...tfidf(charNgrams(q),v.char,v.idf_char,v.n_word,.6)];
 let n=Math.hypot(...x.map(([,v])=>v));if(!n)return new Map();
 return new Map(x.map(([i,v])=>[i,v/n]));
}
function latent(q,projection){
 const out=new Float32Array(96);
 for(const [col,x] of q){const s=projection.s[col]*x;for(let j=0;j<96;j++)out[j]+=projection.q[col*96+j]*s;}
 const n=Math.hypot(...out);if(n)for(let j=0;j<96;j++)out[j]/=n;
 return out;
}
const filterOK=(p,f)=>Object.entries(f).every(([k,v])=>p[k==='colour'?'colourFamily':k]===v);
const family=p=>p.productCode||p.id;
function uniqueRank(scored,k=100){
 scored.sort((a,b)=>b.score-a.score||a.p.id.localeCompare(b.p.id));const seen=new Set(),out=[];
 for(const {p,score} of scored){if(score<=0)break;const f=family(p);if(!seen.has(f)){seen.add(f);out.push(p.id);}if(out.length===k)break;}
 return out;
}
function fusion(base,small,by,k=10){
 const score=new Map();
 for(const l of [base,small])for(let i=0;i<l.length;i++)score.set(l[i],(score.get(l[i])??0)+1/(61+i));
 const ranked=[...score].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));const seen=new Set(),out=[];
 for(const [a] of ranked){const p=by.get(a);if(!p)throw Error('unverified exact catalog row');const f=family(p);if(seen.has(f))continue;seen.add(f);out.push(a);if(out.length===k)break;}
 return out;
}
export class WorkerSemanticService {
 constructor(fetchAsset,{cacheBytes=16*1024*1024}={}){if(typeof fetchAsset!=='function'||!Number.isSafeInteger(cacheBytes)||cacheBytes<1)throw Error('invalid configuration');this.fetchAsset=fetchAsset;this.cacheBytes=cacheBytes;this.cache=new Map();this.residentBytes=0;this.common=null;this.pending=null;this.tail=Promise.resolve();}
 async initialize(){
  if(this.common)return this.common;if(this.pending)return this.pending;
  this.pending=(async()=>{const [manifestRaw,vocabRaw,projectionRaw]=await Promise.all([readAsset(this.fetchAsset,'manifest.json',false),readAsset(this.fetchAsset,'vocabulary.json.gz',true),readAsset(this.fetchAsset,'projection.bin.gz',true)]);const manifest=json(manifestRaw),vocab=json(vocabRaw),projection=decodeBinary(projectionRaw);if(projection.q.length!==projection.s.length*96)throw Error('projection mismatch');return this.common={manifest,vocab,projection};})();
  try{return await this.pending}finally{this.pending=null}
 }
 async loadType(type){
  // Serialize cold shard reads. Scoring is synchronous within a single request.
  const previous=this.tail;let release;this.tail=new Promise(resolve=>{release=resolve});await previous;
  try{if(this.cache.has(type)){const found=this.cache.get(type);this.cache.delete(type);this.cache.set(type,found);return found}
   const {manifest}=await this.initialize();const s=manifest.shards[type];if(!s)return null;
   const [raw,metaRaw]=await Promise.all([readAsset(this.fetchAsset,s.file,true),readAsset(this.fetchAsset,s.meta,true)]),d=decodeBinary(raw),meta=json(metaRaw);
   if(d.ordinal.length!==meta.length||d.ptr.length!==meta.length+1||d.latent.length!==meta.length*96||d.col.length!==d.lex.length||d.scales.length!==meta.length)throw Error('inconsistent index');
   const by=new Map(meta.map(p=>[p.id,p]));if(by.size!==meta.length)throw Error('duplicate exact article');const lengths=new Float32Array(meta.length);
   for(let i=0;i<meta.length;i++){let n=0;for(let j=0;j<96;j++){let v=d.latent[i*96+j];n+=v*v;}lengths[i]=Math.sqrt(n)}
   // Explicit conservative decoded-byte accounting; object overhead is not a measured heap cap.
   const bytes=raw.byteLength+3*metaRaw.byteLength+lengths.byteLength;const res={d,meta,by,lengths,bytes};
   while(this.cache.size&&this.residentBytes+bytes>this.cacheBytes){const k=this.cache.keys().next().value;this.residentBytes-=this.cache.get(k).bytes;this.cache.delete(k)}
   if(bytes<=this.cacheBytes){this.cache.set(type,res);this.residentBytes+=bytes;}return res;
  }finally{release()}
 }
 async search(query,explicit={},base=[],scope='active'){
  const fallback=reason=>({gate:false,rank:base,reason});
  if(scope!=='active'||typeof query!=='string'||!Array.isArray(base)||base.length>100||base.some(x=>typeof x!=='string')||!explicit||typeof explicit!=='object'||Array.isArray(explicit)||Object.entries(explicit).some(([k,v])=>!['department','colour'].includes(k)||typeof v!=='string'||!v))return fallback('unsupported_scope_or_filter');
  const intent=inferSemanticIntent(query,explicit);if(!intent.gate)return fallback(intent.reason);
  try{const common=await this.initialize();const f={...explicit,...intent.filters},type=intent.type;const shard=await this.loadType(type);if(!shard)return fallback('no_type_shard');const q=encodeQuery(query,common.vocab);if(!q.size)return fallback('no_features');const Q=latent(q,common.projection);const {d,meta,by,lengths}=shard,scored=[];
   for(let i=0;i<meta.length;i++){const p=meta[i];if(p.type!==type||!filterOK(p,f))continue;let lex=0,ls=0;for(let z=d.ptr[i];z<d.ptr[i+1];z++){const v=q.get(d.col[z]);if(v!==undefined)lex+=d.lex[z]*v/65535;}if(lengths[i])for(let j=0;j<96;j++)ls+=d.latent[i*96+j]*Q[j]/lengths[i];scored.push({p,score:.5*lex+.5*Math.max(0,ls)});}
   const small=uniqueRank(scored),safe=base.filter(a=>by.has(a)&&filterOK(by.get(a),f)&&by.get(a).type===type);return {gate:true,rank:fusion(safe,small,by),candidates:small,reason:intent.reason,type};
  }catch{return fallback('semantic_index_unavailable')}
 }
}
