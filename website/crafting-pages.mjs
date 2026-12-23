import {lookup} from "../tools/crafting.mjs"
import {prep,capacity,progression,dig} from "./fishing-reference.mjs"

function el(tag,text,cls){
  const node=document.createElement(tag)
  if(text!=null)node.textContent=text
  if(cls)node.className=cls
  return node
}
function link(text,href){
  const node=el("a",text)
  node.href=href
  return node
}
function table(root,headers,rows){
  const wrap=el("div",null,"craft-scroll"), t=el("table")
  for(const row of [headers,...rows]){
    const tr=el("tr")
    for(const text of row)tr.append(el(row===headers?"th":"td",text))
    t.append(tr)
  }
  wrap.append(t)
  root.append(wrap)
}
const words=id=>id.replace(/_/g," ").replace(/([a-z])([A-Z])/g,"$1 $2")
const normalize=text=>text.toLowerCase().replace(/[^a-z0-9]/g,"")
const categories={fish:"Fishing",surv:"Survival",survival:"Survival",decraft:"Disassembly",hunt:"Hunting",farm:"Farming"}
const essentials="CraftStoneKnife CraftBoneKnife CraftRag CraftRagRope CraftGutsRope CraftCourierBag CraftImprovisedBag CraftFishingRod CraftWoodenHook CraftBoneHook PrepareCarp CraftFireplace SharpenLongStick SharpenMelee".split(" ")
export function catalogue(db,review,items,skills){
  const names=new Map(items.map(i=>[i.id,i.name]))
  const describe=id=>{
    const [s,p]=id.split(":"), skill=skills.skills.find(x=>x.id===s)
    return skill?.displayNameEn+" · "+(skill?.perks.find(x=>x.id===p)?.displayNameEn||p)
  }
  return lookup(db,review,items,{state:"registered"}).map(id=>{
    const r=db.recipes[id], note=review[id]||{}
    const slots=r.inputs.map((a,i)=>note.selectors?.[i]||a)
    const outputs=[...r.outputs,...r.spawns,...(note.outputs||[])]
    const label=note.label||words(id), category=categories[r.category]||words(r.category)
    const inputs=slots.flat(), perks=r.perks.map(describe)
    const search=normalize([id,label,category,...inputs,...outputs,...r.tools,...perks,...r.perks,
      ...[...inputs,...outputs].map(x=>names.get(x))].join(" "))
    return {id,r,note,slots,inputs,outputs,label,category,perks,search}
  })
}
const recipeLink=row=>link(row.label,"#crafting/"+row.id)
export function showCrafting(root,key,[db,review,tools],items,skills,thumbnail){
  const rows=catalogue(db,review,items,skills)
  const nav=el("nav",null,"quick-actions")
  nav.append(link("All recipes","#crafting"),link("Fishing supplies and tool life","#crafting/fishing"),link("First hour","#guides/fresh-spawn"))
  root.append(nav)
  if(key==="fishing")return fishing(root,tools,db.recipes,skills,rows)
  const row=rows.find(x=>x.id===key)
  if(row)return detail(root,row,rows,items,thumbnail,db.revisions,tools)
  root.append(el("h1","Crafting"),el("p",key?"No registered recipe at this address.":"Start with a material you have or an item you need. These are registered recipes at the pinned revisions. Modules and server settings can change availability."))
  const bar=el("div",null,"craft-filter"), q=el("input"), select=el("select"), count=el("p"), results=el("div",null,"craft-list")
  q.type="search"
  q.placeholder="Item, ingredient, tool, skill or perk"
  q.setAttribute("aria-label","Search recipes")
  select.setAttribute("aria-label","Recipe category")
  for(const c of ["All categories","First hour",...new Set(rows.map(x=>x.category).sort())])select.append(el("option",c))
  bar.append(q,select)
  root.append(bar,count,results)
  function update(){
    const filtered=rows.filter(x=>(!select.selectedIndex||(select.selectedIndex===1?essentials.includes(x.id):select.value===x.category))&&
      q.value.trim().split(/\s+/).every(term=>x.search.includes(normalize(term))))
    count.textContent=filtered.length+" of "+rows.length+" recipes"
    results.replaceChildren()
    for(const x of filtered){
      const card=el("article",null,"card")
      const img=x.outputs.map(thumbnail).find(Boolean)
      if(img)card.append(img)
      card.append(el("small",x.category),recipeLink(x),el("span",x.slots.map(a=>a.length>3?a.length+" alternatives":a.map(words).join(" or ")).join(" + ")))
      if(x.note.gate)card.append(el("small",x.perks[0]+" I"))
      results.append(card)
    }
  }
  q.oninput=select.onchange=update
  update()
}
function detail(root,x,rows,items,thumbnail,revisions,tools){
  const {r,note,id}=x, f=r.fields
  const fish=note.formulas?.includes("fishKnife")
  const seconds=fish?30:r.parents.includes("PrepareAnimal")?60:note.seconds??(f.IsInstaRecipe?0:4*(f.AnimationLength??1))
  const stock=new Set(items.map(i=>i.id))
  const families=new Map()
  for(const item of items)for(const selector of item.recipe_selectors||[]){
    if(!families.has(selector))families.set(selector,[])
    families.get(selector).push(item.id)
  }
  function list(values){
    const box=el("div",null,"craft-parts")
    for(const v of new Set(values.flatMap(id=>stock.has(id)?[id]:families.get(id)||[id]))){
      const node=stock.has(v)?link(words(v),"#item/"+encodeURIComponent(v)):el("span",words(v))
      const img=thumbnail(v)
      if(img)node.prepend(img)
      box.append(node)
    }
    return box
  }
  root.append(el("h1",x.label),el("p",[x.category,seconds+" s base",r.modules.join(" + ")||"Vanilla"].join(" · ")))
  if(note.gate)root.append(el("p","Default requirement · "+x.perks[0]+" tier "+note.tier+". When registered, AllowCraftingWithoutPerks can bypass the rank."))
  else if(x.perks.length)root.append(el("p","Relevant perks · "+x.perks.join(", ")))
  if(note.predicate)root.append(el("p",note.predicate))
  for(const [i,values] of x.slots.entries()){
    const q=f.IngredientAddQuantity?.[i], hp=f.IngredientAddHealth?.[i], min=f.MinQuantityIngredient?.[i]
    const cost=[min>0?"minimum "+min:"",f.IngredientDestroy?.[i]?"whole item consumed":q<0?"use "+(-q):"",
      hp<0?(-hp)+" HP base wear":"",f.MaxDamageIngredient?.[i]===3?"non-ruined":""].filter(Boolean)
    root.append(el("h3",["Slot "+(i+1),values.some(v=>r.tools.includes(v)||note.tools?.includes(v))?"Tool":"Ingredient",values.length>1?"choose one":"",...cost].filter(Boolean).join(" · ")),list(values))
  }
  root.append(el("h2","Result"))
  if(x.outputs.length){
    root.append(list([...new Set(x.outputs)]))
    for(const v of new Set(x.outputs)){
      const count=r.outputs.filter(item=>item===v).length
      if(count>1)root.append(el("p",words(v)+" × "+count))
    }
  }
  const qty=f.ResultSetQuantity||[]
  qty.forEach((v,i)=>{if(v>0&&r.outputs[i])root.append(el("p",words(r.outputs[i])+" × "+v))})
  if(note.effect)root.append(el("p",note.effect))
  const tip={
    CraftStoneKnife:"The second stone is retained. A rock target is another option. Bushcrafter I starts the knife at 15.75 of 45 HP.",
    CraftBoneKnife:"Keep the stone. Alternatively use one bone against a rock. The separate two-bone action needs live confirmation. Bushcrafter I starts the knife at 15.75 of 45 HP.",
    CraftRag:"Use spare clothing with positive rag yield. Contents drop and yield depends on the garment.",
    CraftFireplace:"Use different item types and different first attachment slots. One short stick and one piece of bark work. Each stack contributes one unit.",
    CraftFishingRod:"Empty the stick first. Keep another for roasting.",
    DeCraftImprovisedBag:"Empty the bag first. This route does not return rope.",
    SharpenMelee:"Use a whetstone on compatible damaged tools. Expect one condition step, normally up to Worn. Ruined tools cannot be restored."
  }[id]
  if(tip)root.append(el("p",tip))
  if(fish){
    const cost=prep(r,tools.items[r.inputs[0][0]],{})
    root.append(el("p","Thaw first. Default total "+cost.hp+" HP including base wear. "+(cost.xp==null?"Fallback estimate, XP unknown.":cost.xp+" base Fishing XP before cutter modifiers.")+" See fishing supplies for perks and output."))
  }else root.append(el("p",note.xp?.includes("CraftingExpGain")?"Eligible completion gives 10 base skill XP by default. Tier I helper sets 35% result health.":note.xp||"XP unverified."))
  root.append(el("p","Declared results can include alternatives or in-place changes. Unlisted quantities, additional wear and scripted conditions are unresolved."))
  if(x.inputs.includes("Rope")||x.outputs.includes("Rope"))root.append(el("p","Budget one rope per bag or rod. Dismantle an empty courier bag to recover its rope before upgrading."))
  const related=rows.filter(y=>y!==x&&(y.outputs.some(v=>x.inputs.includes(v))||x.outputs.some(v=>y.inputs.includes(v))))
  if(related.length){
    const box=el("div",null,"quick-actions")
    for(const y of related)box.append(recipeLink(y))
    root.append(el("h2","Related recipes"),box)
  }
  const evidence=el("details")
  evidence.append(el("summary","Sources and settings · "+id),el("p",r.settings.join(", ")))
  for(const {path,line} of [...r.sources,...r.events]){
    const base=path.startsWith("scripts/")?"BohemiaInteractive/DayZ-Script-Diff/blob/"+revisions.dayz:"TerjeBruoygard/TerjeMods/blob/"+revisions.terje
    evidence.append(link(path+" L"+line,"https://github.com/"+base+"/"+path+"#L"+line),el("br"))
  }
  root.append(evidence)
}
function fishing(root,{items,actions},recipes,skills,rows){
  const h=text=>root.append(el("h2",text)), p=text=>root.append(el("p",text))
  const skill=skills.skills.find(x=>x.id==="fish")
  root.append(el("h1","From a stick to a cooked fish"))
  p("Check access to fishable water, shelter and fuel first. Figures assume upstream dedicated server defaults with Fishing perks registered. HP comes from a local game configuration. Actual condition, terrain and server settings matter.")
  h("Pack for the whole trip")
  table(root,["Job","Supplies and yield","Base time","Wear and XP"],[
    ["Rod","1 rope + 1 empty long or sharp stick","6 s","Craftsman I · 10 XP"],
    ["Hooks","1 short stick → 2 wooden or 1 bone → 1 bone hook","6 s","3 cutter HP · Craftsman I · 10 XP"],
    ["Bait","Fertile ground · knife 1 worm, shovel, field shovel, hoe or pickaxe 3","12 s if Knife, otherwise 10 s","4 HP × terrain factor · no direct Fishing XP found"],
    ["Signal","Budget a fresh bait per hit or pass and spare hooks","Variable","5 HP each on surviving rod and hook · 50 XP standard or 25 improvised per retained result"],
    ["Prepare","1 thawed carp → 2 fillets","30 s","34 HP · 25 XP before tool modifier"],
    ["Oak example","1 bark per cut or fell for 4 firewood and 3 long sticks on destruction","2 s per cycle","4 HP per cycle · tool use rolls 20% for 10 Strength XP"],
    ["Roast","Sharpen a separate long stick, attach compatible food and cook over a suitable open fire at 100 °C or hotter","Food and heat dependent","12 cutter HP to sharpen · cooking XP unknown"]
  ])
  p("Keep paper, bark or a spare rag for kindling, sticks or firewood for fuel and an igniter. Oak hand drills need Ancestral Technologies by default. Bring extra fuel for heating. Clean bloody hands before eating.")
  p("Three worms cost 36 s and 12 knife HP versus 10 s and 4 shovel HP on neutral ground. Cold multiplies time by 1.5 and adds a world modifier to terrain damage. Worms Digger I adds rounded 25% of the base count, so 1 stays 1 and 3 becomes 4.")
  p("Attach a worm in the hook’s bait slot and fit a usable hook to the rod. Bait is optional at the action check. Release during the signal. Outside it, hook and bait can be lost without a spawn. Even a timed hit can lose the hook before a catch appears.")
  h("How many fish can one blade prepare?")
  p("Carp, mackerel, steelhead trout and walleye pollock cost 4 vanilla HP plus 50 × 0.6 = 34 HP. Skillful Hands I reduces only the extra 30 to 27. Catfish costs an estimated 54 HP if the missing factor defaults to 1. Catfish XP is unresolved. Trout also lists red caviar.")
  p("Start at actual HP. Pristine alone does not establish maximum HP. The first count fully funds each use. The second includes a possible last use with any positive HP. The recipe accepts damage levels 0–3 before applying wear. A ruined tool cannot start. Final use and fractional HP still need live checks.")
  const cutters=Object.keys(items).filter(k=>recipes.CraftWoodenHook.tools.includes(k)||actions.DigWorms.includes(k))
  table(root,["Tool","Max HP","Carp · funded / possible","Carp XP","Whetstone units","Other actions"],cutters.map(k=>{
    const tool=items[k], cost=prep(recipes.PrepareCarp,items.Carp,tool)
    const eligible=recipes.PrepareCarp.inputs[1].includes(k)
    return [words(k),tool.hitpoints??"?",eligible?capacity(tool.hitpoints,cost.hp).join(" / "):"—",eligible?cost.xp:"—",
      tool.repairableWithKits?.includes(4)?tool.repairCosts?.[tool.repairableWithKits.indexOf(4)]??"?":"—",
      [["DigWorms","dig "+dig(k,tool.knifeTag).seconds+" s"],["MineTreeBark","bark"],["MineBush","bush"],["MineTree","fell"]].filter(([a])=>actions[a].includes(k)).map(x=>x[1]).concat(recipes.CraftWoodenHook.tools.includes(k)?["hook"]:[]).join(", ")]
  }))
  p("Dashes mean no direct match verified. The same fish costs the same HP across accepted blades. Save a hunting knife for double preparation XP. Use a shovel for bait and a spare cutter for hooks. A whetstone usually improves a compatible damaged blade one grade up to Worn.")
  p("Stone and bone knives have 45 maximum HP. Bushcrafter I–VI gives 15.75, 20.25, 24.75, 29.25, 33.75 or 45 HP. Only VI fully funds 34 HP. V with Skillful Hands I covers 31. Carry a backup instead of relying on a partial final use.")
  h("Worked budget · four carp already secured")
  p("One hook batch, one oak bark and three neutral knife digs spend 3 + 4 + 12 = 19 HP before fishing. Sharpening adds 12. A full 130 HP hunting knife then has 99 left, enough to fully fund two carp or three with Skillful Hands I. For four, pack a second blade with 68 HP, or 31 HP with that perk. Four cleaning actions take 120 seconds and pay 200 base XP if all use hunting knives.")
  p("Both rods have 150 max HP. Craftsman I gives 52.5 HP on the improvised rod, 1.575 on wooden hooks and 3.5 on bone hooks. Both crafted hooks can break on the first 5 HP wear event. For four such events carry four fresh wooden hooks (two sticks, 6 cutter HP) plus loss spares. A full standard hook has 30 HP. Skillful Hands I lowers gear wear to 4.5 each. Hook loss can end an attempt earlier.")
  h("Spend each newly earned Fishing point")
  p("At level 0 use supplied fish, a suitable unread book or found gear. Four carp with a neutral cutter or two retained standard rod results can reach 100 base XP. You cannot train by crafting locked gear. At levels 1, 2, 3 or 5 read down to your starting level if all points are unspent. Continue one row per newly credited level.")
  const routes=["improvise","equipped","processing"].map(k=>progression(skill,k))
  table(root,["Level","Need rod or hooks","Have a working kit","Only cleaning"],routes[0].map((s,i)=>[s.level,...routes.map(r=>r[i].label)]))
  p("If no fish or fishing access is available, hold points. These examples favor food first once equipped. Move Reliable Hooks ahead for scarce tackle or Clever Fisherman for short windows. At 5 consider Skillful Hands II for tool life instead of more food or crafted health. Each normal tier requires levels 1, 5, 10, 15, 20, 25 and costs 1, 1, 1, 1, 1, 2 points.")
  p("Sushi Master I raises each fillet from 20% to 28% of the fish’s normalized quantity. Quick Cleaning I saves 3 seconds per fish. Lucky Fisherman I adds 0.1 to scaled quality and rolls 5% for another whole fish. Cleaning it earns separate XP and costs another tool use. Catch XP is paid once.")
  p("Clever Fisherman I multiplies chance coefficient and signal duration by 1.1 and divides start time by 1.1. Reliable Hooks I multiplies loss rolls by 0.9. Direct bait removal still applies. Level 0 retains 25% of non-null vanilla spawns on average, level 5 retains 32.5%. Junk counts. Neither figure predicts fish per cast.")
  p("Nets Fishing I gives a 10% setup gate for water traps before other requirements. Crafting the net trap still needs Craftsman. Cutting Rot is a single-tier salvage option with tool-dependent food loss. Neither helps ordinary rod signals.")
  h("Tier comparison")
  p("Percentages below apply to their own mechanic. Loss reduction affects rolls, gear savings affect wear, and worm bonuses are rounded per dig.")
  const effects={masterf:"Fillet share",quickclean:"Cleaning seconds",strgarms:"Carp wear in HP",mastrap:"Trap setup chance",skfishman:"Signal factor",fishmluck:"Duplicate chance",reliabgear:"Loss reduction",wormhunt:"Extra worms",craftsman:"Crafted HP share"}
  table(root,["Perk","Effect","I","II","III","IV","V","VI"],skill.perks.filter(x=>effects[x.id]).map(x=>[
    x.displayNameEn,effects[x.id],...x.values.map(v=>{
      if(x.id==="strgarms")return prep(recipes.PrepareCarp,items.Carp,{},v).hp
      if(x.id==="quickclean")return Number((30*(1+v)).toFixed(1))
      if(x.id==="skfishman")return "×"+(1+v)
      const fraction=x.id==="masterf" ? 0.2+0.8*v:x.id==="fishmluck"?v/2:Math.abs(v)
      return Math.round(100*fraction)+"%"
    })
  ]))
  const links=el("div",null,"quick-actions")
  for(const x of rows.filter(r=>r.category==="Fishing"||essentials.includes(r.id)))links.append(recipeLink(x))
  root.append(links,link("Fishing skill and tiers","#skill/fish"),el("br"),link("Sources, assumptions and gaps","https://github.com/khthorse/TerjeModsWiki/blob/main/research/survival-resources.md"))
}


export function itemRecipes(root,id,[db,review],items){
  const selectors=new Set([id,...(items.find(i=>i.id===id)?.recipe_selectors||[])])
  const matches=lookup(db,review,items,{state:"registered"}).filter(key=>{
    const recipe=db.recipes[key], note=review[key]||{}
    return [...recipe.inputs.flat(),...recipe.tools,...recipe.outputs,...recipe.spawns,...(note.outputs||[]),...Object.values(note.selectors||{}).flat()].some(x=>selectors.has(x))
  })
  if(!matches.length)return
  const box=el("div",null,"quick-actions")
  for(const key of matches)box.append(link(review[key]?.label||words(key),"#crafting/"+key))
  root.append(el("h3","Crafting"),box)
}
