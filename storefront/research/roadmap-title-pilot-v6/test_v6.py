import unittest
from candidate_v6 import family,simple_raw_style
def a(name='Sofia',desc='Long-sleeved shirt in cotton.',typ='Shirt',id='0123456001'):
 return {'id':id,'original_name':name,'description':desc,'type':typ,'department':'Women'}
class T(unittest.TestCase):
 def f(self,*xs):return family(list(xs),xs[0]['id'])
 def test_specific(self):
  r=self.f(a());self.assertEqual(r['primary_descriptor']['text'],'Long-sleeve shirt');self.assertEqual(r['variants'][0]['raw_style'],'Sofia')
 def test_plural(self):self.assertEqual(self.f(a('Sofia','Long-sleeved bodysuits in cotton.', 'Bodysuit'))['status'],'abstain')
 def test_pack(self):self.assertEqual(self.f(a('Sofia 2p'))['status'],'abstain')
 def test_compound(self):self.assertEqual(self.f(a(desc='Long-sleeved shirt in cotton with a detachable bow tie.'))['status'],'abstain')
 def test_price(self):self.assertEqual(self.f(a('Sofia 19.99:-'))['status'],'abstain')
 def test_type_only(self):self.assertEqual(self.f(a('Sofia','Shirt in cotton.'))['status'],'abstain')
 def test_clear_sleeve(self):
  self.assertTrue(simple_raw_style('Sofia LS shirt','Shirt'))
  r=self.f(a('Sofia LS shirt'));self.assertEqual(r['status'],'proposed');self.assertIsNone(r['primary_descriptor']);self.assertEqual(r['variants'][0]['expanded_style'],'Sofia Long-sleeve shirt')
 def test_opaque_code(self):self.assertFalse(simple_raw_style('BOAZ LS TP','Top'))
 def test_price_code(self):self.assertFalse(simple_raw_style('Nasa LS Tee 19.99:-','T-shirt'))
 def test_type_conflict(self):self.assertEqual(self.f(a(),a(typ='Top',id='0123456002'))['status'],'abstain')
 def test_preserve_uncertain_raw(self):self.assertEqual(self.f(a('Sofia SS'))['variants'][0]['raw_style'],'Sofia SS')
if __name__=='__main__':unittest.main()
