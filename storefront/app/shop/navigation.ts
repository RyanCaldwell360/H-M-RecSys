import {blankFilters,serializeFilters,type Filters,type Node} from './model.ts';
import {quickLinks,facetOrder,defaultFacetOrder,sportFallback} from './navigation-config.ts';
export const departments=['Women','Men','Divided','Kids','Baby','Sport'] as const;
export type Department=(typeof departments)[number];
type NavNode=Pick<Node,'id'|'label'|'parent'>;
export type DepartmentNavigation={department:string;assortment:string;categoryCounts:Record<string,number>;nodes:NavNode[];total:number};

/** Only exactly one selected department has a department-led landing. */
export function singleDepartment(f:Filters):Department|undefined{
 const ids=f.values.department??[];
 return ids.length===1&&departments.includes(ids[0] as Department)?ids[0] as Department:undefined;
}
export function isDepartmentLanding(f:Filters,saved=false){
 return !saved&&!!singleDepartment(f)&&!f.category&&!f.q.trim()&&Object.keys(f.values).every(k=>k==='department');
}
/** Primary department links explicitly begin a fresh browse, but category
 *  links within the same department respect all currently selected constraints. */
export function browseDepartment(current:Filters,department?:Department,category=''):Filters{
 if(department&&singleDepartment(current)===department&&category)return {...current,category};
 return {...blankFilters(),assortment:current.assortment,category,values:department?{department:[department]}:{}};
}
export function browseURL(current:Filters,department?:Department,category=''){
 const next=serializeFilters(browseDepartment(current,department,category));return '/shop'+(next?'?'+next:'');
}
/** Search is intentionally department-wide; scope and selected department(s)
 * stay, but prior categories and detail constraints do not silently narrow it. */
export function departmentSearch(current:Filters,q:string):Filters{
 const dept=current.values.department??[];
 return {...blankFilters(),assortment:current.assortment,values:dept.length?{department:[...dept]}:{},q:q.trim().slice(0,200)};
}
export function quickDepartmentNodes(department:Department,nodes:NavNode[],counts:Record<string,number>){
 const byId=new Map(nodes.map(n=>[n.id,n]));
 return quickLinks[department].map(id=>byId.get(id)).filter((n):n is NavNode=>!!n&&!!counts[n.id]);
}
export function positiveRoots(nodes:NavNode[],counts:Record<string,number>){
 return nodes.filter(n=>!n.parent&&counts[n.id]>0).sort((a,b)=>counts[b.id]-counts[a.id]||a.label.localeCompare(b.label));
}
export function contextualFacetOrder(path:NavNode[],department?:Department){
 for(const n of [...path].reverse()){
  const order=(facetOrder as Record<string,string[]>)[n.id];if(order)return order;
 }
 return department==='Sport'?sportFallback:defaultFacetOrder;
}
type Field={id:string;label:string;values:{id:string;label:string}[]};
export function prioritizeFacets<T extends Field>(fields:T[],order:string[],counts:Record<string,Record<string,number>>,known:Record<string,number>,selected:Filters['values'],limit=5){
 const nonPrimary=fields.filter(f=>f.id!=='department'&&f.id!=='colour'&&((selected[f.id]?.length??0)>0||f.values.some(v=>(counts[f.id]?.[v.id]??0)>0)));
 const pinned=nonPrimary.filter(f=>(selected[f.id]?.length??0)>0);
 const remaining=nonPrimary.filter(f=>!pinned.includes(f));
 const byId=new Map(remaining.map(f=>[f.id,f]));
 const ranked=order.map(id=>byId.get(id)).filter((f):f is T=>!!f);
 const rest=remaining.filter(f=>!ranked.includes(f)).sort((a,b)=>(known[b.id]??0)-(known[a.id]??0)||a.label.localeCompare(b.label));
 const all=[...ranked,...rest];
 return {primary:fields.filter(f=>f.id==='department'||f.id==='colour'),pinned,preferred:all.slice(0,limit),more:all.slice(limit)};
}
