"use strict";
(function(root){
 const normalize=s=>String(s??"").normalize("NFD").toLowerCase().replace(/ς/g,"σ").replace(/\u0345/g,"ι").replace(/\u03d0/g,"β").replace(/\u03d1/g,"θ").replace(/\u03d5/g,"φ").replace(/\u03d6/g,"π").replace(/\u03f0/g,"κ").replace(/\u03f1/g,"ρ").replace(/\u03f5/g,"ε").replace(/[^\p{L}]/gu,"");
 function candidates(left,right){
  const a=left.map(normalize),b=right.map(normalize),n=a.length,m=b.length;
  const p=Array.from({length:n+1},()=>Array(m+1).fill(0)),q=Array.from({length:n+1},()=>Array(m+1).fill(0));
  for(let i=0;i<n;i++)for(let j=0;j<m;j++)p[i+1][j+1]=Math.max(p[i][j+1],p[i+1][j],p[i][j]+Number(!!a[i]&&a[i]===b[j]));
  for(let i=n-1;i>=0;i--)for(let j=m-1;j>=0;j--)q[i][j]=Math.max(q[i+1][j],q[i][j+1],q[i+1][j+1]+Number(!!a[i]&&a[i]===b[j]));
  const ranks=new Map();
  for(let i=0;i<n;i++)for(let j=0;j<m;j++)if(a[i]&&a[i]===b[j]&&p[i][j]+1+q[i+1][j+1]===p[n][m]){
   const rank=p[i][j]+1;if(!ranks.has(rank))ranks.set(rank,[]);ranks.get(rank).push([i,j]);
  }
  return [...ranks.values()].flatMap(ps=>ps.map(([i,j])=>({i,j,status:ps.length===1?"mandatory_lcs":"ambiguous_lcs"})));
 }
 function align(left,right){
  const exact=candidates(left.map(t=>t.form),right.map(t=>t.word));
  const anchors=[{i:-1,j:-1},...exact.filter(x=>x.status==="mandatory_lcs").sort((a,b)=>a.i-b.i),{i:left.length,j:right.length}];
  const usedL=new Set(exact.map(x=>x.i)),usedR=new Set(exact.map(x=>x.j)),extra=[];
  function index(tokens,a,b){const m=new Map();for(let i=a+1;i<b;i++){const k=normalize(tokens[i].lemma);if(k){if(!m.has(k))m.set(k,[]);m.get(k).push(i);}}return m;}
  for(let k=1;k<anchors.length;k++){
   const a=anchors[k-1],b=anchors[k],lm=index(left,a.i,b.i),rm=index(right,a.j,b.j),pairs=[];
   for(const [key,is] of lm){const js=rm.get(key)||[];if(is.length===1&&js.length===1&&!usedL.has(is[0])&&!usedR.has(js[0]))pairs.push({i:is[0],j:js[0],status:"unique_lemma_gap"});}
   for(const x of pairs)if(pairs.every(y=>x===y||(x.i-y.i)*(x.j-y.j)>0)&&exact.every(y=>(x.i-y.i)*(x.j-y.j)>0))extra.push(x);
  }
  return [...exact,...extra];
 }
 const api={normalize,candidates,align};
 if(typeof module!=="undefined")module.exports=api;else root.EditionAlignment=api;
})(typeof globalThis!=="undefined"?globalThis:this);
