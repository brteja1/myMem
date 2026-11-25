'use strict';
const $ = id => document.getElementById(id);
const NS = 'http://www.w3.org/2000/svg';
const colors = ['#37745d','#b58245','#6684a0','#8a6e98','#8c9554','#b56857'];
function el(tag, text, parent) { const e=document.createElement(tag); e.textContent=text; if(parent)parent.append(e); return e; }
function svg(tag, attrs, parent) { const e=document.createElementNS(NS,tag); for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v); parent.append(e); return e; }
function detail(n) {
  const d=$('detail');d.replaceChildren();el('h2',n.title,d);el('p',n.type,d);el('pre',n.content,d);
  if(n.content_file){const a=el('a','Open Markdown source',d);a.setAttribute('href','/api/content?'+new URLSearchParams({id:n.id}));a.setAttribute('target','_blank');a.setAttribute('rel','noopener');}
  const dl=el('dl','',d); for(const key of ['content_file','source','locator','created','checksum','id']) {el('dt',key,dl);el('dd',n[key]||'—',dl);}
}
function options(id, items) {const s=$(id), current=s.value; s.replaceChildren(new Option(id==='type'?'All types':'All relations','')); items.forEach(x=>s.add(new Option(x.name,x.name)));s.value=current;}
function render(data) {
  options('type',data.types);options('relation',data.relations);
  $('stats').textContent=`${data.nodes.length} captures · ${data.edges.length} connections`;
  const graph=$('graph');graph.replaceChildren();
  const defs=svg('defs',{},graph), marker=svg('marker',{id:'arrow',viewBox:'0 0 10 10',refX:9,refY:5,markerWidth:7,markerHeight:7,orient:'auto-start-reverse'},defs);svg('path',{d:'M 0 0 L 10 5 L 0 10 z',fill:'#819987'},marker);
  $('empty').hidden=data.nodes.length>0;
  // Concentric rings keep the graph readable for modest personal collections.
  const positions=new Map();data.nodes.forEach((n,i)=>{const ring=Math.floor(i/16), count=Math.min(16,data.nodes.length-ring*16),a=2*Math.PI*(i%16)/count-Math.PI/2,r=data.nodes.length===1?0:130+ring*95;positions.set(n.id,{x:450+Math.cos(a)*r,y:300+Math.sin(a)*r});});
  const maxRadius=130+Math.floor(Math.max(0,data.nodes.length-1)/16)*95;const width=Math.max(900,maxRadius*2+300),height=Math.max(600,maxRadius*2+160);graph.setAttribute('viewBox',`${450-width/2} ${300-height/2} ${width} ${height}`);
  for(const e of data.edges){const a=positions.get(e.source),b=positions.get(e.target);const dx=b.x-a.x,dy=b.y-a.y,length=Math.hypot(dx,dy);if(length){svg('line',{x1:a.x+dx/length*20,y1:a.y+dy/length*20,x2:b.x-dx/length*23,y2:b.y-dy/length*23,'marker-end':'url(#arrow)'},graph);}else{svg('path',{d:`M ${a.x-14} ${a.y-14} C ${a.x-65} ${a.y-80}, ${a.x+65} ${a.y-80}, ${a.x+14} ${a.y-14}`,fill:'none',stroke:'#a9b9ab','marker-end':'url(#arrow)'},graph);}const t=svg('text',{x:(a.x+b.x)/2,y:(a.y+b.y)/2-5,'text-anchor':'middle',class:'edge-label'},graph);t.textContent=e.relation;}
  const results=$('results');results.replaceChildren();
  for(const n of data.nodes){const p=positions.get(n.id),g=svg('g',{tabindex:0,role:'button','aria-label':n.title},graph);svg('circle',{cx:p.x,cy:p.y,r:18,fill:colors[data.types.findIndex(t=>t.name===n.type)%colors.length]},g);const t=svg('text',{x:p.x,y:p.y+36,'text-anchor':'middle',class:'node-label'},g);t.textContent=n.title.length>30?n.title.slice(0,29)+'…':n.title;g.onclick=()=>detail(n);g.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();detail(n);}};const b=el('button','',results);b.className='result';el('strong',n.title,b);el('small',n.type,b);b.onclick=()=>detail(n);}
  const proposals=$('proposals');proposals.replaceChildren();if(!data.proposals.length)el('p','No pending proposals.',proposals);
  for(const p of data.proposals){const d=el('div','',proposals);d.className='proposal';el('strong',p.kind==='link'?p.relation:`New ${p.kind}: ${p.name}`,d);el('p',p.reason||p.description,d);el('small',p.id,d);}
}
async function load(){try{const q=new URLSearchParams({q:$('query').value,type:$('type').value,relation:$('relation').value});const r=await fetch('/api/graph?'+q);if(!r.ok)throw Error('Unable to load knowledge graph');render(await r.json());}catch(e){$('stats').textContent=e.message;}}
$('filters').onsubmit=e=>{e.preventDefault();load();};$('reset').onclick=()=>{$('query').value='';$('type').value='';$('relation').value='';load();};load();
