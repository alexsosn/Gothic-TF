"use strict";
const WulfilaSource=(()=>{
 const base="wulfila-source/";
 let promise;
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
 async function build(){
  const [lemmas,grammar,dictionary,tokens]=await Promise.all(["lemmas.xml","grammar.xml","dictionary.xml","tokens.xml"].map(xml));
  const names=new Map(Array.from(grammar.querySelectorAll("pos[id],tag[id]"),n=>[n.localName+":"+attr(n,"id"),children(n,"name").map(x=>x.textContent.trim())]));
  const lexemes={},analyses={};
  for(const n of children(lemmas,"lemma")){
   const id=attr(n,"id"),headword=children(n,"form").map(x=>x.textContent.trim()).join(" ");
   if(!id||!headword||lexemes[id])throw Error("Invalid lemma identity");
   lexemes[id]={headword,record:tree(n),pos:children(n,"pos").flatMap(x=>names.get("pos:"+x.textContent.trim())||[]),dictionary:[]};
  }
  for(const n of children(dictionary,"entry")){
   const id=attr(n,"dbref");if(lexemes[id])lexemes[id].dictionary.push(tree(n));
  }
  for(const b of children(tokens,"book"))for(const s of children(b,"segment"))for(const n of children(s,"token")){
   const id=attr(n,"id");
   analyses[id]={form:children(n,"form")[0]?.textContent||"",segment:attr(s,"id"),witness:attr(s,"wit"),book:attr(b,"id"),groups:children(n,"analysis").map(a=>({verified:attr(a,"verified"),options:children(a,"lemma").map(l=>({ref:attr(l,"ref"),lexeme:lexemes[attr(l,"ref")]?attr(l,"ref"):null,subtoken:attr(l,"subtoken"),tags:children(l,"tag").map(t=>({ref:attr(t,"ref"),labels:names.get("tag:"+attr(t,"ref"))||[]}))}))})),subtokens:children(n,"subtokens").map(tree)};
  }
  if(Object.keys(lexemes).length!==3655||Object.keys(analyses).length!==67404||Object.values(lexemes).reduce((n,l)=>n+l.dictionary.length,0)!==3573)throw Error("Unexpected Wulfila snapshot inventory");
  return {lexemes,analyses};
 }
 function load(){if(!promise)promise=build().catch(e=>{promise=null;throw e;});return promise;}
 return {load};
})();
