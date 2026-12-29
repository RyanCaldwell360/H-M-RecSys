import {test} from 'node:test';import assert from 'node:assert/strict';
import {explicitSleeve,sourceSleeve,contradicts,sleeveGuard} from '../app/shop/semantic-browser/sleeve-guard.mjs';
const row=(value,evidence,description,reviewed=true)=>({facetReviewed:reviewed,description,facets:[{dimension:'sleeve_length',value,evidence}]});
test('single explicit sleeve; no inference from short dress or negation/ambiguous',()=>{assert.equal(explicitSleeve("short dress with long sleeves"),'long');assert.equal(explicitSleeve('long-sleeved blouse'),'long');assert.equal(explicitSleeve('three-quarter sleeve dress'),'three_quarter');for(const q of ['short dress','not long sleeve blouse','long sleeve or short sleeve blouse','sleeveless vs long sleeve'])assert.equal(explicitSleeve(q),null)});
test('only reviewed literal evidence, unknown and conflict stay unknown',()=>{assert.equal(sourceSleeve(row('sleeveless','Sleeveless','Sleeveless blouse')),'sleeveless');assert.equal(sourceSleeve(row('short','Short sleeves','Long dress')),null);assert.equal(sourceSleeve(row('short','Short sleeves','Short sleeves',false)),null);assert.equal(sourceSleeve({description:'Short sleeves',facetReviewed:true,facets:[{dimension:'sleeve_length',value:'short',evidence:'Short sleeves'},{dimension:'sleeve_length',value:'long',evidence:'long'}]}), 'short');assert(!contradicts({},'long'))});
test('guard removes only known contradictory priority, retains order and unknown',async()=>{const p={a:row('short','Short sleeves','Short sleeves'),b:{},c:row('long','Long sleeves','Long sleeves')},engine={item:async id=>p[id]};assert.deepEqual(await sleeveGuard(engine,'long sleeve shirt',['a','b','c']),['b','c']);assert.deepEqual(await sleeveGuard(engine,'shirt',['a','b','c']),['a','b','c'])});
import {createVerifiedSleeveGuard} from '../app/shop/semantic-browser/verified-sleeves.mjs';
import {createHash} from 'node:crypto';
test('verified bitset rejects altered or mismatched source and keeps unknowns',async()=>{
 const ids=['0000000001','0000000002','0000000003'];const mask=Buffer.alloc(64);mask.write('HMSLEEVE');mask.writeUInt32LE(3,8);mask.writeUInt32LE(1,12);createHash('sha256').update(JSON.stringify(ids)).digest().copy(mask,16);mask.writeUInt32LE(1,48);mask.writeUInt32LE(2,52);
 const raw=()=>mask.buffer.slice(mask.byteOffset,mask.byteOffset+mask.byteLength),hash=createHash('sha256').update(mask).digest('hex');
 const guard=createVerifiedSleeveGuard(async()=>raw(),async()=>ids,hash);assert.deepEqual(await guard(ids,'long'),[ids[0],ids[2]]);
 await assert.rejects(createVerifiedSleeveGuard(async()=>raw(),async()=>[...ids].reverse(),hash)(ids,'long'),/version/);
 await assert.rejects(createVerifiedSleeveGuard(async()=>raw(),async()=>ids,'0'.repeat(64))(ids,'long'),/version/);
 await assert.rejects(createVerifiedSleeveGuard(async()=>new ArrayBuffer(10),async()=>ids,hash)(ids,'long'),/magic/);
});
