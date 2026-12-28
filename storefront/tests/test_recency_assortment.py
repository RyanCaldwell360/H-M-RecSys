"""SYNTHETIC validator tests only; this data is never deployed or persisted."""
import copy
import datetime
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from recency_assortment import apply_recent,validate_aggregate,unique_object,SOURCE,SOURCE_ROWS,CATALOG_SIZE,SOURCE_START,SOURCE_END,WINDOW_START,WINDOW_DAYS

IDS=[f'{i:010}' for i in range(1,CATALOG_SIZE+1)]

def synthetic():
    days={ (SOURCE_START+datetime.timedelta(days=i)).isoformat():1 for i in range((SOURCE_END-SOURCE_START).days+1)}
    days[SOURCE_START.isoformat()]+=SOURCE_ROWS-sum(days.values())
    return dict(source=SOURCE,rows=SOURCE_ROWS,dateMin=SOURCE_START.isoformat(),dateMax=SOURCE_END.isoformat(),
                windowStart=WINDOW_START.isoformat(),windowEnd=SOURCE_END.isoformat(),days=days,
                activeCount=2,recentRows=30,items={IDS[0]:{'count':29,'last':SOURCE_END.isoformat()},IDS[1]:{'count':1,'last':WINDOW_START.isoformat()}})

class RecencyTest(unittest.TestCase):
    def reject(self,mutation,pattern):
        doc=synthetic();mutation(doc)
        with self.assertRaisesRegex(ValueError,pattern):validate_aggregate(doc,IDS)

    def test_full_window_metadata(self):
        items,meta=validate_aggregate(synthetic(),IDS)
        self.assertEqual(len(items),2);self.assertEqual(meta['status'],'complete');self.assertEqual(meta['daysObserved'],30)
        self.assertEqual(meta['sourceRows'],SOURCE_ROWS);self.assertEqual(meta['transactionRows'],30)
        self.assertEqual(meta['observedArticleCount'],2);self.assertIn('not current inventory',meta['note'])

    def test_wrong_provenance(self):self.reject(lambda x:x.update(source='sample'),'Official Kaggle')
    def test_wrong_full_count(self):self.reject(lambda x:x.update(rows=8784),'Full transaction row count')
    def test_window_end_constraint(self):self.reject(lambda x:x.update(windowEnd='2020-09-21'),'final inclusive 30')
    def test_gap_with_balanced_totals(self):
        def mutate(x):
            x['days'].pop(WINDOW_START.isoformat());x['days'][SOURCE_START.isoformat()]+=1
        self.reject(mutate,'Missing dates')
    def test_bad_date_count(self):self.reject(lambda x:x['days'].update({'2020-09-22':True}),'positive integer')
    def test_daily_total_mismatch(self):self.reject(lambda x:x['days'].update({'2020-09-22':2}),'Daily rows do not sum')
    def test_article_sum_mismatch(self):self.reject(lambda x:x['items'][IDS[0]].update(count=28),'Article rows do not sum')
    def test_unknown_article(self):self.reject(lambda x:x['items'].update({'9999999999':x['items'].pop(IDS[0])}),'unknown catalog')
    def test_wrong_last_date(self):self.reject(lambda x:x['items'][IDS[0]].update(last='2020-08-23'),'outside the recent window')
    def test_count_mismatch(self):self.reject(lambda x:x.update(activeCount=3),'Unique recent article')
    def test_customer_field_rejected(self):self.reject(lambda x:x['items'][IDS[0]].update(customer_id='SYNTHETIC'),'Unexpected or missing article')
    def test_duplicate_json_keys(self):
        with self.assertRaisesRegex(ValueError,'Duplicate JSON key'):json.loads('{"items":{},"items":{}}',object_pairs_hook=unique_object)
    def test_incomplete_catalog(self):
        with self.assertRaisesRegex(ValueError,'Verified full catalog'):validate_aggregate(synthetic(),IDS[:-1])

    def test_apply_preserves_photo_tag_and_full_archive(self):
        products=[{'id':aid,'path':['synthetic'],'facets':[],'facetReviewed':True} for aid in IDS]
        products[0]['image']='/products/'+IDS[0]+'.jpg'
        products[2].update(observedPurchaseCount=100,lastObservedPurchase='2020-09-17')
        data={'scope':{'products':CATALOG_SIZE,'catalogSize':CATALOG_SIZE,'photos':1},'products':products}
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)/'fixture.json';p.write_text(json.dumps(synthetic()));result=apply_recent(data,p)
            self.assertEqual(result['assortment']['aggregateSha256'],hashlib.sha256(p.read_bytes()).hexdigest())
        self.assertEqual(len(result['products']),CATALOG_SIZE); self.assertEqual(result['scope'],data['scope'])
        self.assertEqual(result['products'][0]['image'],products[0]['image']);self.assertEqual(result['products'][0]['path'],['synthetic'])
        self.assertEqual(result['products'][0]['recentPurchaseCount'],29);self.assertEqual(result['products'][0]['observedPurchaseCount'],29)
        self.assertNotIn('observedPurchaseCount',result['products'][2]);self.assertNotIn('lastObservedPurchase',result['products'][2]);self.assertNotIn('recentPurchaseCount',result['products'][2]);
        self.assertEqual(products[2]['observedPurchaseCount'],100)

if __name__=='__main__':unittest.main()
