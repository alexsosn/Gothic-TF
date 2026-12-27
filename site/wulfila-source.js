"use strict";
const WulfilaSource=(()=>{
 const base="wulfila-source/";
 let promise,lexicalPromise;
 const children=(n,tag)=>Array.from(n.children).filter(x=>!tag||x.localName===tag);
 const attr=(n,k)=>n.getAttribute(k);
 function tree(n){
  const out={tag:n.localName,text:"",tail:"",attrs:Object.fromEntries(Array.from(n.attributes,a=>[a.name,a.value])),children:[]};
  for(const c of n.childNodes){if(c.nodeType===1)out.children.push(tree(c));else if(c.nodeType===3||c.nodeType===4){if(out.children.length)out.children.at(-1).tail+=c.nodeValue;else out.text+=c.nodeValue;}}
  return out;
 }
 async function xml(name){
  const r=await fetch(base+name);if(!r.ok)throw Error("Wulfila source unavailable: "+name+" (HTTP "+r.status+")");
  const d=new DOMParser().parseFromString(await r.text(),"application/xml");
  if(d.querySelector("parsererror"))throw Error("Invalid Wulfila XML: "+name);
  return d.documentElement;
 }
 async function buildLexical(){
  const [lemmas,grammar,dictionary]=await Promise.all(["lemmas.xml","grammar.xml","dictionary.xml"].map(xml));
  const names=new Map(Array.from(grammar.querySelectorAll("pos[id],tag[id]"),n=>[n.localName+":"+attr(n,"id"),children(n,"name").map(x=>x.textContent.trim())]));
  const lexemes={};
  for(const n of children(lemmas,"lemma")){
   const id=attr(n,"id"),headword=children(n,"form").map(x=>x.textContent.trim()).join(" ");
   if(!id||!headword||lexemes[id])throw Error("Invalid lemma identity");
   lexemes[id]={headword,record:tree(n),pos:children(n,"pos").flatMap(x=>names.get("pos:"+x.textContent.trim())||[]),dictionary:[]};
  }
  for(const n of children(dictionary,"entry")){
   const id=attr(n,"dbref");if(lexemes[id])lexemes[id].dictionary.push(tree(n));
  }
  if(Object.keys(lexemes).length!==3655||Object.values(lexemes).reduce((n,l)=>n+l.dictionary.length,0)!==3573)throw Error("Unexpected Wulfila lexical inventory");
  return {lexemes,names};
 }
 function lexical(){if(!lexicalPromise)lexicalPromise=buildLexical().catch(e=>{lexicalPromise=null;throw e;});return lexicalPromise;}
 async function build(){
  const [{lexemes,names},tokens]=await Promise.all([lexical(),xml("tokens.xml")]);
  const analyses={};
  for(const b of children(tokens,"book"))for(const s of children(b,"segment"))for(const n of children(s,"token")){
   const id=attr(n,"id");
   analyses[id]={form:children(n,"form")[0]?.textContent||"",segment:attr(s,"id"),witness:attr(s,"wit"),book:attr(b,"id"),groups:children(n,"analysis").map(a=>({verified:attr(a,"verified"),options:children(a,"lemma").map(l=>({ref:attr(l,"ref"),lexeme:lexemes[attr(l,"ref")]?attr(l,"ref"):null,subtoken:attr(l,"subtoken"),tags:children(l,"tag").map(t=>({ref:attr(t,"ref"),labels:names.get("tag:"+attr(t,"ref"))||[]}))}))})),subtokens:children(n,"subtokens").map(tree)};
  }
  if(Object.keys(lexemes).length!==3655||Object.keys(analyses).length!==67404||Object.values(lexemes).reduce((n,l)=>n+l.dictionary.length,0)!==3573)throw Error("Unexpected Wulfila snapshot inventory");
  return {lexemes,analyses};
 }
 function load(){if(!promise)promise=build().catch(e=>{promise=null;throw e;});return promise;}
 let editionPromise;
 async function buildEdition(){
  const [root,data]=await Promise.all([xml("edition.xml"),load()]);
  const words=new Map(),pages=new Map(),current=new Map(),apps=new Map();
  const id=n=>n.getAttributeNS("http://www.w3.org/XML/1998/namespace","id");
  function witness(n){
   for(let p=n.parentElement;p;p=p.parentElement)if(p.localName==="rdg"){
    const refs=(attr(p,"wit")||"").trim().split(/\s+/).filter(Boolean);
    return refs.length===1?refs[0].replace(/^#/,""):null;
   }
   return null;
  }
  function add(word,page){
   if(!pages.has(word))pages.set(word,[]);
   if(!pages.get(word).includes(page))pages.get(word).push(page);
  }
  let index=null;
  try{const r=await fetch(base+"facsimile-links.json");if(r.ok)index=await r.json();}catch{}
  const elements=Array.from(root.getElementsByTagName("*"));
  for(const n of elements){
   if(n.localName==="w"){
    const key=id(n);if(!data.analyses[key]||words.has(key))throw Error("Invalid TEI word identity: "+key);
    words.set(key,n);const wit=witness(n);
    if(wit&&current.has(wit))add(key,current.get(wit));
   }else if(n.localName==="pb"){
    const ed=attr(n,"ed"),wit=witness(n);
    if(!ed)continue;
    if(wit&&wit!==ed){current.delete(ed);continue;}
    const label=attr(n,"n"),page={label,witness:ed,facsimiles:ed==="CA"?(index?.[label]||[]):[]};
    current.set(ed,page);
    for(let p=n.parentElement;p;p=p.parentElement)if(p.localName==="w"){if(wit===ed)add(id(p),page);break;}
   }
  }
  function reading(n){
   return {id:id(n),witnesses:(attr(n,"wit")||"").split(/\s+/).filter(Boolean).map(x=>x.replace(/^#/,"")),words:Array.from(n.getElementsByTagName("*")).filter(x=>x.localName==="w").map(x=>({id:id(x),form:data.analyses[id(x)]?.form||x.textContent})),source:tree(n)};
  }
  for(const n of elements)if(n.localName==="app")apps.set(n,{id:id(n),readings:children(n,"rdg").map(reading)});
  if(words.size!==67404||apps.size!==3801||pages.size<30000)throw Error("Unexpected TEI inventory: "+[words.size,apps.size,pages.size].join(", "));
  return {words,pages,apps,lookup(key){
   const n=words.get(key);if(!n)return null;
   const apparatus=[];for(let p=n.parentElement;p;p=p.parentElement)if(apps.has(p))apparatus.push(apps.get(p));
   return {pages:pages.get(key)||[],apparatus};
  }};
 }
 function edition(){if(!editionPromise)editionPromise=buildEdition().catch(e=>{editionPromise=null;throw e;});return editionPromise;}
 const evidenceCache=new Map();
 function evidence(book){
  if(!evidenceCache.has(book))evidenceCache.set(book,fetchJSON(base+"evidence-books/"+encodeURIComponent(book)+".json").catch(e=>{evidenceCache.delete(book);throw e;}));
  return evidenceCache.get(book);
 }
 return {load,lexical,edition,evidence};
})();
