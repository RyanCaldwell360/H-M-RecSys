import unittest
from candidate_v4 import expand_raw,family,subtitle
def a(name='Jane LS',desc='Long-sleeved dress in jersey.',typ='Dress',id='0012345001'):
 return {'original_name':name,'description':desc,'type':typ,'id':id}
class Test(unittest.TestCase):
 def test_sleeve(self):
  x=expand_raw('Jane LS','Long-sleeved dress in jersey.','Dress');self.assertEqual(x['raw_style'],'Jane LS');self.assertEqual(x['expanded_style'],'Jane Long-sleeve');self.assertEqual(x['expansions'][0]['evidence']['text'],'Long-sleeved')
 def test_wrong_sleeve(self):self.assertEqual(expand_raw('Jane SS','Long-sleeved dress in jersey.','Dress')['expanded_style'],'Jane SS')
 def test_both_sleeves(self):self.assertFalse(expand_raw('Jane LS','Long sleeves on top and short sleeves on matching T-shirt.','Dress')['expansions'])
 def test_accessory_sleeve(self):self.assertFalse(expand_raw('Case LS','Case with long sleeves.','Bag')['expansions'])
 def test_count(self):self.assertEqual(expand_raw('Molly 3pk','Three pairs of socks in cotton.','Socks')['expanded_style'],'Molly 3-pair pack')
 def test_missing_count(self):self.assertFalse(expand_raw('Molly 3pk','Socks in cotton with three rows of ribbing.','Socks')['expansions'])
 def test_wrong_count(self):self.assertFalse(expand_raw('Molly 3pk','Two pairs of socks in cotton.','Socks')['expansions'])
 def test_piece_set(self):self.assertEqual(expand_raw('Molly 2P','Two-piece set with a shirt and shorts.','Garment Set')['expanded_style'],'Molly 2-piece')
 def test_set_pack_ambiguity(self):self.assertFalse(expand_raw('Molly 2pk','Two-piece set with a shirt and shorts.','Garment Set')['expansions'])
 def test_quantity_grams_not_item(self):self.assertFalse(expand_raw('Molly 2pk','Moisturising lip balm. 2 x 5 g.','Fine cosmetics')['expansions'])
 def test_type_conflict(self):
  x=family([a(),a(typ='Top',id='0012345002')],'0012345001');self.assertEqual(x['status'],'abstain');self.assertEqual(x['variants'][0]['raw_style'],'Jane LS');self.assertEqual(x['variants'][0]['expanded_style'],'Jane LS')
 def test_descriptor_and_style(self):
  x=family([a()],'0012345001');self.assertEqual(x['primary_descriptor']['text'],'Long-sleeve jersey dress');self.assertEqual(x['variants'][0]['raw_style'],'Jane LS')
 def test_subtype(self):
  self.assertEqual(subtitle('Brazilian briefs in microfibre.','Underwear bottom')['text'],'Brazilian briefs')
 def test_no_pattern_claim(self):
  d=subtitle('Short dress in patterned jersey.','Dress');self.assertNotIn('pattern',d['text'].lower())
 def test_wrong_primary(self):self.assertIsNone(subtitle('Glittery fancy dress mask with elastic strap.','Necklace'))
if __name__=='__main__':unittest.main()
