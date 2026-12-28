"""Validate the authenticated Kaggle article-level aggregate; never ingest customer records.

This adapter intentionally accepts only the exact full H&M competition export
produced in the owner-private notebook. It fails closed on missing dates,
partial counts, duplicate JSON keys, unknown IDs, or unrelated input fields.
No article is inferred discontinued; the 30-day filter is a historical proxy.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import date, timedelta
from pathlib import Path

SOURCE = 'Official Kaggle H&M competition transactions_train.csv'
SOURCE_ROWS = 31_788_324
CATALOG_SIZE = 105_542
SOURCE_START = date(2018, 9, 20)
SOURCE_END = date(2020, 9, 22)
WINDOW_DAYS = 30
WINDOW_START = SOURCE_END - timedelta(days=WINDOW_DAYS - 1)
ARTICLE_ID = re.compile(r'^[0-9]{10}$')
ROOT_FIELDS = frozenset({'source','rows','dateMin','dateMax','windowStart','windowEnd','days','activeCount','recentRows','items'})


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key: ' + key)
        result[key] = value
    return result


def read_json(path: Path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_object)


def as_date(s, field):
    require(isinstance(s, str), field + ' must be an ISO date')
    try:
        d = date.fromisoformat(s)
    except ValueError as exc:
        raise ValueError(field + ' must be an ISO date') from exc
    require(d.isoformat() == s, field + ' must be YYYY-MM-DD')
    return d


def positive_count(n, field):
    require(type(n) is int and n > 0, field + ' must be a positive integer')
    return n


def validate_aggregate(doc, catalog_ids):
    """Return validated canonical article-only lookup and recent window metadata."""
    require(isinstance(doc, dict) and set(doc) == ROOT_FIELDS, 'Unexpected or missing fields in official aggregate')
    require(doc['source'] == SOURCE, 'Official Kaggle full transaction source is required')
    require(type(doc['rows']) is int and doc['rows'] == SOURCE_ROWS, 'Full transaction row count does not match official source')
    require(as_date(doc['dateMin'],'dateMin') == SOURCE_START and as_date(doc['dateMax'],'dateMax') == SOURCE_END,
            'Full transaction date range does not match official source')
    require(as_date(doc['windowStart'],'windowStart') == WINDOW_START and as_date(doc['windowEnd'],'windowEnd') == SOURCE_END,
            'Window must be the final inclusive 30 historical dataset days')
    ids = set(catalog_ids)
    require(len(ids) == CATALOG_SIZE and all(isinstance(i, str) and ARTICLE_ID.fullmatch(i) for i in ids),
            'Verified full catalog article IDs are required')
    days = doc['days']
    require(isinstance(days, dict) and bool(days), 'Daily full-source counts required')
    dates = {}
    for day, count in days.items():
        parsed = as_date(day,'transaction day')
        require(SOURCE_START <= parsed <= SOURCE_END,'Transaction date outside full official range')
        dates[parsed] = positive_count(count, 'daily rows')
    require(min(dates) == SOURCE_START and max(dates) == SOURCE_END, 'Full date endpoints must be present')
    require(sum(dates.values()) == SOURCE_ROWS, 'Daily rows do not sum to verified full-source total')
    window = {WINDOW_START + timedelta(days=i) for i in range(WINDOW_DAYS)}
    require(window <= set(dates), 'Missing dates in the final inclusive 30-day window')
    total_recent = sum(dates[d] for d in window)
    require(positive_count(doc['recentRows'],'recentRows') == total_recent,'Recent rows do not match the daily 30-day sum')
    items = doc['items']
    require(isinstance(items, dict) and bool(items),'Expected article-level recent counts')
    require(len(items) == positive_count(doc['activeCount'],'activeCount'), 'Unique recent article count mismatch')
    require(set(items) <= ids,'Recent assortment contains an unknown catalog article ID')
    daily_last_counts = {}
    for aid, record in items.items():
        require(isinstance(aid, str) and ARTICLE_ID.fullmatch(aid) is not None, 'Article IDs must retain ten digits')
        require(isinstance(record,dict) and set(record) == {'count','last'}, 'Unexpected or missing article aggregate fields')
        positive_count(record['count'], 'article purchase count')
        last = as_date(record['last'],'article last purchase')
        require(last in window, 'Last purchase outside the recent window')
        daily_last_counts[last] = daily_last_counts.get(last, 0) + 1
    require(sum(x['count'] for x in items.values()) == total_recent, 'Article rows do not sum to the daily recent total')
    require(all(n <= dates[d] for d,n in daily_last_counts.items()), 'Last-purchase daily article counts exceed actual purchase rows')
    require(len(daily_last_counts) and SOURCE_END in daily_last_counts, 'No purchase on final observed day')
    # Every sale on the final day belongs to an article whose last sale is on that day.
    require(sum(r['count'] for r in items.values() if r['last']==SOURCE_END.isoformat()) >= dates[SOURCE_END],
            'Final-day purchase total is incompatible with article last dates')
    return items, {'status':'complete','start':WINDOW_START.isoformat(),'end':SOURCE_END.isoformat(),
                   'daysObserved':WINDOW_DAYS,'observedArticleCount':len(items),'transactionRows':total_recent,
                   'windowDays':WINDOW_DAYS,'source':SOURCE,'sourceRows':SOURCE_ROWS,
                   'sourceDateMin':SOURCE_START.isoformat(),'sourceDateMax':SOURCE_END.isoformat(),
                   'note':'Articles purchased at least once in the final 30 days of the historical dataset. This is a browsing proxy, not current inventory, availability, or a discontinued-product designation.'}


def apply_recent(data, aggregate_path: Path):
    """Return catalog with actual recent scope; leave product taxonomy and photos untouched."""
    require(isinstance(data,dict) and isinstance(data.get('products'),list),'Catalog must contain products')
    products = data['products']
    ids = [p['id'] for p in products]
    require(len(ids)==CATALOG_SIZE and len(set(ids)) == CATALOG_SIZE and data.get('scope',{}).get('catalogSize')==CATALOG_SIZE
            and data['scope'].get('products')==CATALOG_SIZE, 'Recent assortment requires the entire 105,542-article catalog')
    raw = aggregate_path.read_bytes()
    doc = json.loads(raw, object_pairs_hook=unique_object)
    items, assortment = validate_aggregate(doc, ids)
    assortment['aggregateSha256'] = hashlib.sha256(raw).hexdigest()
    updated=[]
    for p in products:
        q={k:v for k,v in p.items() if k not in ('observedPurchaseCount','lastObservedPurchase','recentPurchaseCount')}
        if p['id'] in items:
            x=items[p['id']]
            # Observed values refer only to the verified 30-day window, not all-time sales.
            q.update(recentPurchaseCount=x['count'],observedPurchaseCount=x['count'],lastObservedPurchase=x['last'])
        updated.append(q)
    return {**data,'products':updated,'assortment':assortment}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog',type=Path,help='Full audited catalog JSON (all 105,542 reviewed articles)')
    parser.add_argument('recency',type=Path,help='hm-recency.json exported by the authorized private Kaggle notebook')
    parser.add_argument('output',type=Path,help='Output catalog JSON; may be same as catalog path')
    args=parser.parse_args()
    require(args.output.resolve()!=args.recency.resolve(), 'Do not overwrite the source aggregate')
    data=apply_recent(read_json(args.catalog),args.recency)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    temp=args.output.with_name(args.output.name+'.recency.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
    temp.replace(args.output)
    print(json.dumps(data['assortment'],ensure_ascii=False))

if __name__ == '__main__':
    main()
