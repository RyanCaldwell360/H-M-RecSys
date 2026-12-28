import unittest
import rules as r
def item(aid='0000000001',name='Item',desc='Top in cotton.',root=r.T,child=None,colour='Black',department='Women'):
    return {'id':aid,'name':name,'description':desc,'department':department,'colourFamily':colour,'path':[root,child or root+'_ordinary'],'productCode':aid[:7],'image':'/_hm/photo/'+aid+'.webp','recentPurchaseCount':1}
def p(x):return r.profile(x)
def pair(a,b):return r.pair_guard(a,b,p(a),p(b))
class Rules(unittest.TestCase):
    def test_generic_platform_trainers_not_athletic(self):
        a=item(name='Running fancy',desc='Platform trainers with a decorative bow.',root=r.S,child='fresh_shoes_trainers')
        b=item(aid='0000001001',desc='Sports tights in fast-drying functional fabric.',root=r.B)
        self.assertFalse(p(a)['explicit_athletic_shoe'])
        self.assertEqual(pair(a,b),'shoe_not_explicit_athletic')
        self.assertEqual(pair(b,a),'sport_garment_shoe_use_unverified')
    def test_literal_athletic_pair_support_but_no_claim_fit(self):
        a=item(desc='Running shoes with rubber soles.',root=r.S,child='fresh_shoes_trainers')
        b=item(aid='0000001001',desc='Sports trousers in fast-drying fabric.',root=r.B)
        self.assertIsNone(pair(a,b))
        self.assertEqual(r.evidence(p(a),p(b))[1],'explicit_shared_sport_source_cue')
        self.assertIn('No performance',r.evidence(p(a),p(b))[2])
    def test_ordinary_garment_not_sport_context(self):
        a=item(desc='Short dress in cotton.',root=r.D)
        b=item(aid='0000001001',desc='Sports tank in fast-drying functional fabric.')
        self.assertEqual(pair(a,b),'sport_context_unverified')
    def test_formal_and_sport(self):
        a=item(desc='Suit trousers in a woven fabric.',root=r.B)
        b=item(aid='0000001001',desc='Running shoes with rubber soles.',root=r.S,child='fresh_shoes_trainers')
        self.assertEqual(pair(a,b),'athletic_formal_conflict')
    def test_explicit_cold_vs_open(self):
        a=item(desc='Padded jacket in woven fabric with hood.',root=r.J)
        b=item(aid='0000001001',desc='Sandals with narrow straps.',root=r.S,child='fresh_shoes_sandals')
        self.assertEqual(pair(a,b),'explicit_season_extremes')
    def test_slate_cross_temperature(self):
        a=item(desc='Jacket in cotton.',root=r.J)
        b=item(aid='0000001001',desc='Padded jacket in woven fabric.',root=r.J,colour='Blue')
        c=item(aid='0000002001',desc='Sandals with narrow straps.',root=r.S,child='fresh_shoes_sandals',colour='Beige')
        self.assertEqual(r.slate_guard(p(a),[p(b)],p(c)),'slate_season_extremes')
    def test_belt_needs_attachment_evidence_no_fit_guarantee(self):
        a=item(desc='Narrow belt 2.5 cm.',root=r.A,child='fresh_accessories_belts')
        b=item(aid='0000001001',desc='Trousers with elasticated waistband.',root=r.B)
        c=item(aid='0000002001',desc='Trousers with belt loops.',root=r.B)
        self.assertEqual(pair(a,b),'belt_attachment_unverified')
        self.assertIsNone(pair(a,c))
        self.assertEqual(r.evidence(p(a),p(c))[1],'explicit_attachment_feature')
        self.assertIn('fit not verified',r.evidence(p(a),p(c))[2])
    def test_special_fit_not_inferred(self):
        a=item(name='Petite jeans',desc='Jeans with regular waist.',root=r.B)
        b=item(desc='Trousers with an elasticated seam under the tummy.',root=r.B)
        for x in (a,b):
            self.assertEqual(r.seed_guard(x,p(x)),'special_fit_or_age_context_unverified')
            self.assertEqual(r.candidate_guard(x,p(x)),'special_fit_or_age_context_unverified')
    def test_sports_bag_name_only_abstain(self):
        a=item(name='Gymbag',desc='Spacious shoulder bag in nylon.',root=r.G,child='fresh_bags_cases_handbags')
        self.assertEqual(r.seed_guard(a,p(a)),'bag_special_use_name_only')
    def test_child_and_pet_and_special_shoe(self):
        a=item(desc='Shirt for toddlers.')
        b=item(desc='Jacket for a dog.',root=r.J)
        c=item(desc='Soft pile slippers.',root=r.S,child='fresh_shoes_slippers')
        self.assertEqual(r.seed_guard(a,p(a)),'special_fit_or_age_context_unverified')
        self.assertEqual(r.seed_guard(b,p(b)),'special_use_seed')
        self.assertTrue(r.seed_guard(c,p(c)))
    def test_same_nominal_and_repeated_color_caps(self):
        a=item(colour='Red');b=item(colour='Red');c=item(colour='Black');d=item(colour='Black')
        self.assertEqual(r.slate_guard(p(a),[p(b)],p(b)),'same_seed_colour_cap')
        self.assertEqual(r.slate_guard(p(a),[p(c),p(d)],p(c)),'recommendation_colour_repetition_cap')
        self.assertGreater(r.palette(p(a),p(c))[0],r.palette(p(a),p(b))[0])
    def test_unknown_colour_no_visual_inference(self):
        a=item(colour='undefined');b=item(colour='Red')
        self.assertEqual(r.palette(p(a),p(b))[1],'unknown_colour')
        self.assertIn('no color inference',r.palette(p(a),p(b))[2])
if __name__=='__main__':unittest.main()
