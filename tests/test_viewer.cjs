// R7: actual viewer code, minimal DOM fixture; this is not browser rendering QA.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
class Element {
  constructor(tag) {this.tag=tag;this.children=[];this.attrs={};this.value='';this.textContent='';}
  append(e){this.children.push(e);}
  replaceChildren(...items){this.children=[...items];}
  setAttribute(k,v){this.attrs[k]=String(v);}
  add(e){this.append(e);}
}
const elements = Object.fromEntries(['detail','type','relation','stats','graph','empty','results','proposals','filters','query','reset'].map(id=>[id,new Element(id)]));
const requests=[];
const payload={nodes:[{id:'one',title:'<script>inert</script>',type:'concept',content:'Evidence',content_file:'notes/one.md',source:'source:test',created:'today'},{id:'two',title:'Second',type:'note',content:'Other'}], edges:[{source:'one',target:'two',relation:'supports'}],types:[{name:'concept'},{name:'note'}],relations:[{name:'supports'}],proposals:[{id:'proposal',kind:'link',relation:'supports',reason:'Read evidence'}]};
const sandbox={document:{getElementById:id=>elements[id],createElement:tag=>new Element(tag),createElementNS:(_,tag)=>new Element(tag)},Option:function(text,value){this.textContent=text;this.value=value;},URLSearchParams,fetch:async url=>{requests.push(url);return {ok:true,json:async()=>payload};}};
elements.filters.reset=()=>{elements.query.value='';elements.type.value='';elements.relation.value='';};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync('web/app.js','utf8'),sandbox);
const settle=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 await settle();
 assert.equal(elements.stats.textContent,'2 captures · 1 connections');
 assert.equal(elements.results.children.length,2);
 assert.equal(elements.results.children[0].children[0].textContent,'<script>inert</script>');
 elements.results.children[0].onclick();
 assert.equal(elements.detail.children[0].textContent,'<script>inert</script>');
 assert.equal(elements.detail.children[2].textContent,'Evidence');
 assert.equal(elements.detail.children[3].textContent,'Open Markdown source');
 assert.equal(elements.detail.children[3].attrs.href,'/api/content?id=one');
 assert.equal(elements.proposals.children.length,1);
 const groups=elements.graph.children.filter(c=>c.tag==='g');
 groups[1].onkeydown({key:'Enter',preventDefault(){}});
 assert.equal(elements.detail.children[0].textContent,'Second');
 assert.equal(elements.graph.children.find(c=>c.tag==='line').attrs['marker-end'],'url(#arrow)');
 elements.query.value='atomic writes';elements.type.value='concept';elements.relation.value='supports';
 elements.filters.onsubmit({preventDefault(){}});await settle();
 assert.equal(requests.at(-1),'/api/graph?q=atomic+writes&type=concept&relation=supports');
 elements.reset.onclick();await settle();assert.equal(elements.query.value,'');
 payload.nodes=[];payload.edges=[];payload.proposals=[];elements.reset.onclick();await settle();
 assert.equal(elements.empty.hidden,false);assert.equal(elements.results.children.length,0);
 sandbox.fetch=async()=>({ok:false});elements.reset.onclick();await settle();
 assert.equal(elements.stats.textContent,'Unable to load knowledge graph');
 console.log('Viewer behavior checks passed (DOM fixture; browser QA outstanding).');
})().catch(e=>{console.error(e);process.exitCode=1;});
