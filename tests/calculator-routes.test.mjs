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
test("calculator routes and treatment selections render with real data",async()=>{
 const app=new Element(),search=new Element(),win=new Element();
 globalThis.document=Object.assign(new Element(),{
  createElement:()=>new Element(),createElementNS:()=>new Element(),
  querySelector:s=>s==="#app"?app:s==="#search"?search:null,querySelectorAll:()=>[]
 });
 globalThis.window=Object.assign(win,{scrollTo(){}});
 globalThis.location={hash:"#tools"};
 globalThis.fetch=async url=>({ok:true,json:async()=>JSON.parse(await readFile(url,"utf8"))});
 await import("../website/app.mjs");
 for(let n=0;n<100&&!win.listeners.hashchange&&!app.children.length;n++)await new Promise(r=>setTimeout(r,20));
 assert.ok(win.listeners.hashchange,app.children.map(c=>c.textContent).join(" "));
 const nodes=()=>[...app.walk()];
 for(const route of ["tools","procedures","condition/bullet_wound","condition/influenza/3",
  "condition/food_poisoning/3","condition/radiation/3","condition/sepsis/2","condition/hematoma",
  "condition/concussion","condition/mind/5","condition/sleep/5","condition/overdose/3"]){
  location.hash="#"+route;
  win.listeners.hashchange();
  assert.ok(nodes().some(n=>n.className?.split(" ").includes("calculator")),route);
  const options=()=>nodes().filter(n=>n.role==="button"&&n.className?.includes("treatment-candidate"));
  if(route==="condition/food_poisoning/3")assert.ok(options().length>0);
  for(let i=0;i<options().length;i++){
   const tile=options()[i];
   tile.listeners.click({target:tile});
   assert.ok(nodes().some(n=>n.className==="metric"),route);
   assert.ok(!nodes().some(n=>/NaN|Infinity/.test(n.textContent)),route);
  }
 }
});
