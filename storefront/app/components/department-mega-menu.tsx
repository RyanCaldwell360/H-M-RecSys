import type {Filters} from "../shop/model";
import type {Department,DepartmentNavigation} from "../shop/navigation";
import {buildMegaMenu,freshMegaCategoryURL,megaMenuResolvedScope,megaMenuScopeLabel,type MegaLink} from "../shop/mega-menu";
import "./department-mega-menu.css";

type Props={department:Department;data:DepartmentNavigation;context:Filters};
export function DepartmentMegaMenu({department,data,context}:Props){
 const scope=megaMenuResolvedScope(context,data);
 // Scope can change while a navigation request resolves; never present stale counts.
 if(data.department!==department||!scope)return <p className="retail-dept-note" role="status">Loading categories…</p>;
 const {groups,more,total}=buildMegaMenu(department,data);
 if(!groups.length&&!more.length)return <p className="retail-dept-note" role="status">No categories in this assortment.</p>;
 const link=(item:MegaLink,root=false)=><a className={root?"retail-mega-root-link":"retail-mega-category-link"} href={freshMegaCategoryURL({...context,assortment:scope},department,item.id)} aria-label={item.label+", "+item.count.toLocaleString("en-US")+" matching styles"}><span>{item.label}</span><span className="retail-mega-count" aria-hidden="true">{item.count.toLocaleString("en-US")}</span></a>;
 return <nav className="retail-mega" aria-label={"Browse "+department+" categories by product type"}>
  <div className="retail-mega-intro">
   <p><strong>{total.toLocaleString("en-US")} styles</strong> <span>· {megaMenuScopeLabel(scope)}</span></p>
   <p>Counts reflect distinct product styles, not stock.</p>
  </div>
  <div className="retail-mega-grid">
   {groups.map(group=><section className="retail-mega-column" key={group.root.id}>
    <h3>{link(group.root,true)}</h3>
    {group.children.length?<ul className="retail-mega-list">{group.children.map(child=><li key={child.id}>{link(child)}</li>)}</ul>:null}
    {group.moreChildren.length?<details className="retail-mega-more-children">
     <summary>More in {group.root.label} <span aria-hidden="true">({group.moreChildren.length})</span></summary>
     <ul className="retail-mega-list">{group.moreChildren.map(child=><li key={child.id}>{link(child)}</li>)}</ul>
    </details>:null}
   </section>)}
  </div>
  {more.length?<div className="retail-mega-more">
   <h3>More categories</h3>
   <ul>{more.map(item=><li key={item.id}>{link(item)}</li>)}</ul>
  </div>:null}
 </nav>;
}
