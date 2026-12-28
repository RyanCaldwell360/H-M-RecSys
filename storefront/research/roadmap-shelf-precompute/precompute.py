"""Private checkpointed exact-article shelf generation. No deploy, full execution gated.
Pilot mode only frozen source tasks; deterministic ordinal-shard plan, atomic writes and resume checks.
"""
import argparse,sys,os,json,gzip,hashlib,shutil,time,fcntl,multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor,as_completed
from pathlib import Path
from collections import defaultdict,Counter
import adapters as A
HERE=Path(__file__).resolve().parent
SCHEMA=1;SHARD=64
CTX=None;IDS=None;PLAN=None;OUT=None
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def atomic(path,b):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(path.name+'.tmp.'+str(os.getpid()))
 with tmp.open('wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 os.replace(tmp,path)
 fd=os.open(path.parent,os.O_RDONLY)
 try:os.fsync(fd)
 finally:os.close(fd)
def read(path):return json.loads(path.read_bytes())
def digest(paths,base):
 return h(canonical([(str(p.relative_to(base)),h(p.read_bytes()),p.stat().st_size) for p in sorted(paths)]))
def resource_check(workers):
 if not 1<=workers<=4:raise ValueError('1–4 workers only; prefer 2 initially')
 mem=next(int(l.split()[1])*1024 for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:'))
 disk=shutil.disk_usage(HERE).free
 if mem<3*1024**3 or disk<2*1024**3:raise RuntimeError('insufficient headroom: require >=3 GiB available memory and >=2 GiB disk')
def fingerprint(name):
 source=[A.SRC/'ids.json.gz',A.SRC/'meta.json.gz',*A.SRC.glob('products-*.json.gz')]
 return {'sourceDigest':digest(source,A.ROOT),'idOrderSHA256':h((A.SRC/'ids.json.gz').read_bytes()),'algorithmDigest':digest([*A.adapter_sources(name),HERE/'adapters.py',HERE/'precompute.py'],A.ROOT)}
def load_base():
 loader=A.import_at('orchestrator_source_loader',A.ROOT/'similarity-pilot/pilot.py')
 p=loader.load(A.SRC);ids=A.source_ids();assert len(ids)==105542 and set(ids)==set(p);return p,ids
def build_plan(name,mode,pilot_limit,chunk_shards,p,ids,fp):
 meta=A.describe(name);ordmap={a:i for i,a in enumerate(ids)};shards=defaultdict(set)
 if mode=='pilot':
  # deterministic balanced prefix in each scope, from the already-frozen task file only.
  frozen=A.frozen_tasks(name);scopes=meta['scopes'];count=pilot_limit//len(scopes)
  tasks=[(a,s) for s in scopes for a,t in frozen if t==s][:0]
  for s in scopes:tasks.extend([(a,t) for a,t in frozen if t==s][:count+(pilot_limit%len(scopes) if s==scopes[0] else 0)])
 else:
  active=meta['scopes'][1]
  eligible=A.eligible_full_ids(name,p)
  tasks=[(a,scope) for a in ids if a in eligible for scope in meta['scopes'] if scope=='archive' or p[a].get('recentPurchaseCount',0)>0]
  if name=='m5-v6-exact-top3':
   assert len(eligible)==60539 and sum(p[a].get('recentPurchaseCount',0)>0 for a in eligible)==17026
 for a,s in tasks:
  i=ordmap[a];assert s in meta['scopes'] and (s=='archive' or p[a].get('recentPurchaseCount',0)>0)
  shards[i//SHARD].add((s,i))
 sorted_shards=sorted(shards);chunks=[]
 for start in range(0,len(sorted_shards),chunk_shards):
  shard_list=sorted_shards[start:start+chunk_shards];records=[{'shard':i,'keys':[[s,n] for s,n in sorted(shards[i])]} for i in shard_list]
  chunks.append({'id':len(chunks),'shards':records,'rows':sum(len(r['keys']) for r in records)})
 return {'schemaVersion':SCHEMA,'adapter':name,'mode':mode,'publicationStatus':'research staging; no deployment','catalogArticles':len(ids),'catalogFamilies':len({A.fam(x) for x in p.values()}),'shelfSize':SHARD,'idOrderCanonicalSHA256':h(json.dumps(ids,separators=(',',':'),ensure_ascii=False).encode()),**fp,**meta,'rows':sum(c['rows'] for c in chunks),'scopeRows':dict(Counter(s for a,s in tasks)),'chunks':chunks,'chunkShards':chunk_shards}
def approve_full(plan,path):
 if plan.get('adapter')=='m5-v6-grouped':raise RuntimeError('bounded V6 full precompute forbidden: not exact audited top3')
 if not path:raise RuntimeError('full execution blocked: independent clearance artifact required')
 x=read(path)
 expected={k:plan[k] for k in ('adapter','sourceDigest','idOrderSHA256','algorithmDigest','ranker','provider')}
 if x.get('approved') is not True or any(x.get(k)!=v for k,v in expected.items()) or not x.get('independentReviewReference') or not x.get('approvalReference'):
  raise RuntimeError('approval does not match exact frozen source/ranker/provider digest and independent review')
 return h(path.read_bytes())
def checkpoint_path(out,c):return out/'checkpoints'/f'chunk-{c["id"]:04d}.json'
def shard_path(out,plan,n):return out/'shards'/f'{plan["prefix"]}-{n}.json.gz'
def expected_keys(spec):return {f'{s}:{i}' for s,i in spec['keys']}
def check_chunk(out,plan,chunk,planhash):
 try:
  cp=read(checkpoint_path(out,chunk))
  if cp['schemaVersion']!=SCHEMA or cp['planSHA256']!=planhash or cp['chunk']!=chunk['id'] or cp['rows']!=chunk['rows']:return None
  table={x['shard']:x for x in cp['files']}
  if len(table)!=len(cp['files']) or set(table)!={r['shard'] for r in chunk['shards']}:return None
  returned=0;nonempty=0;scope_counts=defaultdict(lambda:{'rows':0,'returned':0,'nonempty':0})
  for spec in chunk['shards']:
   n=spec['shard'];f=shard_path(out,plan,n);b=f.read_bytes();rec=table[n]
   if len(b)!=rec['bytes'] or h(b)!=rec['sha256']:return None
   obj=json.loads(gzip.decompress(b))
   if set(obj)!=expected_keys(spec) or h(canonical(sorted(obj)))!=rec['keysSHA256'] or h(canonical(obj))!=rec['canonicalSHA256']:return None
   for key,vals in obj.items():
    s,i=key.split(':');idx=int(i)
    if s not in plan['scopes'] or idx//SHARD!=n or not isinstance(vals,list) or len(vals)>plan['limit'] or len(set(vals))!=len(vals) or any(type(v) is not int or v<0 or v>=plan['catalogArticles'] or v==idx for v in vals):return None
    returned+=len(vals);nonempty+=bool(vals)
    scope_counts[s]['rows']+=1;scope_counts[s]['returned']+=len(vals);scope_counts[s]['nonempty']+=bool(vals)
  if returned!=cp['returned'] or nonempty!=cp['nonempty'] or dict(scope_counts)!=cp['scopeCounts']:return None
  return cp
 except (FileNotFoundError,KeyError,ValueError,TypeError,OSError,EOFError):return None
def worker(chunk):
 t=time.perf_counter();files=[];returned=0;nonempty=0;comp=[];scope_counts=defaultdict(lambda:{'rows':0,'returned':0,'nonempty':0})
 for spec in chunk['shards']:
  out={}
  for s,i in spec['keys']:
   a=IDS[i];recs=CTX.rank(a,s);CTX.validate(a,s,recs);ords=[ORD[r] for r in recs]
   if len(ords)>PLAN['limit'] or len(set(ords))!=len(ords) or i in ords:raise ValueError('invalid ordinal list')
   out[f'{s}:{i}']=ords;returned+=len(ords);nonempty+=bool(ords)
   scope_counts[s]['rows']+=1;scope_counts[s]['returned']+=len(ords);scope_counts[s]['nonempty']+=bool(ords)
   if PLAN['mode']=='pilot':
    ref=CTX.compare(a,s,recs)
    CTX.validate(a,s,ref)
    if (PLAN['module']=='style-with' or PLAN['adapter']=='m5-v6-exact-top3') and recs!=ref:raise RuntimeError('exact grouped/exhaustive replay differs')
    comp.append({'scope':s,'ordinal':i,'returned':len(recs),'reference':len(ref),'exact_overlap':len(set(recs)&set(ref)),'exact_match':recs==ref})
  b=gzip.compress(canonical(out),compresslevel=6,mtime=0);dest=shard_path(OUT,PLAN,spec['shard']);atomic(dest,b)
  files.append({'shard':spec['shard'],'name':dest.name,'bytes':len(b),'sha256':h(b),'canonicalSHA256':h(canonical(out)),'keysSHA256':h(canonical(sorted(out)))})
 cp={'schemaVersion':SCHEMA,'planSHA256':PLANHASH,'chunk':chunk['id'],'rows':chunk['rows'],'returned':returned,'nonempty':nonempty,'scopeCounts':dict(scope_counts),'files':files,'engineeringComparison':comp,'elapsedSeconds':time.perf_counter()-t}
 atomic(checkpoint_path(OUT,chunk),canonical(cp))
 if check_chunk(OUT,PLAN,chunk,PLANHASH) is None:raise RuntimeError('post-write checkpoint validation failed')
 return cp
def finalize(out,plan,planhash,cps,approval_sha):
 if len(cps)!=len(plan['chunks']):raise RuntimeError('cannot finalize partial plan')
 file_entries=sorted((f for c in cps for f in c['files']),key=lambda f:f['shard'])
 if len({f['shard'] for f in file_entries})!=len(file_entries):raise RuntimeError('duplicate shard ownership')
 manifest={k:plan[k] for k in ['schemaVersion','module','ranker','provider','catalogArticles','catalogFamilies','idOrderSHA256','idOrderCanonicalSHA256','sourceDigest','algorithmDigest','shelfSize','scopes','limit','scopeRows','mode','publicationStatus']}
 scope_counts=defaultdict(lambda:{'rows':0,'returned':0,'nonempty':0})
 for c in cps:
  for scope,counts in c['scopeCounts'].items():
   for k,v in counts.items():scope_counts[scope][k]+=v
 if {s:x['rows'] for s,x in scope_counts.items()}!=plan['scopeRows']:raise RuntimeError('per-scope row count mismatch')
 manifest.update({'scopeCounts':dict(scope_counts),'planSHA256':planhash,'computedRows':sum(c['rows'] for c in cps),'returnedArticles':sum(c['returned'] for c in cps),'nonemptyRows':sum(c['nonempty'] for c in cps),'shards':file_entries,'compressedShardBytes':sum(f['bytes'] for f in file_entries),'missingRow':'uncomputed; hide','emptyRow':'computed abstention; hide','complete':True,'approvalSHA256':approval_sha,'publishable':False,'validation':'staging only, all checkpoint and SHA/size checks passed'})
 if manifest['computedRows']!=plan['rows']:raise RuntimeError('row count mismatch')
 atomic(out/'manifest.json.gz',gzip.compress(canonical(manifest),mtime=0))
 comps=[r for c in cps for r in c['engineeringComparison']]
 summary={'complete':True,'rows':manifest['computedRows'],'nonempty':manifest['nonemptyRows'],'returned':manifest['returnedArticles'],'compressedShardBytes':manifest['compressedShardBytes'],'chunks':len(cps),'scopeCounts':dict(scope_counts),'engineeringComparison':{'tasks':len(comps),'reference':sum(r['reference'] for r in comps),'exactOverlap':sum(r['exact_overlap'] for r in comps),'exactSlates':sum(r['exact_match'] for r in comps)},'publishable':False}
 atomic(out/'summary.json',canonical(summary));print(json.dumps(summary,indent=2))
def main():
 global CTX,IDS,PLAN,OUT,ORD,PLANHASH
 parser=argparse.ArgumentParser()
 parser.add_argument('--adapter',choices=['m5-v6-grouped','m5-v6-exact-top3','m6-v4-exact'],required=True);parser.add_argument('--out',type=Path,required=True)
 parser.add_argument('--mode',choices=['pilot','full'],default='pilot');parser.add_argument('--pilot-limit',type=int,default=12);parser.add_argument('--chunk-shards',type=int,default=16);parser.add_argument('--workers',type=int,default=2)
 parser.add_argument('--approval-file',type=Path);parser.add_argument('--plan-only',action='store_true');parser.add_argument('--verify-only',action='store_true');parser.add_argument('--stop-after-chunks',type=int)
 args=parser.parse_args();OUT=args.out.resolve();OUT.mkdir(parents=True,exist_ok=True)
 if not 2<=args.pilot_limit<=40 or not 1<=args.chunk_shards<=64:raise ValueError('pilot 2–40 rows; chunk 1–64 shards')
 resource_check(args.workers)
 # Independent output directories prevent task/version collisions. An advisory lock serializes root runs.
 with (OUT/'run.lock').open('a') as lock:
  fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  fp=fingerprint(args.adapter);p,IDS=load_base()
  PLAN=build_plan(args.adapter,args.mode,args.pilot_limit,args.chunk_shards,p,IDS,fp);PLANHASH=h(canonical(PLAN))
  ORD={a:i for i,a in enumerate(IDS)}
  if (OUT/'plan.json').exists():
   if h(canonical(read(OUT/'plan.json')))!=PLANHASH:raise RuntimeError('plan mismatch: never reuse output for different version/source/scope/chunk selection')
  else:atomic(OUT/'plan.json',canonical(PLAN))
  print('plan',PLANHASH,'rows',PLAN['rows'],'chunks',len(PLAN['chunks']),flush=True)
  if args.plan_only:return
  approval_sha=approve_full(PLAN,args.approval_file) if args.mode=='full' else None
  completed={c['id']:cp for c in PLAN['chunks'] if (cp:=check_chunk(OUT,PLAN,c,PLANHASH)) is not None}
  if len(completed)==len(PLAN['chunks']):
   finalize(OUT,PLAN,PLANHASH,list(completed.values()),approval_sha);return
  # A stale previously complete manifest must disappear if any shard is damaged.
  for name in ['manifest.json.gz','summary.json']:
   if (OUT/name).exists():(OUT/name).unlink()
  if args.verify_only:raise RuntimeError(f'partial or corrupt: {len(completed)}/{len(PLAN["chunks"])} valid checkpoints')
  pending=[c for c in PLAN['chunks'] if c['id'] not in completed];print('resume',len(completed),'pending',len(pending),flush=True)
  if args.stop_after_chunks is not None:
   if args.stop_after_chunks<1:raise ValueError('stop-after-chunks must be positive')
   pending=pending[:args.stop_after_chunks]
  # Prepare shared read-only source indexes once, then fork; no repeated full-catalog copy per worker.
  CTX=A.M5(p,IDS,exact=args.adapter=='m5-v6-exact-top3') if args.adapter.startswith('m5-') else A.M6(p,IDS)
  resource_check(args.workers)
  with ProcessPoolExecutor(max_workers=min(args.workers,len(pending)),mp_context=mp.get_context('fork')) as pool:
   futures={pool.submit(worker,c):c['id'] for c in pending}
   for f in as_completed(futures):
    cp=f.result();completed[cp['chunk']]=cp;print('checkpoint',cp['chunk'],'rows',cp['rows'],'done',len(completed),'/',len(PLAN['chunks']),flush=True)
  # Reload and validate all files, not merely in-memory worker summaries.
  cps=[check_chunk(OUT,PLAN,c,PLANHASH) for c in PLAN['chunks']]
  if all(cp is not None for cp in cps):finalize(OUT,PLAN,PLANHASH,cps,approval_sha)
  else:print('partial checkpointed; resume with same command and remove --stop-after-chunks',flush=True)
if __name__=='__main__':main()
