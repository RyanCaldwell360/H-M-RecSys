"""Synthetic safety tests of frozen V3 candidate, no evaluation cohort edits."""
import unittest
from candidate_v3 import candidate_family
def a(desc='Ankle-length trousers in woven fabric.',typ='Trousers',raw='Woodbird',aid='0123456001',department='Women',appearance='Solid'):
 return {'description':desc,'type':typ,'original_name':raw,'name':raw,'id':aid,'department':department,'appearance':appearance}
class Guard(unittest.TestCase):
 def result(self,*items):return candidate_family(list(items),items[0]['id'])
 def test_close(self):
  r=self.result(a());self.assertEqual(r['title'],'Ankle-length trousers');self.assertEqual(r['variants'][0]['original_name'],'Woodbird');self.assertEqual(r['variants'][0]['evidence'][0]['text'],'Ankle-length')
 def test_pack(self):self.assertEqual(self.result(a(raw='Woodbird 2pk'))['status'],'abstain')
 def test_type_conflict(self):self.assertEqual(self.result(a(),a(typ='Leggings/Tights',aid='0123456002'))['reason'],'source_type_conflict')
 def test_primary_noun(self):self.assertEqual(self.result(a(desc='T-shirt in jersey with short sleeves.',typ='Dress'))['status'],'abstain')
 def test_unsupported_sport(self):self.assertEqual(self.result(a(department='Sport'))['status'],'abstain')
 def test_swim(self):self.assertEqual(self.result(a(desc='Pool shoes with a strap.',typ='Other shoe'))['status'],'abstain')
 def test_set(self):self.assertEqual(self.result(a(desc='Set with matching ankle-length trousers.'))['status'],'abstain')
 def test_raw_subtype(self):self.assertEqual(self.result(a(raw='Woodbird cargo trousers'))['status'],'abstain')
 def test_raw_colour(self):self.assertEqual(self.result(a(raw='Woodbird red'))['status'],'abstain')
 def test_secondary_body(self):self.assertEqual(self.result(a(desc='Trousers with a satin lining.'))['status'],'abstain')
 def test_pattern_not_added(self):
  r=self.result(a(desc='Short dress in patterned jersey.',typ='Dress',raw='Jane dress',appearance='Solid'),a(desc='Short dress in patterned jersey.',typ='Dress',raw='Jane dress',appearance='All over pattern',aid='0123456002'))
  self.assertTrue(r['status']=='proposed' and 'pattern' not in r['title'].lower())
 def test_evidence_and_grammar(self):
  d='Long-sleeved dress in soft cotton jersey.'
  r=self.result(a(desc=d,typ='Dress',raw='Jane dress'))
  self.assertEqual(r['title'],'Long-sleeve jersey dress')
  for e in r['variants'][0]['evidence']:self.assertEqual(d[e['start']:e['end']],e['text'])
if __name__=='__main__':unittest.main()
