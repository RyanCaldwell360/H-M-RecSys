import unittest
import rules as r
def row(root,desc,child=None,name='',color='Blue'):
 return dict(id='1000000001',productCode='1000000',name=name,description=desc,department='Women',colourFamily=color,path=[root,child or root+'_basic'])
class Rules(unittest.TestCase):
 def test_occasion(self):
  x=row(r.D,'Tulle wedding dress with a fitted bodice.')
  self.assertEqual(r.seed_guard(x,r.profile(x)),'specialist_event')
 def test_attachment(self):
  x=row(r.A,'Leather belt.','fresh_accessories_belts')
  self.assertTrue(r.seed_guard(x,r.profile(x)))
 def test_role(self):
  x=row(r.T,'Fine mesh fabric. Wear with a shirt.')
  self.assertEqual(r.seed_guard(x,r.profile(x)),'source_role_not_explicit')
 def test_basic_pair(self):
  a,b=row(r.T,'Cotton blouse.'),row(r.B,'Trousers in woven fabric.')
  self.assertEqual(r.evidence(r.profile(a),r.profile(b))[1],'literal_complementary_garment_roles')
 def test_weak_shoe(self):
  a,b=row(r.T,'Cotton blouse.'),row(r.S,'Leather shoes.')
  self.assertTrue(r.pair_guard(a,b,r.profile(a),r.profile(b)))
 def test_shared_style(self):
  a,b=row(r.T,'Denim shirt.'),row(r.B,'Denim jeans.')
  self.assertEqual(r.evidence(r.profile(a),r.profile(b))[1],'shared_literal_style_proxy')
 def test_technical(self):
  a,b=row(r.T,'Sports top.'),row(r.S,'Platform trainers.')
  self.assertTrue(r.pair_guard(a,b,r.profile(a),r.profile(b)))
 def test_color(self):
  a=row(r.T,'Cotton blouse.',color='Blue')
  b=row(r.B,'Trousers.',color='White');c=row(r.B,'Trousers.',color='Orange')
  self.assertEqual(r.palette(r.profile(a),r.profile(b))[0],r.palette(r.profile(a),r.profile(c))[0])
 def test_cap(self):
  a,b,c=[r.profile(row(r.T,'Cotton blouse.',color=x)) for x in ('Blue','White','Orange')]
  self.assertTrue(r.slate_guard(a,[b,c],a))
if __name__=='__main__':unittest.main()
