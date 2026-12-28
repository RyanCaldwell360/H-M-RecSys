"""Create separate validated release candidate files + durable full checkpoint ZIP. No deployment.
Run only once independent final receipt exists for the exact staging manifest.
"""
from pathlib import Path
import argparse,json,gzip,hashlib,shutil,zipfile,os
import precompute as P
def main():
 a=argparse.ArgumentParser();a.add_argument('--staging',type=Path,required=True);a.add_argument('--release',type=Path,required=True);a.add_argument('--approval',type=Path,required=True);a.add_argument('--receipt',type=Path,required=True);a.add_argument('--validator',type=Path,required=True);a.add_argument('--zip',type=Path,required=True);args=a.parse_args()
 plan=P.read(args.staging/'plan.json');pin=P.h(P.canonical(plan));mfile=args.staging/'manifest.json.gz';m=json.loads(gzip.decompress(mfile.read_bytes()));stagehash=P.h(mfile.read_bytes());receipt=P.read(args.receipt)
 assert m['mode']=='full' and m['complete'] is True and m['publishable'] is False and m['planSHA256']==pin
 assert m['approvalSHA256']==P.approve_full(plan,args.approval)
 assert receipt['manifestSHA256']==stagehash
 if plan['adapter']=='m5-v6-exact-top3':
  assert receipt['complete'] is True and receipt['fullRows']==m['computedRows']==77565 and receipt['integrityViolations']==0 and receipt['exactSampleRows']>0
  assert receipt['scopeRows']==m['scopeRows'] and receipt['shards']==len(m['shards']) and m['limit']==3
 elif plan['adapter']=='m6-v4-exact':
  assert receipt['independent_validation']=='passed' and receipt['expected_rows']==receipt['rows_checked']==m['computedRows']==61596
  assert receipt['algorithmSHA256']==m['algorithmDigest'] and receipt['sourceSHA256']==m['sourceDigest'] and receipt['shards_checked']==len(m['shards'])
  assert receipt['exact_sample_matches']==receipt['exhaustive_sample_rows']>0 and m['limit']==2
 else:raise ValueError('unapproved release adapter')
 cps=[P.check_chunk(args.staging,plan,c,pin) for c in plan['chunks']];assert all(c is not None for c in cps)
 files={f['shard']:f for c in cps for f in c['files']};assert files=={x['shard']:x for x in m['shards']}
 # Release metadata is distinct. Staging manifest remains immutable, and exact shard bytes copied independently.
 rel=dict(m);rel.update(publishable=True,publicationStatus='independently validated release candidate; not activated',stagingManifestSHA256=stagehash,validationReceiptSHA256=P.h(args.receipt.read_bytes()),validatorSHA256=P.h(args.validator.read_bytes()),validation='independent full-row source/scope/role/family/photo/guard validation and exact ranking sample passed; not human quality or live visual validation')
 args.release.mkdir(parents=True,exist_ok=True)
 for f in m['shards']:
  src=args.staging/'shards'/f['name'];b=src.read_bytes();assert len(b)==f['bytes'] and P.h(b)==f['sha256'] and P.h(gzip.decompress(b))==f['canonicalSHA256']
  P.atomic(args.release/'shards'/f['name'],b)
  assert P.h((args.release/'shards'/f['name']).read_bytes())==f['sha256']
 assert {f.name for f in (args.release/'shards').glob('*.json.gz')}=={f['name'] for f in m['shards']}
 P.atomic(args.release/'evidence/approval.json',args.approval.read_bytes());P.atomic(args.release/'evidence/independent-validation.json',args.receipt.read_bytes())
 P.atomic(args.release/'manifest.json.gz',gzip.compress(P.canonical(rel),mtime=0))
 assert P.h(mfile.read_bytes())==stagehash
 report={'releaseManifestSHA256':P.h((args.release/'manifest.json.gz').read_bytes()),'stagingManifestSHA256':stagehash,'approvalSHA256':m['approvalSHA256'],'validationReceiptSHA256':rel['validationReceiptSHA256'],'validatorSHA256':rel['validatorSHA256'],'shards':len(files),'scopeRows':m['scopeRows'],'nonempty':m['nonemptyRows'],'cards':m['returnedArticles'],'bytes':m['compressedShardBytes'],'publishable':True,'activated':False}
 P.atomic(args.release/'release-check.json',P.canonical(report))
 # Durable package includes full verified staging checkpoint + both manifest versions + validation and pinned code/reference.
 tmp=args.zip.with_suffix('.zip.tmp')
 with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for name in ['plan.json','manifest.json.gz','summary.json']:z.write(args.staging/name,'staging/'+name)
  for c in cps:
   cp=args.staging/'checkpoints'/f'chunk-{c["chunk"]:04d}.json';z.write(cp,'staging/checkpoints/'+cp.name)
   for f in c['files']:z.write(args.staging/'shards'/f['name'],'staging/shards/'+f['name'])
  z.write(args.release/'manifest.json.gz','release/manifest.json.gz')
  z.write(args.release/'release-check.json','release/release-check.json')
  z.write(args.approval,'evidence/approval.json');z.write(args.receipt,'evidence/independent-validation.json');z.write(args.validator,'evidence/validator.py')
  for file in ['precompute.py','adapters.py','progress.py','release_copy.py','README.md']:z.write(Path(__file__).parent/file,'orchestrator/'+file)
  for source in P.A.adapter_sources(plan['adapter']):z.write(source,'research-sources/'+str(source.relative_to(P.A.ROOT)))
  z.writestr('RESTORE.txt','Restore exact source snapshot and pinned orchestrator/ranker at original relative paths. Staging shards and release shards identical bytes; release manifest may be activated only by parent-approved integrated app build. This ZIP is not deployment.\n')
 os.replace(tmp,args.zip);report['zipBytes']=args.zip.stat().st_size;report['zipSHA256']=P.h(args.zip.read_bytes());print(json.dumps(report,indent=2))
if __name__=='__main__':main()
