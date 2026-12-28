import {test} from 'node:test';
import assert from 'node:assert/strict';
import {getExactShelf} from './lazy-shelf.mjs';
const ids=['0000000001','0000000002','0000000003','0000000004','0000000005'];
const items=ids.map((id,i)=>({id,productCode:i<2?'family-a':'family-'+i,department:'Women',recentPurchaseCount:i===3?0:1,image:'/x/'+id+'.webp',colour:['Blue','Red','White','Black','Grey'][i]}));
const manifest={schemaVersion:1,ranker:'v4',catalogArticles:5,idOrderSHA256:'test',shelfSize:64};
const fixture=(i=0,scope='active',payload={'active:0':[2],'active:1':[4],'archive:0':[3]},changes={})=>({seed:items[i],ordinal:i,scope,ids,manifest,rankerVersion:'v4',catalogDigest:'test',load:async name=>{assert.equal(name,'shelf-0.json.gz');return payload},details:async ii=>ii.map(i=>items[i]),...changes});
test('variant exact, archive vs active keys distinct',async()=>{assert.equal((await getExactShelf(fixture()))[0].id,ids[2]);assert.equal((await getExactShelf(fixture(1)))[0].id,ids[4]);assert.equal((await getExactShelf(fixture(0,'archive')))[0].id,ids[3])});
test('uncomputed row hides, explicit abstention hides',async()=>{assert.deepEqual(await getExactShelf(fixture(0,'active',{})),[]);assert.deepEqual(await getExactShelf(fixture(0,'active',{'active:0':[]})),[])});
test('guard duplicate family, wrong scope, wrong selected variant, stale manifest and returned ordinal mismatch',async()=>{
 for(const input of [
  fixture(0,'active',{'active:0':[1]}),
  fixture(0,'active',{'active:0':[3]}),
  fixture(0,'active',{'active:0':[2,2]}),
  fixture(0,'active',{'active:0':[2]},{ordinal:1}),
  fixture(0,'active',{'active:0':[2]},{catalogDigest:'different'}),
  fixture(0,'active',{'active:0':[2]},{details:async()=>[items[3]]}),
 ]) assert.deepEqual(await getExactShelf(input),[])
});

test('accept existing exact JPG photo but reject wrong article photo',async()=>{ const correct={...items[2],image:'/products/'+ids[2]+'.jpg'}; assert.equal((await getExactShelf(fixture(0,'active',{'active:0':[2]},{details:async()=>[correct]})))[0].id,ids[2]); assert.deepEqual(await getExactShelf(fixture(0,'active',{'active:0':[2]},{details:async()=>[{...correct,image:'/products/'+ids[4]+'.jpg'}]})),[]) });
