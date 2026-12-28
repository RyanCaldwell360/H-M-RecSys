import unittest
from candidate_titles import candidate_article,candidate_family

def article(aid='0000000001',desc='',root='fresh_bottoms',product_type='Trousers',facets=None,name='Source pack 2 SKU name'):
    return {'id':aid,'name':name,'productCode':aid[:7],'description':desc,'path':[root],'type':product_type,'facets':facets or []}

class CandidateTests(unittest.TestCase):
    def test_literal_noun_and_no_unsupported_raw_title_claim(self):
        a=article(desc='Jeans with pockets and zip fly.',name='2 PACK PREMIUM Silk Bootcut')
        x=candidate_article(a)
        self.assertEqual(x.title,'Jeans')
        self.assertEqual(x.components[0].text,'Jeans')
    def test_short_is_not_shorts(self):
        a=article(desc='Short skirt with side pockets.',product_type='Skirt')
        self.assertEqual(candidate_article(a).title,'Skirt')
    def test_secondary_fabric_is_not_primary_noun(self):
        a=article(desc='Jacket in soft sweatshirt fabric with a hood.',root='fresh_tops',product_type='Hoodie')
        self.assertEqual(candidate_article(a).status,'abstain')
    def test_no_secondary_noun(self):
        a=article(desc='Item with a printed dress on the front.',root='fresh_dresses_one_pieces',product_type='Dress')
        self.assertIsNone(candidate_article(a).title)
    def test_family_requires_every_variant_support_for_modifier(self):
        a=article(desc='Jeans with a high waist.',facets=[{'dimension':'rise','value':'high','evidence':'high waist'}])
        b=article(aid='0000000002',desc='Jeans with a low waist.',facets=[{'dimension':'rise','value':'low','evidence':'low waist'}])
        both=candidate_family([a,b],a['id'])
        self.assertEqual(both['title'],'Jeans')
        self.assertEqual([v['title'] for v in both['variants']],['High-waisted jeans','Low-rise jeans'])
    def test_family_disagreement_abstains(self):
        a=article(desc='Jeans with pockets.')
        b=article(aid='0000000002',desc='Trousers in cotton weave.')
        self.assertEqual(candidate_family([a,b],a['id'])['status'],'abstain')
    def test_modifier_requires_exact_source_evidence(self):
        a=article(desc='Jeans in cotton fabric.',facets=[{'dimension':'rise','value':'high','evidence':'high waist'},
           {'dimension':'material','value':'silk','evidence':'silk'}])
        self.assertEqual(candidate_article(a).title,'Jeans')
    def test_set_component_material_not_shared(self):
        a=article(desc='Pyjamas with a long-sleeved top in cotton jersey and flannel bottoms.',root='fresh_sleepwear',product_type='Pyjama set',facets=[{'dimension':'fabric','value':'jersey','evidence':'jersey'}])
        self.assertEqual(candidate_article(a).title,'Pyjamas')
    def test_long_sleeved_literal(self):
        a=article(desc='Long-sleeved dress in textured jersey.',root='fresh_dresses_one_pieces',product_type='Dress',
           facets=[{'dimension':'sleeve_length','value':'long','evidence':'Long-sleeved'}])
        self.assertEqual(candidate_article(a).title,'Long-sleeve dress')
    def test_unsupported_root_abstains(self):
        self.assertIsNone(candidate_article(article(desc='Unknown item.',root='')).title)
if __name__=='__main__':unittest.main()
