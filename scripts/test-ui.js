// UI logic tests in a small simulated DOM. This is not a browser/rendering test.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'html/index.html'), 'utf8');
const jsonBlock = id => html.match(new RegExp(`<script id="${id}" type="application/json">([\\s\\S]*?)<\\/script>`))[1];
const source = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)][0][1];
const elements = new Map();
class Element {
 constructor(id) { this.id=id;this.innerHTML='';this.textContent='';this.value='';this.hidden=false;this.dataset={};this.attrs={};this.listeners={};this.open=false;this.style={setProperty(){}};this.classList={toggle(){}}; }
 addEventListener(name, fn) { this.listeners[name]=fn; }
 setAttribute(key, value) { this.attrs[key]=value; }
 removeAttribute(key) { delete this.attrs[key]; }
 showModal() { this.open=true; }
 close() { this.open=false;this.listeners.close?.(); }
 click() { this.clicked=true;this.listeners.click?.({target:this}); }
}
function element(id) { if(!elements.has(id))elements.set(id,new Element(id));return elements.get(id); }
element('project-data').textContent=jsonBlock('project-data');
element('project-docs').textContent=jsonBlock('project-docs');
const groups = {
 '.nav button':['cards','roles','rules','review','sources'].map(v=>Object.assign(new Element(v),{dataset:{page:v}})),
 '[data-type]':['','event','attack','defense'].map(v=>Object.assign(new Element(v),{dataset:{type:v}})),
 '[data-doc]':['rules','catalog','roles','visual','production','audit','quick','playtest'].map(v=>Object.assign(new Element(v),{dataset:{doc:v}}))
};
const storage=new Map();let printCalls=0;
const context=vm.createContext({document:{getElementById:element,querySelector:element,querySelectorAll:q=>groups[q]||[],addEventListener(){},createElement:tag=>new Element(tag)},structuredClone,localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v)},console,Date,Blob,URL:{createObjectURL:()=> 'blob:test',revokeObjectURL(){}},setTimeout:()=>0,clearTimeout(){},confirm:()=>true,window:{print:()=>printCalls++}});
const run = js => vm.runInContext(js,context);
new vm.Script(source).runInContext(context);
async function main(){
 assert.equal(run('filtered().length'),24);
 assert.equal((element('gallery').innerHTML.match(/class="card-item"/g)||[]).length,24);
 run("state.type='attack';renderGallery()");assert.equal(run('filtered().length'),8);
 run("state.q='a003';renderGallery()");assert.equal(run('filtered()[0].id'),'A003');
 run("state.q='not-a-card';renderGallery()");assert.equal(element('empty').hidden,false);
 run("setPage('roles');state.faction='Google';renderGallery()");assert.equal(run('filtered().length'),2);
 run("state.q='flash';renderGallery()");assert.equal(run('filtered()[0].id'),'R008');
 run("setPage('cards');openCard('E003')");assert.equal(element('card-dialog').open,true);assert.match(element('modal-detail').innerHTML,/前進 1 格/);
 assert.match(element('modal-face').innerHTML,/自己的跑道前進 1 格/);
 run("openCard('R001')");assert.match(element('modal-face').innerHTML,/多模態協作/);assert.match(element('modal-face').innerHTML,/每個自己的回合限一次/);
 run("openCard('E003')");
 run('state.modalBack=true;renderModalFace()');assert.match(element('modal-face').innerHTML,/共用牌背面/);
 assert.equal(run('face(DATA.cards[0],true)===face(DATA.cards[12],true)'),true,'Shared backs must be identical');
 assert.equal(run('face(DATA.cards[24],true)===face(DATA.cards[31],true)'),true,'Role backs must be identical');
 run("review.items.E003.status='approved';review.items.E003.comment='test';persist();state.status='approved';renderGallery()");
 assert.equal(run('filtered().length'),1);assert.equal(element('review-count').textContent,'1 / 32');assert.equal(storage.size,1);
 assert.throws(()=>run("validReview({...review,version:'old'})"));
 assert.throws(()=>run("validReview({...review,items:{}})"));
 assert.throws(()=>run("validReview({...review,sections:{}})"));
 assert.throws(()=>run("const bad=structuredClone(review);bad.items.E001.status='bogus';validReview(bad)"));
 run("setPage('cards')");element('print-quantity').value='copies';element('print-face').value='front';element('print-cards').click();
 assert.equal((element('print-area').innerHTML.match(/class="card-face"/g)||[]).length,72);assert.equal(printCalls,1);
 element('print-face').value='back';element('print-cards').click();assert.equal((element('print-area').innerHTML.match(/共用牌背面/g)||[]).length,72);
 run("setPage('roles')");element('print-face').value='front';element('print-cards').click();assert.equal((element('print-area').innerHTML.match(/class="card-face"/g)||[]).length,8);
 element('print-manual').click();assert.match(element('print-area').innerHTML,/遊戲規則草案/);
 for(const [key,expected] of [['audit',/T38/],['quick',/團隊防線/],['playtest',/實際結束/]]){
  const button=groups['[data-doc]'].find(b=>b.dataset.doc===key);
  element('doc-tabs').listeners.click({target:{closest:()=>button}});
  assert.match(element('document').innerHTML,expected);
  assert.equal(button.attrs['aria-pressed'],'true');
  element('print-manual').click();assert.match(element('print-area').innerHTML,expected);
 }
 // Import is transactional: invalid data does not replace current draft.
 const previous=run('JSON.stringify(review)');
 await element('import-file').listeners.change({target:{files:[{size:10,text:async()=>'{"project":"wrong"}'}],value:'x'}});
 assert.equal(run('JSON.stringify(review)'),previous);assert.match(element('import-result').textContent,/匯入失敗/);
 const exported=run('JSON.stringify(review)');
 await element('import-file').listeners.change({target:{files:[{size:exported.length,text:async()=>exported}],value:'x'}});
 assert.match(element('import-result').textContent,/匯入成功/);
 element('export-review').click();
 run("review=structuredClone(DATA.checks);persist();renderCount()");assert.equal(element('review-count').textContent,'0 / 32');
 console.log('PASS: simulated DOM: filters/search/empty state, roles/factions, modal details, identical backs.');
 console.log('PASS: simulated DOM: review persistence, invalid imports rejected, valid import/export handlers.');
 console.log('PASS: simulated DOM: 72 shared / 8 role print expansion, sample effect summaries, manual selection.');
 console.log('PASS: simulated DOM: audit / quick reference / playtest tab selection and corresponding manual print content.');
 console.log('LIMIT: actual browser layout, download delivery, print dialog and physical sizes unverified.');
}
main().catch(e=>{console.error(e);process.exitCode=1;});
