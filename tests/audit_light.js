// Аудит светлой темы: видимый текст с контрастом к фону ниже 4,5 : 1 (крупный — ниже 3 : 1). Картинки, градиенты и полупрозрачные элементы пропускаются.
(()=>{
  const par=c=>{let m=c.match(/rgba?\(([^)]+)\)/);if(m){const p=m[1].split(/[ ,/]+/).filter(Boolean).map(Number);return[p[0],p[1],p[2],p.length>3?p[3]:1]}m=c.match(/color\(srgb ([^)]+)\)/);if(m){const p=m[1].split(/[ /]+/).filter(Boolean).map(Number);return[p[0]*255,p[1]*255,p[2]*255,p.length>3?p[3]:1]}return[0,0,0,0]};
  const over=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])).concat(1);
  const lum=c=>c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4}).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
  const con=(a,b)=>{const x=lum(a),y=lum(b);return(Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
  const out=[],seen=new Set();
  const w=document.createTreeWalker(document.body,4);
  while(w.nextNode()){const n=w.currentNode,t=n.data.trim(),e=n.parentElement;if(!t||/^[\p{Extended_Pictographic}\uFE0F\u200D\s\d]*$/u.test(t)&&!/\d/.test(t)||['SCRIPT','STYLE','OPTION','NOSCRIPT'].includes(e.tagName))continue;
    const r=e.getBoundingClientRect(),cs=getComputedStyle(e);if(r.width<2||r.height<2||cs.visibility==='hidden'||!e.checkVisibility({checkOpacity:true}))continue;
    const L=[];let img=0,op=1;for(let x=e;x;x=x.parentElement){const s=getComputedStyle(x),c=par(s.backgroundColor);op*=+s.opacity;if(s.backgroundImage!=='none'&&/gradient/.test(s.backgroundImage)){img=1;break}if(c[3]>0)L.push(c);if(c[3]===1)break}
    if(img||op<.95)continue;let bg=[255,255,255,1];for(const c of L.reverse())bg=over(c,bg);
    const C=con(over(par(cs.color),bg),bg);const fs=parseFloat(cs.fontSize),big=fs>=24||fs>=18.66&&+cs.fontWeight>=700;if(C>=(big?3:4.5))continue;
    const id=(e.id?'#'+e.id:e.tagName)+'.'+[...e.classList].join('.')+'<'+(e.parentElement&&(e.parentElement.id||[...e.parentElement.classList].join('.')));
    if(seen.has(id))continue;seen.add(id);out.push({el:id,txt:t.slice(0,24),C:+C.toFixed(1),col:cs.color,bg:bg.slice(0,3).map(Math.round).join()})}
  return out})()
