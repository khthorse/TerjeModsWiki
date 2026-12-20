// Shared default progression model. Unknown server configuration must not be
// represented as a verified modifier. Purchased and effective tiers differ.
export function skillLevel(data,xp){
 if(!Number.isSafeInteger(xp)||xp<0)throw Error("XP must be a nonnegative integer");
 return data.levels.filter(threshold=>xp>=threshold).length;
}
export function perkState(perk,level,purchased){
 if(!Number.isInteger(level)||level<0||!Number.isInteger(purchased)||purchased<0||purchased>perk.stagesCount)throw Error("Invalid level or purchased tier");
 let active=purchased;
 while(active>0&&perk.requiredSkillLevels[active-1]>level)active--;
 return {purchased,active,value:active?perk.values[active-1]:null,spent:perk.requiredPerkPoints.slice(0,purchased).reduce((a,b)=>a+b,0)};
}
export function skillPlan(data,skill,level,purchases={},modules=["TerjeMedicine","TerjeSkills","TerjeRadiation"],budget=null){
 if(!Number.isInteger(level)||level<0||level>data.levels.length)throw Error("Invalid skill level");
 if(budget!==null&&(!Number.isSafeInteger(budget)||budget<0))throw Error("Invalid point budget");
 const perks=skill.perks.filter(p=>p.enabled&&(!p.requires||modules.includes(p.requires)));
 if(Object.keys(purchases).some(id=>!perks.some(p=>p.id===id)))throw Error("Unknown or unavailable perk");
 const states=Object.fromEntries(perks.map(p=>[p.id,perkState(p,level,purchases[p.id]??0)]));
 const spent=Object.values(states).reduce((a,b)=>a+b.spent,0);
 const total=budget??level*skill.perkPointsPerLevel;
 return {level,total,spent,remaining:total-spent,states,modifiers:Object.fromEntries(skill.modifiers.filter(m=>m.enabled).map(m=>[m.id,m.value*level]))};
}
export function canPurchase(perk,state,level,remaining){
 return state.purchased<perk.stagesCount&&level>=perk.requiredSkillLevels[state.purchased]&&remaining>=perk.requiredPerkPoints[state.purchased];
}
// Only an explicitly selected profile supplies numeric values. Disabled or
// uninstalled skills are distinct from an enabled but unpurchased tier.
export function profilePerk(data,profile,skillId,perkId){
 if(!profile||profile.revision!==data.commit)return {status:"unknown",value:null};
 const skill=data.skills.find(s=>s.id===skillId),perk=skill?.perks.find(p=>p.id===perkId);
 if(!perk||!profile.skills?.[skillId])return {status:"unknown",value:null};
 if(!profile.modules.includes(skill.category)||!perk.enabled||perk.requires&&!profile.modules.includes(perk.requires))return {status:"unavailable",value:null};
 const entry=profile.skills[skillId];
 const state=perkState(perk,entry.level,entry.purchases?.[perkId]??0);
 return {status:state.active?"active":state.purchased?"inactive":"unpurchased",active:state.active,value:state.value};
}

// Calculator-facing input: active tiers as observed in game, independent of
// XP, historical purchases and unspent points. Missing input remains unknown.
export function activePerkInput(data,skillId,perkId,tier,modules){
 const skill=data.skills.find(s=>s.id===skillId),perk=skill?.perks.find(p=>p.id===perkId);
 if(!perk)return {status:"unknown",active:null,value:null};
 if(!perk.enabled||!skill.enabled||(modules&&(!modules.includes(skill.category)||perk.requires&&!modules.includes(perk.requires))))return {status:"unavailable",active:null,value:null};
 if(tier===null||tier===undefined)return {status:"unknown",active:null,value:null};
 if(!Number.isInteger(tier)||tier<0||tier>perk.stagesCount)throw Error("Invalid active tier");
 return {status:tier?"active":"inactive",active:tier,value:tier?perk.values[tier-1]:null};
}
