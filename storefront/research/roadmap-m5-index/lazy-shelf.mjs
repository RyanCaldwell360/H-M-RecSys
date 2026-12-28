// Isolated prototype: inject existing bitset worker's exact ID/ordinal and lazy detail loader.
// No external networking or production imports. The host verifies the catalog release digest.
export async function getExactShelf({seed, ordinal, scope, ids, manifest, rankerVersion, catalogDigest, load, details}) {
  if (!['active','archive'].includes(scope) || !Number.isInteger(ordinal) || ordinal < 0 || ids[ordinal] !== seed.id) return [];
  if (manifest.schemaVersion !== 1 || manifest.ranker !== rankerVersion || manifest.idOrderSHA256 !== catalogDigest || ids.length !== manifest.catalogArticles || manifest.shelfSize !== 64) return [];
  // Archive is the full historical dataset, active is the last 30 days in 2020.
  // The seed may be outside active only if the selected page explicitly allows it; hide here conservatively.
  if (scope === 'active' && !(seed.recentPurchaseCount > 0)) return [];
  let payload;
  try { payload = await load('shelf-' + Math.floor(ordinal/64) + '.json.gz'); } catch { return []; }
  const key = scope + ':' + ordinal;
  if (!Object.hasOwn(payload,key) || !Array.isArray(payload[key]) || payload[key].length > 12) return [];
  const indices = payload[key];
  if (indices.some(i=>!Number.isInteger(i)||i<0||i>=ids.length||i===ordinal) || new Set(indices).size!==indices.length) return [];
  let rows;
  try { rows = await details(indices); } catch { return []; }
  if (!Array.isArray(rows) || rows.length !== indices.length) return [];
  const families = new Set();
  const seedFamily = seed.productCode || seed.id;
  for (let j=0;j<rows.length;j++) {
    const p = rows[j];
    if(!p || p.id!==ids[indices[j]] || p.department!==seed.department || (scope==='active' && !(p.recentPurchaseCount>0)))return [];
    const family = p.productCode || p.id;
    if(family===seedFamily||families.has(family)||(p.image&&!p.image.endsWith('/'+p.id+'.webp')&&p.image!=='/products/'+p.id+'.jpg')) return [];
    families.add(family);
  }
  return rows; // Exact article/color, not family representative or stock assertion.
}
