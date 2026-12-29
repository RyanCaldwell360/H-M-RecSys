/** Compact source-proven disjoint masks. Reject stale/malformed index rather
 * than silently treating unknown values as contradictions. */
const values=['long','short','sleeveless','three_quarter'];
const toHex=bytes=>Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
const digest=async b=>toHex(new Uint8Array(await crypto.subtle.digest('SHA-256',b)));
export function createVerifiedSleeveGuard(load,ids,expectedDigest){
 let pending;
 const read=async()=>{
  const [raw,all]=await Promise.all([load('verified-sleeves.bin'),ids()]);
  const a=new Uint8Array(raw),v=new DataView(a.buffer,a.byteOffset,a.byteLength),magic=new TextDecoder().decode(a.slice(0,8));
  if(a.length<48||magic!=='HMSLEEVE')throw Error('sleeve index magic');
  const n=v.getUint32(8,true),w=v.getUint32(12,true);
  if(n!==all.length||w!==Math.ceil(n/32)||a.length!==48+4*4*w)throw Error('sleeve index dimensions');
  if(await digest(a)!==expectedDigest||await digest(new TextEncoder().encode(JSON.stringify(all)))!==toHex(a.slice(16,48)))throw Error('sleeve index version');
  const words=new Uint32Array(a.buffer,a.byteOffset+48,4*w);
  for(let j=0;j<w;j++){let acc=0;for(let i=0;i<4;i++){const x=words[i*w+j];if(acc&x)throw Error('ambiguous sleeve data');acc|=x;}}
  return {all,words,w};
 };
 return async function eligible(rank,wanted){
  const ix=values.indexOf(wanted);
  if(ix<0||!Array.isArray(rank)||rank.length>10||rank.some(id=>!/^\d{10}$/.test(id)))throw Error('invalid sleeve guard request');
  const {all,words,w}=await (pending??=(read().catch(e=>{pending=undefined;throw e})));
  return rank.filter(id=>{const i=all.indexOf(id);if(i<0)throw Error('unknown article');let allKnown=false,requested=false;for(let k=0;k<4;k++){const yes=!!(words[k*w+(i>>>5)]&(1<<(i&31)));allKnown ||=yes;if(k===ix)requested=yes;}return !allKnown||requested;});
 }
}
