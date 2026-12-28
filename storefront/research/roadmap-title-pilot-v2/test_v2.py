import unittest
from candidate_titles_v2 import candidate_article,candidate_family,json_family

def article(aid='0000000001',raw='Opaque 123',desc='Jeans with pockets.',root='fresh_bottoms',p_type='Trousers',facets=None):
    return {'id':aid,'productCode':aid[:7],'original_name':raw,'name':raw,'description':desc,'path':[root],'type':p_type,'facets':facets or []}
class GuardrailTests(unittest.TestCase):
    def test_opaque_to_clear_noun(self):
        x=candidate_article(article())
        self.assertEqual(x['title'],'Jeans')
        self.assertEqual(x['utility_proxy'],'opaque_name_to_explicit_noun')
    def test_explicit_quantity_source_name_preserved(self):
        for raw in ['4pk necklace','2-p tube scarf','3PACK basic tee','7p leggings','5 pack socks']:
            r=article(raw=raw);x=candidate_article(r)
            self.assertIsNone(x['title'],raw)
            self.assertEqual(x['reason'],'source_name_pack_marker_preserved')
            self.assertEqual(x['display_fallback'],raw)
    def test_piece_count_description_preserved(self):
        r=article(raw='Code A',desc='Lip balms with two flavours. 2x2.8 g.',root='fresh_personal_care',p_type='Fine cosmetics')
        x=candidate_article(r)
        self.assertIsNone(x['title'])
        self.assertEqual(x['reason'],'description_piece_or_pack_quantity_preserved')
    def test_countable_plural_remains_plural(self):
        r=article(raw='A17',desc='Necklaces in metal with pendants.',root='fresh_accessories',p_type='Necklace')
        self.assertEqual(candidate_article(r)['title'],'Necklaces')
    def test_component_specific_qualifier_abstention(self):
        r=article(raw='Model',desc='Leggings in jersey. Three printed pairs with flowers.',p_type='Leggings/Tights')
        self.assertIsNone(candidate_article(r)['title'])
    def test_existing_specific_noun_preserved(self):
        r=article(raw='Sofia blouse',desc='Blouse with buttons.',root='fresh_tops',p_type='Blouse')
        self.assertIsNone(candidate_article(r)['title'])
        self.assertEqual(candidate_article(r)['display_fallback'],'Sofia blouse')
    def test_raw_more_specific_attribute_guard(self):
        r=article(raw='Mermaid soft toy',desc='Soft toy with a removable costume.',root='fresh_toys',p_type='Soft Toys')
        x=candidate_article(r);self.assertIsNone(x['title'])
        self.assertIn('raw_specificity_loss',x['reason'])
    def test_identity_marker_preserved_not_invented(self):
        r=article(raw='NASA joggers',desc='Joggers in soft fabric.')
        x=candidate_article(r);self.assertIsNone(x['title'])
        self.assertEqual(x['reason'],'potential_identity_marker_preserved')
    def test_locale_sneakers_explicit(self):
        r=article(raw='Pedro 1',desc='Trainers in mesh with rubber soles.',root='fresh_shoes',p_type='Sneakers')
        self.assertEqual(candidate_article(r)['title'],'Sneakers')
    def test_waistcoat_not_gilet(self):
        r=article(raw='Charlie',desc='Waistcoat in woven fabric with buttons down the front.',root='fresh_jackets_coats',p_type='Tailored Waistcoat')
        x=candidate_article(r);self.assertIsNotNone(x['title'])
        self.assertNotIn('Gilet',x['title'])
        self.assertIn('vest',x['title'].lower())
    def test_set_composition_exact_two_items(self):
        r=article(raw='QXA',desc='Set with a top and trousers in jersey.',root='fresh_outfit_sets',p_type='Garment Set')
        self.assertEqual(candidate_article(r)['title'],'Top & trousers set')
        r2=article(raw='QXB',desc='Set with a top, dress and leggings.',root='fresh_outfit_sets',p_type='Garment Set')
        self.assertIsNone(candidate_article(r2)['title'])
    def test_family_does_not_erase_variant_specific_claim(self):
        a=article(raw='High-waist jeans',desc='Jeans with a high waist.',facets=[{'dimension':'rise','value':'high','evidence':'high waist'}])
        b=article(aid='0000000002',raw='Low-waist jeans',desc='Jeans with a low waist.',facets=[{'dimension':'rise','value':'low','evidence':'low waist'}])
        f=candidate_family([a,b],a['id'])
        self.assertEqual(f['proposed_title'],'Jeans')
        self.assertIsNone(f['title'])
        self.assertIn('variant_information_loss',f['reason'])
    def test_family_safe_modifier_only_common(self):
        a=article(raw='Model A',desc='Jeans with a high waist and wide legs.',facets=[{'dimension':'rise','value':'high','evidence':'high waist'},{'dimension':'leg_shape','value':'wide','evidence':'wide legs'}])
        b=article(aid='0000000002',raw='Model B',desc='Jeans with a high waist and straight legs.',facets=[{'dimension':'rise','value':'high','evidence':'high waist'},{'dimension':'leg_shape','value':'straight','evidence':'straight legs'}])
        f=json_family(candidate_family([a,b],a['id']))
        self.assertEqual(f['title'],'High-waisted jeans')
        self.assertEqual([v['title'] for v in f['variants']],['High-waisted wide-leg jeans','High-waisted straight-leg jeans'])
        locations={a['id']:a['description'],b['id']:b['description']}
        for v in f['variants']:
            for e in v['components']:
                self.assertEqual(locations[v['article_id']][e['start']:e['end']],e['text'])
    def test_primary_noun_disagreement_abstain(self):
        a=article(desc='Jeans with pockets.')
        b=article(aid='0000000002',desc='Trousers in cotton fabric.')
        f=candidate_family([a,b],a['id']);self.assertIsNone(f['title'])
        self.assertEqual(f['reason'],'variant_primary_noun_disagreement')
if __name__=='__main__':unittest.main()
