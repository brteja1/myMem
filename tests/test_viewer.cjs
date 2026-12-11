// R7: actual viewer code, minimal DOM fixture; this is not browser rendering QA.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
class Element {
  constructor(tag) {this.tag=tag;this.children=[];this.attrs={};this.value='';this.textContent='';}
  append(e){if(e.parentNode)e.parentNode.children=e.parentNode.children.filter(x=>x!==e);e.parentNode=this;this.children.push(e);}
  getBoundingClientRect(){return {width:900,height:600};}
  addEventListener(name,fn){this["on"+name]=fn;}
  replaceChildren(...items){this.children=[...items];}
  setAttribute(k,v){this.attrs[k]=String(v);}
  add(e){this.append(e);}
}
const elements = Object.fromEntries(['detail','type','relation','stats','graph','empty','results','proposals','filters','query','reset','legend','zoom-in','zoom-out','fit','rotate','theme'].map(id=>[id,new Element(id)]));
const requests=[];
const frames=new Map();let frameId=0;
const payload={nodes:[{id:'one',title:'<script>inert</script>',type:'concept',content:'Evidence',content_file:'notes/one.md',source:'source:test',created:'today'},{id:'two',title:'Second',type:'note',content:'Other'}], edges:[{source:'one',target:'two',relation:'supports'}],types:[{name:'concept'},{name:'note'}],relations:[{name:'supports'}],proposals:[{id:'proposal',kind:'link',relation:'supports',reason:'Read evidence'}]};
const themeStorage=new Map();let systemThemeChange;
const sandbox={localStorage:{getItem:k=>themeStorage.get(k),setItem:(k,v)=>themeStorage.set(k,v)},matchMedia:()=>({matches:true,addEventListener:(_,fn)=>{systemThemeChange=fn;}}),document:{documentElement:new Element('html'),getElementById:id=>elements[id],createElement:tag=>new Element(tag),createElementNS:(_,tag)=>new Element(tag)},Option:function(text,value){this.textContent=text;this.value=value;},URLSearchParams,fetch:async url=>{requests.push(url);return {ok:true,json:async()=>payload};}};
elements.filters.reset=()=>{elements.query.value='';elements.type.value='';elements.relation.value='';};
vm.createContext(sandbox);
sandbox.requestAnimationFrame=callback=>{frames.set(++frameId,callback);return frameId;};
sandbox.cancelAnimationFrame=id=>frames.delete(id);
vm.runInContext(fs.readFileSync('web/app.js','utf8'),sandbox);
const settle=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 await settle();
 assert.equal(sandbox.document.documentElement.attrs['data-theme'],'dark');
 systemThemeChange({matches:false});assert.equal(elements.theme.value,'light');
 elements.theme.value='dark';elements.theme.onchange();
 assert.equal(themeStorage.get('mymem-theme'),'dark');
 systemThemeChange({matches:false});assert.equal(elements.theme.value,'dark');

 assert.equal(elements.stats.textContent,'2 captures · 1 connections');
 assert.equal(elements.results.children.length,2);
 assert.equal(elements.results.children[0].children[0].textContent,'<script>inert</script>');
 elements.results.children[0].onclick();
 assert.equal(elements.detail.children[0].textContent,'<script>inert</script>');
 assert.equal(elements.detail.children[2].textContent,'Evidence');
 assert.equal(elements.detail.children[3].textContent,'Open Markdown source');
 assert.equal(elements.detail.children[3].attrs.href,'/api/content?id=one');
 assert.equal(elements.proposals.children.length,1);
 // R7: real control handlers, explicit direction, cancel, error and retry.
 const edits=()=>Object.fromEntries(elements.detail.children.filter(e=>e.tag==='label').map(e=>[e.textContent,e.children[0]]));
 const button=text=>elements.detail.children.find(e=>e.tag==='button'&&e.textContent===text);
 let writes=[];const originalFetch=sandbox.fetch;
 sandbox.confirm=()=>false;
 sandbox.fetch=async(url,options)=>{if(options){writes.push({url,options});return {ok:false,json:async()=>({error:'Rejected write'})};}return originalFetch(url);};
 let fields=edits();fields.Reviewer.value='Alice';fields.Reason.value='Evidence';fields.Relation.value='supports';fields['Target capture'].value='two';
 await button('Delete node').onclick();assert.equal(writes.length,0);
 await button('Add edge').onclick();assert.equal(writes[0].url,'/api/edges');
 assert.deepEqual(JSON.parse(writes[0].options.body),{subject:'one',relation:'supports',target:'two',reason:'Evidence',reviewer:'Alice'});
 assert.equal(elements.detail.children.at(-1).textContent,'Rejected write');
 assert.equal(button('Add edge').disabled,false);
 sandbox.confirm=()=>true;
 sandbox.fetch=async(url,options)=>{if(options){writes.push({url,options});return {ok:true,json:async()=>({status:'deleted'})};}return originalFetch(url);};
 await button('Delete node').onclick();assert.equal(writes.at(-1).url,'/api/nodes/delete');
 sandbox.fetch=originalFetch;

 const groups=elements.graph.children.flatMap(c=>c.children).filter(c=>c.attrs.role==='button');
 groups.find(g=>g.attrs['aria-label']==='Second · note').onkeydown({key:'Enter',preventDefault(){},stopPropagation(){}});
 assert.equal(elements.detail.children[0].textContent,'Second');
 assert.equal(elements.graph.children.flatMap(c=>c.children).find(c=>c.tag==='path').attrs['marker-end'],'url(#arrow)');
 assert.notEqual(groups[0].attrs['data-depth'],groups[1].attrs['data-depth']);
 elements.fit.onclick();
 const before=groups[0].attrs.transform;
 elements.graph.onkeydown({key:'ArrowRight',preventDefault(){}});
 assert.notEqual(groups[0].attrs.transform,before);
 elements.fit.onclick();assert.equal(vm.runInContext('camera.zoom',sandbox),1);
 elements.rotate.onclick();assert.equal(frames.size,1);
 elements.rotate.onclick();assert.equal(frames.size,0);
 elements.rotate.onclick();assert.equal(frames.size,1);
 elements.rotate.onclick();assert.equal(frames.size,0);
 elements['zoom-in'].onclick();assert.equal(vm.runInContext('camera.zoom',sandbox),1.2);
 for(let i=0;i<100;i++)elements['zoom-in'].onclick();
 assert.equal(vm.runInContext('camera.zoom',sandbox),4);
 elements.results.children[0].onclick();
 assert.equal(elements.results.children[0].attrs['aria-pressed'],'true');
 elements.query.value='atomic writes';elements.type.value='concept';elements.relation.value='supports';
 elements.filters.onsubmit({preventDefault(){}});await settle();
 assert.equal(requests.at(-1),'/api/graph?q=atomic+writes&type=concept&relation=supports');
 elements.reset.onclick();await settle();assert.equal(elements.query.value,'');
 payload.nodes=[];payload.edges=[];payload.proposals=[];elements.reset.onclick();await settle();
 assert.equal(elements.empty.hidden,false);assert.equal(elements.results.children.length,0);
 let older; sandbox.fetch=()=>new Promise(resolve=>{older=resolve;});
 const oldRequest=vm.runInContext('load()',sandbox);
 sandbox.fetch=async()=>({ok:true,json:async()=>({...payload,nodes:[{id:'latest',title:'Latest',type:'note'}]})});
 await vm.runInContext('load()',sandbox);
 older({ok:true,json:async()=>payload});await oldRequest;
 assert.equal(elements.stats.textContent,'1 captures · 0 connections');
 payload.nodes=[{id:'self',title:'Self',type:'note'}];payload.edges=[{source:'self',target:'self',relation:'supports'}];
 sandbox.fetch=async()=>({ok:true,json:async()=>payload});await vm.runInContext('load()',sandbox);
 assert.match(elements.graph.children.flatMap(c=>c.children).find(c=>c.tag==='path').attrs.d,/ C /);
 sandbox.fetch=async()=>({ok:false});elements.reset.onclick();await settle();
 assert.equal(elements.stats.textContent,'Unable to load knowledge graph');
 // Fresh contexts check invalid saved values and unavailable storage at startup/change.
 for(const saved of ['light','dark','invalid','blocked']){
  const root=new Element('html');
  const testContext={...sandbox,document:{...sandbox.document,documentElement:root},
   localStorage:{getItem(){if(saved==='blocked')throw Error('blocked');return saved;},setItem(){throw Error('blocked');}},
   matchMedia:()=>({matches:true})};
  vm.runInNewContext(fs.readFileSync('web/app.js','utf8'),testContext);
  assert.equal(root.attrs['data-theme'],saved==='light'?'light':'dark');
  elements.theme.value='light';elements.theme.onchange();assert.equal(root.attrs['data-theme'],'light');
 }
 console.log('Viewer behavior checks passed (DOM fixture; browser QA outstanding).');
})().catch(e=>{console.error(e);process.exitCode=1;});
