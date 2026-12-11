'use strict';
const $ = id => document.getElementById(id);
const NS = 'http://www.w3.org/2000/svg';
const colors = ['#5a8b79','#ba8850','#688fb4','#927cab','#929851','#b47770'];
// Appearance is browser-local; storage may be unavailable in private/restricted contexts.
const themeMedia = typeof matchMedia==='function' ? matchMedia('(prefers-color-scheme: dark)') : null;
let explicitTheme = null;
try { const saved=localStorage.getItem('mymem-theme');if(saved==='light'||saved==='dark')explicitTheme=saved; } catch {}
function applyTheme(theme){document.documentElement.setAttribute('data-theme',theme);$('theme').value=theme;}
applyTheme(explicitTheme || (themeMedia?.matches?'dark':'light'));
$('theme').onchange=()=>{explicitTheme=$('theme').value;applyTheme(explicitTheme);try{localStorage.setItem('mymem-theme',explicitTheme);}catch{}};
if(themeMedia?.addEventListener)themeMedia.addEventListener('change',e=>{if(!explicitTheme)applyTheme(e.matches?'dark':'light');});
let data = {nodes:[],edges:[],types:[],relations:[],proposals:[]};
let positions = new Map(), groups = new Map(), lines = [], selected = null, sequence = 0;
const camera = {yaw:0.35,pitch:-0.2,zoom:1,x:0,y:0,focus:{x:0,y:0,z:0}};
let viewport = {width:900,height:600,fit:1};
let rotationFrame = null;
let autoRotate = false, lastFrame = 0, drag = null, moved = false;
function el(tag, text, parent) {const e=document.createElement(tag);e.textContent=text;if(parent)parent.append(e);return e;}
function svg(tag, attrs, parent) {const e=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);parent.append(e);return e;}
function color(n) {return colors[Math.max(0,data.types.findIndex(t=>t.name===n.type))%colors.length];}
let mutationPending = false;
function detail(n) {
  const d=$('detail');d.replaceChildren();el('h2',n.title,d);el('p',n.type,d);el('pre',n.content,d);
  if(n.content_file){const a=el('a','Open Markdown source',d);a.setAttribute('href','/api/content?'+new URLSearchParams({id:n.id}));a.setAttribute('target','_blank');a.setAttribute('rel','noopener');}
  const dl=el('dl','',d);for(const key of ['content_file','source','locator','created','checksum','id']){el('dt',key,dl);el('dd',n[key]||'—',dl);}
  const edges=data.edges.filter(e=>e.source===n.id||e.target===n.id);
  el('h3',`Connections (${edges.length})`,d);
  for(const e of edges){const outgoing=e.source===n.id,other=data.nodes.find(x=>x.id===(outgoing?e.target:e.source));if(!other)continue;const b=el('button',`${outgoing?'→':'←'} ${e.relation} · ${other.title}`,d);b.className='connection';b.onclick=()=>select(other.id);}
  editControls(n,d);
}
function editControls(n, parent) {
  el('h3','Edit graph',parent);
  const field=(title,tag='input')=>{const label=el('label',title,parent),input=el(tag,'',label);input.setAttribute('aria-label',title);return input;};
  const reviewer=field('Reviewer');reviewer.value='';
  const relation=field('Relation','select');for(const r of data.relations)relation.add(new Option(r.name,r.name));
  const target=field('Target capture','select');for(const node of data.nodes)target.add(new Option(node.title,node.id));
  el('p','Direction: this capture → target. Targets follow the current filters.',parent);
  const reason=field('Reason');
  const add=el('button','Add edge',parent),remove=el('button','Delete node',parent);
  add.id='add-edge';remove.id='delete-node';
  const status=el('p','',parent);status.setAttribute('role','status');
  async function submit(path,body){
    if(mutationPending)return;
    if(!reviewer.value.trim()){status.textContent='Reviewer is required';return;}
    mutationPending=true;add.disabled=remove.disabled=true;status.textContent='Saving…';
    try{
      const response=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-MyMem-Token':data.mutationToken},body:JSON.stringify({...body,reviewer:reviewer.value})});
      const result=await response.json();if(!response.ok)throw Error(result.error||'Unable to update graph');
      await load();
    }catch(error){status.textContent=error.message;}
    finally{mutationPending=false;add.disabled=remove.disabled=false;}
  }
  add.onclick=()=>{if(!reason.value.trim()){status.textContent='Reason is required';return;}return submit('/api/edges',{subject:n.id,relation:relation.value,target:target.value,reason:reason.value});};
  remove.onclick=()=>{if(!mutationPending&&confirm(`Delete “${n.title}” and its connections from the active graph? Markdown and history will be retained.`))return submit('/api/nodes/delete',{node:n.id});};
}
function select(id) {
  const n=data.nodes.find(n=>n.id===id);if(!n)return;
  selected=id;camera.focus={...positions.get(id)};camera.zoom=Math.max(camera.zoom,1.25);camera.x=0;camera.y=0;
  detail(n);for(const node of data.nodes)groups.get(node.id).button.setAttribute('aria-pressed',String(node.id===selected));draw();
}
function options(id, items) {const s=$(id),current=s.value;s.replaceChildren(new Option(id==='type'?'All types':'All relations',''));items.forEach(x=>s.add(new Option(x.name,x.name)));s.value=items.some(x=>x.name===current)?current:'';}
// Fibonacci sphere: deterministic finite XYZ positions; graph topology stays unchanged.
function layout(nodes) {
  const result=new Map(),radius=nodes.length<=1?0:Math.min(300,150+Math.sqrt(nodes.length)*12);
  nodes.forEach((n,i)=>{const y=1-2*(i+0.5)/nodes.length,r=Math.sqrt(1-y*y),a=i*Math.PI*(3-Math.sqrt(5));result.set(n.id,{x:radius*r*Math.cos(a),y:radius*y,z:radius*r*Math.sin(a)});});return result;
}
function project(p) {
  const x=p.x-camera.focus.x,y=p.y-camera.focus.y,z=p.z-camera.focus.z;
  const rx=x*Math.cos(camera.yaw)+z*Math.sin(camera.yaw),rz=z*Math.cos(camera.yaw)-x*Math.sin(camera.yaw);
  const ry=y*Math.cos(camera.pitch)-rz*Math.sin(camera.pitch),depth=y*Math.sin(camera.pitch)+rz*Math.cos(camera.pitch);
  const scale=800/(800+depth)*camera.zoom*viewport.fit;
  return {x:viewport.width/2+rx*scale+camera.x,y:viewport.height/2+ry*scale+camera.y,z:depth,scale};
}
function draw() {
  const rect=$('graph').getBoundingClientRect();
  viewport={width:rect.width||900,height:rect.height||600,fit:Math.min((rect.width||900)/900,(rect.height||600)/600)};
  $('graph').setAttribute('viewBox',`0 0 ${viewport.width} ${viewport.height}`);
  const active=document.activeElement;
  const projected=new Map([...positions].map(([id,p])=>[id,project(p)]));
  const neighbors=new Set([selected]);for(const e of data.edges){if(e.source===selected)neighbors.add(e.target);if(e.target===selected)neighbors.add(e.source);}
  for(const {edge,path,label} of lines){const a=projected.get(edge.source),b=projected.get(edge.target);if(!a||!b)continue;
    const linked=edge.source===selected||edge.target===selected,dx=b.x-a.x,dy=b.y-a.y,len=Math.hypot(dx,dy);
    if(edge.source===edge.target){path.setAttribute('d',`M ${a.x-8} ${a.y-8} C ${a.x-65} ${a.y-85}, ${a.x+65} ${a.y-85}, ${a.x+10} ${a.y-10}`);label.setAttribute('x',a.x);label.setAttribute('y',a.y-58);}
    else {const start=11*a.scale,end=15*b.scale;path.setAttribute('d',`M ${a.x+dx/(len||1)*start} ${a.y+dy/(len||1)*start} L ${b.x-dx/(len||1)*end} ${b.y-dy/(len||1)*end}`);label.setAttribute('x',(a.x+b.x)/2);label.setAttribute('y',(a.y+b.y)/2-6);}
    path.setAttribute('stroke',linked?'var(--text)':'var(--edge)');path.setAttribute('opacity',selected?(linked?0.9:0.12):0.45);label.setAttribute('visibility',linked?'visible':'hidden');
  }
  // Paint far nodes first; source relation paths remain behind all captures.
  for(const [id,p] of [...projected].sort((a,b)=>b[1].z-a[1].z)){
    const {group,circle,label}=groups.get(id);group.setAttribute('transform',`translate(${p.x} ${p.y})`);group.setAttribute('data-depth',p.z);
    group.setAttribute('opacity',selected&&!neighbors.has(id)?0.22:Math.max(0.7,Math.min(1,800/(800+p.z))));
    circle.setAttribute('r',Math.max(6,10*p.scale));circle.setAttribute('stroke',id===selected?'var(--node-selected)':'var(--node-stroke)');circle.setAttribute('stroke-width',id===selected?3:2);
    label.setAttribute('y',Math.max(6,10*p.scale)+19);group.parentNode.append(group);
  }
  if(active&&document.activeElement!==active)active.focus({preventScroll:true});
}
function resetCamera(){Object.assign(camera,{yaw:0.35,pitch:-0.2,zoom:1,x:0,y:0,focus:{x:0,y:0,z:0}});draw();}
function zoom(factor){camera.zoom=Math.max(0.3,Math.min(4,camera.zoom*factor));draw();}
function render(next) {
  data=next;options('type',data.types);options('relation',data.relations);
  $('stats').textContent=`${data.nodes.length} captures · ${data.edges.length} connections`;
  selected=null;positions=layout(data.nodes);groups=new Map();lines=[];
  const graph=$('graph');graph.replaceChildren();
  const defs=svg('defs',{},graph),marker=svg('marker',{id:'arrow',viewBox:'0 0 10 10',refX:9,refY:5,markerWidth:6,markerHeight:6,orient:'auto'},defs);svg('path',{d:'M 0 0 L 10 5 L 0 10 z',fill:'var(--edge)'},marker);
  const edgeLayer=svg('g',{'aria-hidden':'true'},graph),nodeLayer=svg('g',{},graph);
  for(const edge of data.edges){if(!positions.has(edge.source)||!positions.has(edge.target))continue;const path=svg('path',{fill:'none','stroke-width':1.4,'marker-end':'url(#arrow)'},edgeLayer),label=svg('text',{'text-anchor':'middle',class:'edge-label'},edgeLayer);label.textContent=edge.relation;lines.push({edge,path,label});}
  const results=$('results');results.replaceChildren();
  for(const n of data.nodes){
    const group=svg('g',{tabindex:0,role:'button','aria-label':`${n.title} · ${n.type}`},nodeLayer),circle=svg('circle',{fill:color(n)},group),label=svg('text',{'text-anchor':'middle',class:'node-label'},group);label.textContent=n.title.length>28?n.title.slice(0,27)+'…':n.title;svg('title',{},group).textContent=n.title;
    group.onclick=()=>{if(!moved)select(n.id);};group.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();select(n.id);}};
    const button=el('button','',results);button.className='result';button.setAttribute('aria-pressed','false');el('strong',n.title,button);el('small',n.type,button);button.onclick=()=>select(n.id);groups.set(n.id,{group,circle,label,button});
  }
  $('legend').replaceChildren();for(const t of data.types.filter(t=>data.nodes.some(n=>n.type===t.name))){const item=el('span','',$('legend'));item.className='legend-item';const dot=svg('svg',{viewBox:'0 0 10 10','aria-hidden':'true'},item);svg('circle',{cx:5,cy:5,r:4,fill:color({type:t.name})},dot);el('span',t.name,item);}
  $('empty').hidden=data.nodes.length>0;
  $('detail').replaceChildren();el('h2','Follow an idea.',$('detail'));el('p','Select a node or a search result to read its content, connections and provenance.',$('detail'));
  const proposals=$('proposals');proposals.replaceChildren();if(!data.proposals.length)el('p','No pending proposals.',proposals);
  for(const p of data.proposals){const d=el('div','',proposals);d.className='proposal';el('strong',p.kind==='link'?p.relation:`New ${p.kind}: ${p.name}`,d);el('p',p.reason||p.description,d);el('small',p.id,d);}
  resetCamera();
}
async function load(){const request=++sequence;$('stats').textContent='Loading…';try{const q=new URLSearchParams({q:$('query').value,type:$('type').value,relation:$('relation').value});const r=await fetch('/api/graph?'+q);if(!r.ok)throw Error('Unable to load knowledge graph');const next=await r.json();if(request===sequence)render(next);}catch(e){if(request===sequence)$('stats').textContent=e.message;}}
const graph=$('graph');
graph.onpointerdown=e=>{if(e.button!==0)return;moved=false;drag={id:e.pointerId,x:e.clientX,y:e.clientY,pan:e.shiftKey};};
graph.onpointermove=e=>{if(!drag||drag.id!==e.pointerId)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(!moved&&Math.hypot(dx,dy)<4)return;moved=true;graph.setPointerCapture(e.pointerId);drag.x=e.clientX;drag.y=e.clientY;if(drag.pan){camera.x+=dx;camera.y+=dy;}else{camera.yaw+=dx*0.008;camera.pitch=Math.max(-1.5,Math.min(1.5,camera.pitch+dy*0.008));}draw();};
graph.onpointerup=e=>{if(drag?.id===e.pointerId)drag=null;};graph.onpointercancel=()=>{drag=null;moved=false;};
graph.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(-Math.max(-100,Math.min(100,e.deltaY))*0.002));},{passive:false});
graph.onkeydown=e=>{const actions={ArrowLeft:()=>camera.yaw-=0.12,ArrowRight:()=>camera.yaw+=0.12,ArrowUp:()=>camera.pitch=Math.max(-1.5,camera.pitch-0.12),ArrowDown:()=>camera.pitch=Math.min(1.5,camera.pitch+0.12),'+':()=>zoom(1.15),'=':()=>zoom(1.15),'-':()=>zoom(1/1.15),Home:resetCamera};if(actions[e.key]){e.preventDefault();actions[e.key]();draw();}};
$('zoom-in').onclick=()=>zoom(1.2);$('zoom-out').onclick=()=>zoom(1/1.2);$('fit').onclick=resetCamera;
function animate(time){if(!autoRotate)return;if(lastFrame&&!drag){camera.yaw+=Math.min(time-lastFrame,50)*0.00015;draw();}lastFrame=time;rotationFrame=requestAnimationFrame(animate);}
$('rotate').onclick=()=>{autoRotate=!autoRotate;$('rotate').setAttribute('aria-pressed',String(autoRotate));lastFrame=0;if(autoRotate)rotationFrame=requestAnimationFrame(animate);else{cancelAnimationFrame(rotationFrame);rotationFrame=null;}};
if(typeof ResizeObserver!=='undefined')new ResizeObserver(draw).observe(graph);
$('filters').onsubmit=e=>{e.preventDefault();load();};$('reset').onclick=()=>{$('query').value='';$('type').value='';$('relation').value='';load();};load();
