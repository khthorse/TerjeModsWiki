// Inventory only. The private render handoff retains source paths outside Git.
import fs from "node:fs"
import path from "node:path"
import {catalogue} from "../website/crafting-pages.mjs"
const read=p=>JSON.parse(fs.readFileSync(p,"utf8"))
const [index,queue]=process.argv.slice(2)
if(!queue||!path.relative(".",queue).startsWith(".."+path.sep))
  throw Error("Pass private Asset Studio index and queue paths outside the repository")
const {classes}=read(index)
const items=read("data/item-catalog.raw.json").entries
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
  const props={},seen=new Set()
  for(let key=id;Object.hasOwn(classes,key)&&!seen.has(key);key=classes[key].parent){
    seen.add(key)
    for(const [k,v] of Object.entries(classes[key].props))props[k.toLowerCase()]??=v
  }
  if(!props.model||id.endsWith("_Base")){unresolved.push(id);continue}
  const appearance={model:props.model,textures:props.hiddenselectionstextures||[],materials:props.hiddenselectionsmaterials||[],selections:props.hiddenselections||[]}
  const hash=JSON.stringify(appearance).toLowerCase()
  if(!groups.has(hash))groups.set(hash,{...appearance,ids:[]})
  groups.get(hash).ids.push(id)
}
const jobs=[...groups.values()]
const batches=[]
for(let i=0;i<jobs.length;i+=12)batches.push(jobs.slice(i,i+12))
fs.writeFileSync(queue,JSON.stringify({status:"private candidates pending dependency, rights and visual checks",batches,unresolved},null,2))
const report={registeredReferences:ids.size,supplemental:[...priority].filter(id=>!ids.has(id)),
  approved,unresolved,batches:batches.map(batch=>batch.map(job=>job.ids))}
fs.writeFileSync("data/crafting-assets.json",JSON.stringify(report,null,2)+"\n")
console.log(ids.size,report.supplemental.length,approved.length,unresolved.length,jobs.length,batches.length)
