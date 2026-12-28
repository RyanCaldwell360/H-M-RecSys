"use client";
import {useMemo,useState,useEffect} from "react";
import {catalog,profiles,type ProfileId} from "./data/catalog";
import {rank} from "./data/agentic";
import {StoreHeader,StoreFooter} from "./components/store-header";
import {ProductCard} from "./shop/product-card";
import {distinctHomeFamilies,homeRepresentative,homePreview,homeProductHref,type HomeFamilyCard} from "./data/home-family";
import "./shop/shop.css";
import "./storefront.css";
const categories=[
 {label:"Tops",id:"fresh_tops",img:"/products/0924243001.jpg"},
 {label:"Bottoms",id:"fresh_bottoms",img:"/products/0448509014.jpg"},
 {label:"Dresses & one-pieces",id:"fresh_dresses_one_pieces",img:"/products/0935541001.jpg"},
 {label:"Jackets & coats",id:"fresh_jackets_coats",img:"/products/0889550002.jpg"},
 {label:"Sportswear",department:"Sport",img:"/products/0866731001.jpg"}
];
const savedKey='hm-shop-saved-v1';
const byID=new Map(catalog.map(p=>[p.id,p]));
function FamilyPhotoCard({card,saved,onSave}:{card:HomeFamilyCard;saved:Set<string>;onSave:(id:string)=>void}){
 return <ProductCard representative={homeRepresentative(card)} swatches={card.swatches} optionCount={card.optionCount} saved={saved} onSave={onSave} onOpen={()=>{}} productHref={homeProductHref} readPreview={(ordinal,signal)=>homePreview(card,ordinal,signal)}/>;
}
export default function Home(){
 const [profileId,setProfileId]=useState<ProfileId>("maya"),[mode,setMode]=useState<"baseline"|"agentic">("agentic"),[saved,setSaved]=useState<Set<string>>(new Set());
 useEffect(()=>{try{setSaved(new Set(JSON.parse(localStorage.getItem(savedKey)||'[]')))}catch{}},[]);
 const toggle=(id:string)=>setSaved(old=>{const next=new Set(old);next.has(id)?next.delete(id):next.add(id);try{localStorage.setItem(savedKey,JSON.stringify([...next]))}catch{}return next});
 const recommendations=useMemo(()=>rank(profileId,mode),[profileId,mode]);
 const dailyFamilies=useMemo(()=>distinctHomeFamilies(recommendations,r=>r.product.id,8),[recommendations]);
 const picturedFamilies=useMemo(()=>distinctHomeFamilies(catalog,p=>p.id),[]);
 return <main className="retail-home"><StoreHeader savedCount={saved.size}/>
 <section className="retail-hero"><div className="retail-hero-copy"><p className="retail-kicker">THE EVERYDAY COLLECTION</p><h1>Find your next<br/>favourite.</h1><p>Discover the pieces, textures and details you love. Explore broad categories or search for exactly the style you have in mind.</p><div className="retail-hero-buttons"><a href="/shop" className="retail-dark-cta">Shop the catalog</a><a href="/shop?assortment=pictured" className="retail-light-cta">View photo collection</a></div></div>
 <div className="retail-hero-gallery" aria-label="Featured catalog photographs">{["0924243001","0448509014","0935541001"].map((id,i)=>{const p=byID.get(id)!;return <a className={'retail-hero-image retail-hero-'+i} key={id} href={`/product/${id}?assortment=pictured`}><img src={p.image} alt={p.name}/><span>{p.name}</span></a>})}</div></section>
 <section className="retail-section retail-category-section"><div className="retail-section-head"><div><p className="retail-kicker">EXPLORE THE COLLECTION</p><h2>Shop by category</h2></div><a href="/shop">View all categories</a></div><div className="retail-category-grid">{categories.map(c=><a key={c.label} href={c.id?`/shop?category=${c.id}`:`/shop?department=${c.department}`}><div><img src={c.img} alt={c.label} loading="lazy"/></div><strong>{c.label}</strong></a>)}</div></section>
 <section className="retail-section retail-editorial"><div><p className="retail-kicker">MAKE IT YOURS</p><h2>Find the details<br/>that matter.</h2><p>Start with the silhouette. Narrow your selection with material, neckline, fit and colour. Combine filters across the learned product hierarchy.</p><a className="retail-dark-cta" href="/shop">Explore the search experience</a></div><div className="retail-search-ideas"><p>Search inspiration</p>{["black high waist jeans","cotton shirts","linen trousers","puff sleeve dress","wool cardigan"].map(q=><a key={q} href={`/shop?q=${encodeURIComponent(q)}`}>{q}<span aria-hidden="true">+</span></a>)}</div></section>
 <section className="retail-section" id="for-you"><div className="retail-section-head"><div><p className="retail-kicker">PERSONALIZED EDIT</p><h2>Your daily edit</h2><p>Choose a demo shopper to explore different recommendation signals.</p></div></div><div className="retail-profile"><div role="group" aria-label="Choose a shopper profile">{(Object.keys(profiles) as ProfileId[]).map(id=><button key={id} aria-pressed={profileId===id} onClick={()=>setProfileId(id)}>{profiles[id].signal}</button>)}</div><details><summary>Recommendation model</summary><div role="group" aria-label="Choose recommendation model"><button aria-pressed={mode==='agentic'} onClick={()=>setMode('agentic')}>Learned tags</button><button aria-pressed={mode==='baseline'} onClick={()=>setMode('baseline')}>Original baseline</button></div><p>Offline comparison on the original 20 pictured articles, shown as distinct product families. No purchase-lift claim.</p></details></div><div className="retail-product-grid">{dailyFamilies.map(({card})=><FamilyPhotoCard key={card.family+":"+card.representativeOrdinal} card={card} saved={saved} onSave={toggle}/>)}</div></section>
 <section className="retail-section retail-photo-section"><div className="retail-section-head"><div><p className="retail-kicker">THE PHOTO COLLECTION</p><h2>Explore the photo collection</h2><p>A curated preview of distinct styles. Choose a colour on each card, or browse the photo collection to see all available catalog photos.</p></div><a href="/shop?assortment=pictured">Shop photo collection</a></div><div className="retail-product-grid">{picturedFamilies.map(({card})=><FamilyPhotoCard key={card.family+":"+card.representativeOrdinal} card={card} saved={saved} onSave={toggle}/>)}</div></section><StoreFooter/></main>
}
