// Exercise the real application startup and selections without a browser dependency.
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";

class Element {
 get lastChild(){return this.children.at(-1)}
 children=[];listeners={};style={setProperty(){}};dataset={};classList={add(){},toggle(){}};
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this[k]=v}
 addEventListener(type,fn){this.listeners[type]=fn}
 checkValidity(){return true}
 closest(){return null}
 *walk(){yield this;for(const child of this.children)if(child instanceof Element)yield* child.walk()}
}
test("calculator routes and treatment selections render with real data",{timeout:10000},async()=>{
 const app=new Element(),search=new Element(),win=new Element();
 const ready=Promise.withResolvers();
 win.addEventListener=(type,fn)=>{
  win.listeners[type]=fn;
  if(type==="hashchange")ready.resolve();
 };
 globalThis.document=Object.assign(new Element(),{
  createElement:()=>new Element(),createElementNS:()=>new Element(),
  querySelector:s=>s==="#app"?app:s==="#search"?search:null,querySelectorAll:()=>[]
 });
 globalThis.window=Object.assign(win,{scrollTo(){}});
 globalThis.location={hash:"#tools"};
 globalThis.fetch=async url=>({ok:true,json:async()=>JSON.parse(await readFile(url,"utf8"))});
 await import("../website/app.mjs");
 await ready.promise;
 const routes=JSON.parse(await readFile(new URL("./fixtures/calculator-routes.json",import.meta.url)));
 const byClass=(name,root=app)=>[...root.walk()].filter(n=>n.className?.split(" ").includes(name));
 const valid=route=>{
  for(const node of app.walk())assert.doesNotMatch(node.textContent??"",/NaN|undefined|Infinity|Catalog unavailable/,route);
 };
 for(const [route,kind] of Object.entries(routes)){
  location.hash="#"+route;
  win.listeners.hashchange();
  valid(route);
  if(kind==="information"){
   assert.ok([...app.walk()].some(n=>n.textContent==="Overdose"),route);
   assert.equal(byClass("calculator").length,0);
   continue;
  }
  assert.ok(byClass("calculator").length,route);
  const level=Number(route.split("/")[2]);
  if(level)assert.equal(byClass("treatment-severity-option")[level-1]?.["aria-pressed"],"true",route);
  if(kind!=="treatment"){
   const heading=kind==="sleep"?"Sleep & energy drink calculator":"Surgery calculator";
   assert.ok([...app.walk()].some(n=>n.textContent===heading),route);
   continue;
  }
  // The grid is rebuilt on selection. Always use the current event target.
  const options=()=>byClass("treatment-candidate-available");
  const count=options().length;
  assert.ok(count>0,route);
  for(let i=0;i<count;i++){
   const tile=options()[i];
   tile.listeners.click({target:tile});
   assert.equal(options()[i]["aria-pressed"],"true",route);
   const [results]=byClass("treatment-results");
   assert.ok(results&&byClass("metric",results).length,route);
   valid(route);
  }
 }
});
