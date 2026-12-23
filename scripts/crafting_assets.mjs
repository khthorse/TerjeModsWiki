// Synchronize public class identifiers and editorial metadata only. The private render handoff retains source paths outside Git.
import fs from "node:fs"
import path from "node:path"
import {catalogue} from "../website/crafting-pages.mjs"
const read=p=>JSON.parse(fs.readFileSync(p,"utf8"))
const [index,queue]=process.argv.slice(2)
if(!queue||!path.relative(".",queue).startsWith(".."+path.sep))
  throw Error("Pass private Asset Studio index and queue paths outside the repository")
const {classes}=read(index)
const catalog=read("data/item-catalog.raw.json")
const items=catalog.entries
const rows=catalogue(read("data/crafting.json"),read("research/crafting-reviewed.json"),items,read("data/skills.raw.json"))
const priority=new Set([...Object.keys(read("data/survival-tools.json").items),..."Stone SmallStone Bone Rag BurlapSack Rope Worm Bait LongWoodenStick WoodenStick SharpWoodenStick Firewood Bark_Oak Bark_Birch Bark_Palm Fireplace HandDrillKit PetrolLighter Matchbox".split(" "),...rows.filter(r=>r.category==="Fishing").flatMap(r=>r.outputs)])
const ids=new Set(rows.flatMap(r=>[...r.inputs,...r.outputs,...r.r.tools]))
const approved=[],unresolved=[],groups=new Map()
for(const id of new Set([...priority,...ids])){
  const item=items.find(i=>i.id===id)
  if(item?.presentation?.thumbnail?.status==="verified"&&item.presentation.model?.status==="verified"){
    approved.push(id)
    continue
  }
  const props=properties(id)
  if(!props.model||id.endsWith("_Base")){unresolved.push(id);continue}
  const appearance={model:props.model,textures:props.hiddenselectionstextures||[],materials:props.hiddenselectionsmaterials||[],selections:props.hiddenselections||[]}
  const hash=JSON.stringify(appearance).toLowerCase()
  if(!groups.has(hash))groups.set(hash,{...appearance,ids:[]})
  groups.get(hash).ids.push(id)
}
function properties(id){
  const props={},seen=new Set()
  for(let key=id;Object.hasOwn(classes,key)&&!seen.has(key);key=classes[key].parent){
    seen.add(key)
    for(const [k,v] of Object.entries(classes[key].props))props[k.toLowerCase()]??=v
  }
  return props
}

// Expand bounded appearance families only. ItemBook is a generic recipe
// selector, not a request to import the entire vanilla library.
const variants={}
const children=new Map()
for(const [id,{parent}] of Object.entries(classes)){
  if(!children.has(parent))children.set(parent,[])
  children.get(parent).push(id)
}
function concreteChildren(id){
  const pending=new Set([id]), out=[]
  for(const parent of pending)for(const child of children.get(parent)||[]){
    if(pending.has(child))continue
    pending.add(child)
    const props=properties(child)
    if(props.scope==2&&props.model)out.push(child)
  }
  return out.sort()
}
const fishing=new Set(rows.filter(r=>r.category==="Fishing").flatMap(r=>[...r.inputs,...r.outputs]))
const tools=read("data/survival-tools.json").items
function categories(id){
  const tags=["Crafting"]
  if(priority.has(id))tags.push("First hour")
  if(fishing.has(id)||/Hook$|FishingRod$|FishTrap$|^(Worm|Bait)$/.test(id))tags.push("Fishing")
  if(tools[id]?.knifeTag||/Knife|Bayonet|Saw$|Axe$|Machete|Cleaver|Hatchet/.test(id))tags.push("Cutting tools")
  if(/Bag|Sack|Case|Chest|Crate|Barrel|Bottle|Canteen|Waterskin|Pouches/.test(id))tags.push("Storage")
  if(/Stick|Bark|Stone$|^Bone$|Rope|Sack|Wire|Pelt|Leather|Plank|Log$|Firewood|Nail$|Tape|Netting|Paper|Strip|Feather|Guts/.test(id))tags.push("Materials")
  if(/Meat|Fillet|Can$|Fireplace|Cooking|Pot|Cauldron|Lard|Pumpkin|Tomato|Zucchini|Pepper|^Carp$|^Catfish$|Mackerel|Pollock|Trout/.test(id))tags.push("Cooking")
  return tags
}
const existing=new Map(items.map(i=>[i.id,i]))
const references=new Map()
for(const {ids} of groups.values())for(const selector of ids){
  if(properties(selector).scope!=2&&(/_ColorBase$/i.test(selector)||selector==="Spear")){
    variants[selector]=concreteChildren(selector)
  }
  for(const id of variants[selector]||[selector]){
    if(properties(id).scope!=2)continue
    if(!references.has(id))references.set(id,[])
    references.get(id).push(selector)
  }
}
for(const [id,selectors] of references){
  const parent=classes[id].parent
  const row=existing.get(id)||{id,vanilla_class:true,parent,inheritance:[parent],scope:2,
    category:"Crafting",wiki_section:"crafting",name:id.replaceAll("_"," ").replace(/([a-z])([A-Z])/g,"$1 $2"),
    name_status:"Class identifier",raw_config:{},quantity:{},pharmacology:{route:null,channels:[]}}
  row.asset_categories=categories(id)
  row.recipe_selectors=selectors
  if(!existing.has(id))items.push(row)
}
fs.writeFileSync("data/item-catalog.raw.json",JSON.stringify(catalog,null,2)+"\n")
const differences=read("data/vanilla-differences.json")
const stock=new Set(items.map(i=>i.id))
for(const entry of differences.entries)entry.catalog=entry.items.filter(id=>stock.has(id))
fs.writeFileSync("data/vanilla-differences.json",JSON.stringify(differences,null,2)+"\n")
const jobs=[...groups.values()]
const batches=[]
for(let i=0;i<jobs.length;i+=12)batches.push(jobs.slice(i,i+12))
fs.writeFileSync(queue,JSON.stringify({status:"private candidates pending dependency, rights and visual checks",batches,unresolved},null,2))
const report={registeredReferences:ids.size,supplemental:[...priority].filter(id=>!ids.has(id)),
  approved,unresolved,variants,batches:batches.map(batch=>batch.map(job=>job.ids))}
fs.writeFileSync("data/crafting-assets.json",JSON.stringify(report,null,2)+"\n")
console.log(ids.size,report.supplemental.length,approved.length,unresolved.length,jobs.length,batches.length)
