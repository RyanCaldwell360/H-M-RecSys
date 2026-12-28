import rules as r
import unittest
def row(root,text,child=None,name='',color='Blue'):
 return dict(id='1000000001',productCode='1000000',name=name,description=text,department='Women',colourFamily=color,path=[root,child or root+'_basic'])
class Tests(unittest.TestCase):
 def test_event(self):
  x=row(r.D,'Bridal gown in tulle.')
  self.assertTrue(r.seed_guard(x,r.profile(x)))
 def test_ordinary_bag(self):
  x=row(r.G,'Shoulder bag in woven fabric.','fresh_bags_cases_handbags')
  y=row(r.D,'Dress in cotton.')
  self.assertIsNone(r.candidate_guard(x,r.profile(x)))
  self.assertEqual(r.evidence(r.profile(x),r.profile(y))[1],'literal_ordinary_bag_role')
 def test_special_bag(self):
  x=row(r.G,'Backpack for laptop.','fresh_bags_cases_backpacks')
  self.assertTrue(r.seed_guard(x,r.profile(x)))
 def test_core_role(self):
  x=row(r.D,'Dress in cotton.');y=row(r.S,'Hi-tops in canvas.')
  self.assertEqual(r.evidence(r.profile(x),r.profile(y))[1],'literal_closed_footwear_role')
 def test_thermal(self):
  x=row(r.J,'Faux fur coat.');y=row(r.B,'Shorts in viscose.')
  self.assertTrue(r.pair_guard(x,y,r.profile(x),r.profile(y)))
 def test_belt(self):
  x=row(r.A,'Leather belt.','fresh_accessories_belts')
  self.assertTrue(r.seed_guard(x,r.profile(x)))
 def test_no_weak_shoe_top(self):
  x=row(r.T,'Cotton top.');y=row(r.S,'Canvas boots.')
  self.assertTrue(r.pair_guard(x,y,r.profile(x),r.profile(y)))
 def test_formal(self):
  x=row(r.D,'Cocktail dress in satin.');y=row(r.S,'Canvas hi-tops.')
  self.assertTrue(r.pair_guard(x,y,r.profile(x),r.profile(y)))
if __name__=='__main__':unittest.main()
