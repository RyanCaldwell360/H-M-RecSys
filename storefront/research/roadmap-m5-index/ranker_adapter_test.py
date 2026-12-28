import unittest
from ranker_adapter import bounded_ranker
class Original:
    def candidates(self,aid,scope):return ['all variants']
    def rank(self,aid,scope,method,k=12):return [] if aid=='unsupported' else self.candidates(aid,scope)[:k]
class Index:
    def retrieve(self,aid,scope):return [aid+':'+scope],1
class Tests(unittest.TestCase):
    def test_original_gate_and_exact_inputs_preserved(self):
        original=Original();worker=bounded_ranker(original,Index())
        self.assertEqual(original.rank('red','active','vX'),['all variants'])
        self.assertEqual(worker.rank('red','active','vX'),['red:active'])
        self.assertEqual(worker.rank('blue','archive','vX'),['blue:archive'])
        self.assertEqual(worker.rank('unsupported','active','vX'),[])
if __name__=='__main__':unittest.main()
