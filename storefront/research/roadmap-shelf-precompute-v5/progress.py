"""Read verifier-only progress / create a resumable partial checkpoint ZIP without reading incomplete files."""
import argparse,json,zipfile,os,time
from pathlib import Path
from collections import defaultdict
import precompute as P
def main():
 p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--zip',type=Path);p.add_argument('--approval-file',type=Path);a=p.parse_args()
 plan=P.read(a.out/'plan.json');pin=P.h(P.canonical(plan))
 cps=[cp for c in plan['chunks'] if (cp:=P.check_chunk(a.out,plan,c,pin)) is not None]
 scope=defaultdict(lambda:{'rows':0,'returned':0,'nonempty':0})
 for c in cps:
  for name,counts in c['scopeCounts'].items():
   for k,v in counts.items():scope[name][k]+=v
 report={'adapter':plan['adapter'],'planSHA256':pin,'validChunks':len(cps),'totalChunks':len(plan['chunks']),'verifiedRows':sum(c['rows'] for c in cps),'plannedRows':plan['rows'],'scopeCounts':dict(scope),'plannedScopes':plan['scopeRows'],'verifiedCompressedShardBytes':sum(f['bytes'] for c in cps for f in c['files']),'meanWorkerChunkSeconds':sum(c['elapsedSeconds'] for c in cps)/max(1,len(cps)),'complete':len(cps)==len(plan['chunks'])}
 print(json.dumps(report,indent=2))
 if a.zip:
  a.zip.parent.mkdir(parents=True,exist_ok=True);tmp=a.zip.with_suffix('.zip.tmp')
  with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as z:
   z.write(a.out/'plan.json','plan.json')
   for c in cps:
    cp=a.out/'checkpoints'/f'chunk-{c["chunk"]:04d}.json';z.write(cp,'checkpoints/'+cp.name)
    for f in c['files']:
     data=P.shard_path(a.out,plan,f['shard']).read_bytes()
     assert len(data)==f['bytes'] and P.h(data)==f['sha256'];z.writestr('shards/'+f['name'],data)
   if a.approval_file:z.write(a.approval_file,'approval.json')
   z.writestr('checkpoint-summary.json',json.dumps(report,indent=2))
   for name in ['precompute.py','adapters.py','progress.py']:z.write(Path(__file__).parent/name,'orchestrator/'+name)
   for source in P.A.adapter_sources(plan['adapter']):z.write(source,'research-sources/'+str(source.relative_to(P.A.ROOT)))
   z.writestr('RESTORE.txt','Extract files into separate staging output, preserve source/ranker code exactly as pinned in plan. Resume with same adapter/mode/chunk-shards and approval artifact. Do not publish partial bundle. Shards are article ordinals only.\n')
  os.replace(tmp,a.zip)
  print('zip',a.zip,a.zip.stat().st_size,P.h(a.zip.read_bytes()))
if __name__=='__main__':main()
