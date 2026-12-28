import unittest,tempfile,gzip,json
from pathlib import Path
import precompute as P
class Tests(unittest.TestCase):
 def test_full_gate_rejects_missing_wrong_and_review_absent(self):
  plan={k:'x' for k in ('adapter','sourceDigest','idOrderSHA256','algorithmDigest','ranker','provider')}
  with self.assertRaises(RuntimeError):P.approve_full(plan,None)
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'permit.json'
   f.write_text(json.dumps({**plan,'approved':True,'approvalReference':'fake'}))
   with self.assertRaises(RuntimeError):P.approve_full(plan,f)
   f.write_text(json.dumps({**plan,'approved':True,'approvalReference':'fake','independentReviewReference':'fake','ranker':'wrong'}))
   with self.assertRaises(RuntimeError):P.approve_full(plan,f)
 def test_checkpoint_corruption_detected(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d);plan={'prefix':'shelf','scopes':['archive','active'],'limit':12,'catalogArticles':100}
   chunk={'id':0,'rows':2,'shards':[{'shard':0,'keys':[['archive',0],['active',1]]}]}
   data={'archive:0':[2,3],'active:1':[]};b=gzip.compress(P.canonical(data),mtime=0)
   f=P.shard_path(out,plan,0);P.atomic(f,b)
   cp={'schemaVersion':1,'planSHA256':'pin','chunk':0,'rows':2,'returned':2,'nonempty':1,'scopeCounts':{'archive':{'rows':1,'returned':2,'nonempty':1},'active':{'rows':1,'returned':0,'nonempty':0}},'files':[{'shard':0,'bytes':len(b),'sha256':P.h(b),'canonicalSHA256':P.h(P.canonical(data)),'keysSHA256':P.h(P.canonical(sorted(data)))}]}
   P.atomic(P.checkpoint_path(out,chunk),P.canonical(cp));self.assertIsNotNone(P.check_chunk(out,plan,chunk,'pin'))
   self.assertIsNone(P.check_chunk(out,plan,chunk,'wrong-pin'))
   P.atomic(f,b+b'x');self.assertIsNone(P.check_chunk(out,plan,chunk,'pin'))
   P.atomic(f,b);self.assertIsNotNone(P.check_chunk(out,plan,chunk,'pin'))
 def test_incomplete_finalize_blocked(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(RuntimeError):P.finalize(Path(d),{'chunks':[1]},'z',[],None)
if __name__=='__main__':unittest.main()
