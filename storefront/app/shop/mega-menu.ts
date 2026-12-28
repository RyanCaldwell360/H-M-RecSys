import {blankFilters,serializeFilters,type Filters} from './model.ts';
import type {Department,DepartmentNavigation} from './navigation.ts';
type MenuNode=DepartmentNavigation['nodes'][number];
export type MegaLink={id:string;label:string;count:number};
export type MegaGroup={root:MegaLink;children:MegaLink[];moreChildren:MegaLink[]};
export type MegaMenu={groups:MegaGroup[];more:MegaLink[];total:number};
const primaryRoots:Record<Department,readonly string[]>={
 Women:['fresh_tops','fresh_bottoms','fresh_dresses_one_pieces','fresh_jackets_coats','fresh_shoes','fresh_bags_cases','fresh_accessories','fresh_underwear_socks'],
 Men:['fresh_tops','fresh_bottoms','fresh_jackets_coats','fresh_shoes','fresh_accessories','fresh_underwear_socks','fresh_swimwear','fresh_bags_cases'],
 Divided:['fresh_tops','fresh_bottoms','fresh_dresses_one_pieces','fresh_jackets_coats','fresh_shoes','fresh_bags_cases','fresh_accessories','fresh_underwear_socks'],
 Kids:['fresh_tops','fresh_bottoms','fresh_dresses_one_pieces','fresh_outfit_sets','fresh_jackets_coats','fresh_shoes','fresh_accessories','fresh_underwear_socks'],
 Baby:['fresh_outfit_sets','fresh_dresses_one_pieces','fresh_tops','fresh_bottoms','fresh_jackets_coats','fresh_sleepwear','fresh_shoes','fresh_accessories'],
 Sport:['fresh_tops','fresh_bottoms','fresh_underwear_socks','fresh_jackets_coats','fresh_swimwear','fresh_accessories','fresh_bags_cases','fresh_dresses_one_pieces'],
};
// Merchandising order prioritizes familiar shopper tasks. IDs always refer to actual taxonomy nodes.
const primaryChildren:Record<string,string[]>={
 fresh_tops:['fresh_tops_tees_polos','fresh_tops_shirts_blouses','fresh_tops_knitwear','fresh_tops_sweatshirts_hoodies','fresh_tops_sleeveless_tops','fresh_tops_cardigans_kimonos'],
 fresh_bottoms:['fresh_bottoms_jeans','fresh_bottoms_trousers','fresh_bottoms_skirts','fresh_bottoms_shorts','fresh_bottoms_leggings','fresh_bottoms_joggers'],
 fresh_dresses_one_pieces:['fresh_dresses_one_pieces_dresses','fresh_dresses_one_pieces_jumpsuits_playsuits','fresh_dresses_one_pieces_bodysuits_leotards','fresh_dresses_one_pieces_dungarees'],
 fresh_jackets_coats:['fresh_jackets_coats_casual_jackets','fresh_jackets_coats_coats','fresh_jackets_coats_blazers','fresh_jackets_coats_insulated_jackets','fresh_jackets_coats_technical_jackets'],
 fresh_underwear_socks:['fresh_underwear_socks_bras','fresh_underwear_socks_underwear_bottoms','fresh_underwear_socks_socks','fresh_underwear_socks_tights_hosiery'],
};
const shopperLabels:Record<string,string>={
 'Dresses & One-pieces':'Dresses & one-pieces',
 'Jumpsuits & Playsuits':'Jumpsuits & rompers',
 'Trousers':'Pants & trousers',
 'Trainers':'Sneakers',
 'Gilets':'Outerwear vests',
 'Underwear Bottoms':'Briefs & underwear bottoms',
 'Pyjama Sets':'Pajama sets',
 'Pyjama Separates':'Pajama separates',
 'One-Piece Pyjamas':'One-piece pajamas',
 'One-piece Swimsuits':'One-piece swimsuits',
 'Bags & Cases':'Bags & cases',
};
export function categoryShopperLabel(node:MenuNode):string{return shopperLabels[node.label]??node.label}
function positiveCount(x:unknown):x is number{return typeof x==='number'&&Number.isSafeInteger(x)&&x>0}
function ordered(nodes:MenuNode[],preferred:readonly string[],counts:Record<string,number>){
 const positions=new Map(preferred.map((id,i)=>[id,i]));
 return [...nodes].sort((a,b)=>(positions.get(a.id)??1e6)-(positions.get(b.id)??1e6)||counts[b.id]-counts[a.id]||a.label.localeCompare(b.label)||a.id.localeCompare(b.id));
}
const childrenOrder=(department:Department,root:string)=>{
 if(department==='Sport'&&root==='fresh_tops')return ['fresh_tops_sports_tops',...(primaryChildren[root]??[])];
 if(department==='Baby'&&root==='fresh_dresses_one_pieces')return ['fresh_dresses_one_pieces_bodysuits_leotards','fresh_dresses_one_pieces_jumpsuits_playsuits','fresh_dresses_one_pieces_dresses','fresh_dresses_one_pieces_dungarees'];
 return primaryChildren[root]??[];
};
/** Pure, scoped presentation of real positive root and immediate-child family counts.
 * Deeper paths remain available at the linked category pages. No fabricated totals. */
export function buildMegaMenu(department:Department,data:DepartmentNavigation):MegaMenu{
 if(data.department!==department)return {groups:[],more:[],total:0};
 const positive=data.nodes.filter(n=>positiveCount(data.categoryCounts[n.id]));
 const preferred=primaryRoots[department];
 const roots=ordered(positive.filter(n=>!n.parent),preferred,data.categoryCounts);
 const major=roots.filter(n=>preferred.includes(n.id));const other=roots.filter(n=>!preferred.includes(n.id));
 const link=(n:MenuNode)=>({id:n.id,label:categoryShopperLabel(n),count:data.categoryCounts[n.id]});
 const groups=major.map(root=>{
  const children=ordered(positive.filter(n=>n.parent===root.id),childrenOrder(department,root.id),data.categoryCounts).map(link);
  return {root:link(root),children:children.slice(0,5),moreChildren:children.slice(5)};
 });
 // Rare categories remain reachable directly, even if outside the merchandising order.
 const more=other.map(link);
 if(positiveCount(data.categoryCounts.__uncategorized))more.push({id:'__uncategorized',label:'Other items',count:data.categoryCounts.__uncategorized});
 return {groups,more,total:positiveCount(data.total)?data.total:0};
}
export function megaMenuScope(context:Filters):NonNullable<Filters['assortment']>{return context.assortment??'active'}
/** Existing complete-catalog parser aliases legacy observed links to active. Accept only that documented normalization. */
export function megaMenuResolvedScope(context:Filters,data:DepartmentNavigation){const requested=megaMenuScope(context);return data.assortment===requested?requested:requested==='observed'&&data.assortment==='active'?'active':undefined}
// The menu counts the entire pictured/historical department scope, so its links intentionally
// begin a fresh browse. Do not use browseDepartment's same-department filter retention here.
export function freshMegaCategoryURL(context:Filters,department:Department,category=''){
 return '/shop?'+serializeFilters({...blankFilters(),assortment:megaMenuScope(context),category,values:{department:[department]}});
}
export function megaMenuScopeLabel(scope:NonNullable<Filters['assortment']>){
 return scope==='active'?'Recent historical assortment':scope==='archive'?'Full historical catalog':scope==='pictured'?'Photo collection':'Observed historical assortment';
}
