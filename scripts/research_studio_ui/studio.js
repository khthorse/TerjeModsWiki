"use strict";
const $ = id => document.getElementById(id);
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = String(text);
  if (cls) node.className = cls;
  return node;
};
const show = value => value === undefined || value === null ? "Unavailable" :
  typeof value === "string" ? value : JSON.stringify(value);
const json = value => el("pre", JSON.stringify(value, null, 2));
const note = (text, warning=false) => el("p", text, warning?"warning":"muted");
function details(label, body, open=false) {
  const d=el("details"); d.open=open; d.append(el("summary",label),body); return d;
}
function heading(parent,label) { parent.append(el("h3",label)); }
function entry(parent,title,sub) {
  const d=el("div",null,"entry"); d.append(el("strong",title));
  if(sub) d.append(el("p",sub,"muted"));
  parent.append(d); return d;
}
async function api(path, params={}) {
  const res=await fetch("/api/"+path+"?"+new URLSearchParams(params), {cache:"no-store"});
  const data=await res.json();
  if(!res.ok) throw new Error(data.error||"Request failed");
  return data;
}
let current=null, tab="properties", searchSeq=0, itemSeq=0, timer;
let panel=$("panel");
async function search() {
  const seq=++searchSeq;
  const q=$("search").value.trim();
  $("search-status").textContent=q?"Searching…":"Enter an item class or substring.";
  $("results").replaceChildren();
  if(!q) return;
  try {
    const r=await api("search",{q});
    if(seq!==searchSeq) return;
    $("search-status").textContent=r.matches.length+" matches"+(r.matches.length===r.limit?" (limit reached)":"")+" · includes base classes";
    for(const row of r.matches) {
      const b=el("button",row.name||row.item);
      if(row.name && row.name!==row.item) b.append(el("small",row.item));
      b.title=row.path; b.addEventListener("click",()=>loadItem(row.item));
      const li=el("li"); li.append(b); $("results").append(li);
    }
  } catch(e) { if(seq===searchSeq) $("search-status").textContent=e.message; }
}
async function loadItem(id) {
  const seq=++itemSeq;
  current=null;
  $("item-title").textContent=id;
  $("item-subtitle").textContent="Loading indexed evidence…";
  $("tabs").hidden=true; $("export").hidden=true; $("stats").replaceChildren(); panel.replaceChildren();
  try {
    const result=await api("item",{id});
    if(seq!==itemSeq) return;
    current=result;
    $("item-title").textContent=result.summary.catalogue_name||id;
    $("item-subtitle").textContent=id+" · "+result.summary.config.status;
    $("tabs").hidden=false; $("export").hidden=false;
    const props=result.summary.config.properties||{};
    const stats=[
      ["Maximum health",props["DamageSystem/GlobalHealth/Health/hitpoints"]?.value],
      ["Weight (config)",props.weight?.value],
      ["Inventory dimensions",props.itemSize?.value?.join(" × ")],
      ["Exact recipe references",result.summary.exact_recipe_candidates]
    ];
    for(const [label,value] of stats) {
      const card=el("div",null,"stat");
      card.append(el("strong",show(value)),el("small",label)); $("stats").append(card);
    }
    setTab(tab);
  } catch(e) { if(seq===itemSeq) $("item-subtitle").textContent=e.message; }
}
function propertyTable(record) {
  const t=el("table");
  const header=el("tr");
  for(const title of ["Property","Resolved value","Evidence / status"]) header.append(el("th",title));
  const thead=el("thead"); thead.append(header); t.append(thead);
  const tbody=el("tbody"); t.append(tbody);
  for(const [key,p] of Object.entries(record.properties||{}).sort(([a],[b])=>a.localeCompare(b))) {
    const row=el("tr"), cell=el("td");
    const status=p.status+(p.inherited?" · inherited":"");
    cell.append(el("div",status),el("div",p.declaring||"","source"));
    if(p.history?.length) cell.append(details("History ("+p.history.length+")",json(p.history)));
    row.append(el("td",key),el("td",show(p.value)),cell); tbody.append(row);
  }
  return t;
}
function properties(root,p) {
  if(p.config.status!=="resolved_record") {
    root.append(note("Configuration: "+p.config.status,true),json(p.config)); return;
  }
  root.append(note("Resolved local configuration. Ancestry completeness: "+show(p.config.record.complete)+". Missing values are not engine defaults."));
  heading(root,"Root properties"); root.append(propertyTable(p.config.record));
  heading(root,"Nested configuration blocks");
  for(const [name,record] of Object.entries(p.config.nested)) {
    const d=el("details"); d.append(el("summary",name+" · "+Object.keys(record.properties||{}).length+" properties"));
    d.addEventListener("toggle",()=>{if(d.open && d.children.length===1)d.append(propertyTable(record));});
    root.append(d);
  }
}
function classNode(name,edges,seen) {
  const d=el("details"), s=el("summary",name); d.append(s);
  if(seen.has(name)) {d.append(note("Inheritance cycle candidate.",true));return d;}
  const body=el("div"); d.append(body);
  const load=el("button","Inspect declarations & members");body.append(load);
  const result=el("div");body.append(result);
  load.addEventListener("click",async()=>{
    load.disabled=true; result.replaceChildren(note("Loading…"));
    try {
      const r=await api("class",{name}); result.replaceChildren();
      result.append(details("Class declarations ("+r.declarations.length+")",json(r.declarations)));
      const methods=r.members.filter(m=>m.kind==="method");
      for(const method of [...new Set(methods.map(m=>m.name))].sort()) {
        const b=el("button",method), row=el("div",null,"entry"), dest=el("div");
        row.append(b,dest); result.append(row);
        b.addEventListener("click",async()=>{
          b.disabled=true;
          try { dest.replaceChildren(json(await api("method",{owner:name,name:method}))); }
          catch(e){dest.replaceChildren(note(e.message,true));}
          finally {b.disabled=false;}
        });
      }
      result.append(details("Other members",json(r.members.filter(m=>m.kind!=="method"))));
    } catch(e) { result.replaceChildren(note(e.message,true)); }
    finally {load.disabled=false;}
  });
  const next=new Set(seen); next.add(name);
  for(const parent of [...new Set(edges.filter(e=>e.child===name).map(e=>e.parent))]) {
    const child=el("div",null,"tree");child.append(classNode(parent,edges,next));body.append(child);
  }
  return d;
}
function inheritance(root,p) {
  heading(root,"Configuration inheritance");
  const chain=p.config.record?.chain||[];
  if(!chain.length) root.append(note("No resolved configuration chain."));
  for(const name of chain) {
    const row=el("div",null,"entry");row.append(el("strong",name));root.append(row);
  }
  heading(root,"Script inheritance");
  root.append(note(p.script_link.scope||"No script link"));
  const gaps=p.script_link.ancestry?.gaps||[];
  for(const gap of gaps)root.append(note(gap.class+": "+gap.reason,true));
  if(p.script_link.linked_class) {
    const tree=classNode(p.script_link.linked_class,p.script_link.inheritance_edges||[],new Set());
    tree.open=true; root.append(tree);
  }
}
function recipes(root,p) {
  root.append(note("Recipe references are candidates, including exact selectors. Conditions, quantities and tool checks may restrict eligibility."));
  for(const exact of [true,false]) {
    const rows=p.recipes.filter(r=>r.matches.some(m=>m.relation==="exact")===exact);
    heading(root,(exact?"Exact selectors":"Ancestor-only selectors")+" ("+rows.length+")");
    for(const r of rows) {
      const row=entry(root,r.recipe,r.state||"Registration state unavailable");
      row.append(el("p",r.matches.map(m=>m.role+": "+m.identifier+" ("+m.relation+")").join(" · ")));
      row.append(details("Recipe evidence",json({record:r,declarations:p.recipe_declarations[r.recipe]})));
    }
  }
}
function actions(root,p) {
  root.append(note("A lexical registration or removal does not establish an available action. Item properties, targets, settings and runtime overrides can change eligibility.",true));
  for(const [label,filter] of [
    ["Direct registrations",r=>r.action&&r.target==="AddAction"&&r.relationship==="linked_class"],
    ["Inherited registrations",r=>r.action&&r.target==="AddAction"&&r.relationship==="script_ancestor"],
    ["Removal candidates",r=>r.action&&r.target==="RemoveAction"],
    ["Unresolved arguments",r=>!r.action]
  ]) {
    const rows=p.actions.filter(filter);heading(root,label+" ("+rows.length+")");
    for(const r of rows) {
      const row=entry(root,r.action||r.args,r.owner+"."+r.method);
      row.append(el("div",r.source+" · "+r.path+":"+r.line,"source"));
      row.append(details("Registration evidence",json(r)));
      if(r.action) row.append(details("Action class declarations",json(p.action_declarations[r.action])));
    }
  }
}
function skills(root,p) {
  root.append(note("Broad lexical references include shared item ancestors and related recipes/actions. A listed skill or setting may be unrelated to the item's actual use.",true));
  heading(root,"Skill perk candidates");
  for(const [id,perk] of Object.entries(p.perk_candidates))root.append(details(id,json(perk)));
  heading(root,"Modifier candidates");
  for(const [id,m] of Object.entries(p.modifier_candidates))root.append(details(id,json(m)));
  heading(root,"Setting candidates");
  for(const r of p.setting_candidates)root.append(details((r.id||r.symbol)+" · default "+show(r.default),json(r)));
  root.append(details("Unresolved symbols",json({settings:p.unresolved_setting_symbols,perks:p.unresolved_perk_or_modifier_ids})));
}
function source(root,p) {
  heading(root,"Snapshot provenance");root.append(json({source_revisions:current.source_revisions,config_snapshot:current.config_snapshot,scope:current.scope}));
  heading(root,"Script class declarations");root.append(json(p.script_link.ancestry?.declarations||[]));
  heading(root,"Related lexical references");
  for(const kind of ["xp","setting","perk_or_modifier","config"]) {
    const rows=p.related_references.filter(r=>r.kind===kind);
    root.append(details(kind+" ("+rows.length+")",json(rows)));
  }
  if(p.existing_survival_fixture)root.append(details("Existing survival fixture",json(p.existing_survival_fixture)));
  if(p.catalogue_entry)root.append(details("Existing catalogue entry",json(p.catalogue_entry)));
}
const views={properties,inheritance,recipes,actions,skills,source};
function setTab(value) {
  tab=value;
  for(const b of $("tabs").querySelectorAll("button"))b.setAttribute("aria-pressed",String(b.dataset.tab===value));
  panel.replaceChildren();
  if(current) views[value](panel,current.evidence);
}
$("tabs").addEventListener("click",e=>{if(e.target.dataset.tab)setTab(e.target.dataset.tab);});
$("search").addEventListener("input",()=>{++searchSeq;clearTimeout(timer);timer=setTimeout(search,220);});
$("export").addEventListener("click",()=>{
  if(!current)return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(current,null,2)],{type:"application/json"}));
  const a=el("a");a.href=url;a.download=current.summary.item+"-research.json";a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
});
api("info").then(info=>{
  $("status").textContent=info.config.root_records.toLocaleString()+" root classes · "+info.config.records.toLocaleString()+" config records";
  $("provenance").textContent=JSON.stringify(info,null,2);
}).catch(e=>{$("status").textContent=e.message;$("status").className="error";});
