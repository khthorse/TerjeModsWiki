import {canPurchase,perkState} from "./skills.mjs"
// Dedicated server defaults with Fishing perks registered. All HP values are nominal.
export const costs = {
  prepare:{extraHP:50,seconds:30,minOutput:0.2},
  dig:{baseHP:4,seconds:10,knifeFactor:1.2,coldFactor:1.5,triple:["Shovel","FieldShovel","Pickaxe","FarmingHoe"]},
  signal:{rodHP:5,hookHP:5,retention:0.25,standardXP:50,improvisedXP:25}
}
export const plans = {
  improvise:["craftsman","masterf","strgarms","reliabgear","craftsman"],
  equipped:["masterf","strgarms","skfishman","reliabgear","masterf"],
  processing:["masterf","strgarms","quickclean",null,"masterf"],
  unavailable:[]
}
export function progression(skill,route){
  const ranks = new Map()
  let balance=0
  return plans[route].map((id,i)=>{
    balance+=skill.perkPointsPerLevel
    if(!id)return {level:i+1,balance,label:"Save"}
    const perk=skill.perks.find(p=>p.id===id), rank=ranks.get(id)||0
    if(!perk.enabled || !canPurchase(perk,perkState(perk,i+1,rank),i+1,balance))
      throw Error("Unavailable tier for "+id)
    balance-=perk.requiredPerkPoints[rank]
    ranks.set(id,rank+1)
    return {level:i+1,balance,label:perk.displayNameEn+" "+(rank+1)}
  })
}
export function prep(recipe,fish,tool,hands=0){
  const base=-recipe.fields.IngredientAddHealth[1]
  const hp=base+costs.prepare.extraHP*(fish.terjeSkinningKnifeDamageModifier??1)*Math.max(0,Math.min(1,1+hands))
  const xp=fish.terjeOnButchFishingExp
  return {hp,xp:xp==null?null:Math.trunc(xp*(tool.terjeSkinningExpModifier??1))}
}
export function capacity(current,hp){
  return [Math.floor(current/hp),Math.ceil(current/hp)]
}
export function dig(tool,knife,bonus=0,surface=1,coldExtra=null){
  const d=costs.dig, count=d.triple.includes(tool)?3:1
  return {worms:count+Math.round(count*bonus),hp:d.baseHP*((surface||1)+(coldExtra??0)),
    seconds:d.seconds*(knife?d.knifeFactor:1)*(coldExtra==null?1:d.coldFactor)}
}
