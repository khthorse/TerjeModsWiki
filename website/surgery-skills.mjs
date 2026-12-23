import {integerCounter} from "./calculator-counter.mjs";
import {activePerkInput,perkState} from "./skills.mjs";
import {iconLabel} from "./skill-pages.mjs";

const successPerks = {bullet:"surgbw", stab:"surgsw", internal:"surgint"};

// Keep purchase history separate from the active tier. Missing manual inputs
// and unavailable perks contribute no bonus, with distinct explanations.
export function surgeryPerk(data, interactions, key, level, purchased) {
  const [skillId,id] = key.split(":");
  const skill = data.skills.find(s=>s.id===skillId);
  const perk = skill.perks.find(p=>p.id===id);
  if (!interactions.calculators.surgery.skills.includes(key)) throw Error("Unverified surgery perk");
  const role = interactions.operations[key].role;
  const unknownLevel = !Number.isInteger(level) || level<0 || level>data.levels.length;
  const tier = purchased===0 ? 0 : unknownLevel || purchased==null ? null : perkState(perk,level,purchased).active;
  const state = activePerkInput(data,skillId,id,tier,["TerjeMedicine","TerjeSkills"]);
  return {skill,perk,role,...state};
}

function node(tag,text,cls) {
  const el = document.createElement(tag);
  if (text) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}

function heading({skill,perk,active}) {
  const title = node("a",perk?.displayNameEn || skill.displayNameEn);
  title.href = "#skill/"+skill.id+(perk ? "/"+perk.id : "");
  return iconLabel(skill,perk,title,active);
}

function effect(id,value) {
  const amount = Math.round(Math.abs(value)*100)+"%";
  return id==="surgeon" ? amount+" shorter duration" : "Closes "+amount+" of the gap to 100% success";
}

export function surgerySkills(data,interactions,procedure,onChange) {
  const element = node("div",null,"surgery-skills");
  const level = integerCounter(node,{label:"Operator Medicine level",optional:true,
    max:data.levels.length,onChange:()=>{
      success.refresh();
      speed.refresh();
      onChange();
    }});
  level.node.className+=" surgery-level";
  const purchases = {};
  const resolve = key=>surgeryPerk(data,interactions,key,level.value,purchases[key]);
  const modeled = node("div",null,"surgery-perks");
  const related = node("div",null,"surgery-perks");
  const details = node("details");
  const research = node("a","How surgical contamination works");
  research.href = "https://github.com/khthorse/TerjeModsWiki/blob/main/research/medical-skill-interactions.md";
  details.append(node("summary","Infection risk · excluded from results"),related,research);
  element.append(heading({skill:resolve("med:surgeon").skill}),level.node,
    node("p","Manual inputs · Default settings. Clear the level for unknown. Surgeon shortens the action time only. Levels unlock tiers but never buy them. Only the highest purchased tier your level supports applies. Unknown, disabled or unregistered perks add no bonus.","muted"),
    modeled,details);

  function input(key) {
    const {perk,role,status} = resolve(key);
    const card = node("div",null,"surgery-perk");
    const title = node("div");
    const select = node("select");
    select.setAttribute("aria-label",perk.displayNameEn+" purchased tier");
    select.disabled = status==="unavailable";
    function option(text,value) {
      const item=node("option",text);
      item.value=value;
      select.append(item);
    }
    option("Unknown","");
    option("No perk","0");
    perk.requiredSkillLevels.forEach((min,i)=>{
      const amount = Math.round(Math.abs(perk.values[i])*100);
      option("Tier "+(i+1)+" · Level "+min+" · "+amount+"%",String(i+1));
    });
    select.value = purchases[key] ?? "";
    const field = node("label",role+" · Purchased tier");
    field.append(select);
    const note = node("small");
    const description = perk.id==="surgeon" ? "Duration · % less time" : "Success · % of the gap to 100%";
    card.append(title,node("small",description),field,note);
    function refresh() {
      const state = resolve(key);
      title.replaceChildren(heading(state));
      note.textContent = state.status==="unavailable" ? "Unavailable · No bonus" :
        state.status==="unknown" ? "Unknown level or tier · No bonus assumed" :
        state.active ? "Active tier "+state.active+" · "+effect(perk.id,state.value) :
        purchases[key] ? "Below level "+perk.requiredSkillLevels[0]+" · No bonus" : "No bonus";
    }
    select.onchange = ()=>{
      purchases[key] = select.value==="" ? null : Number(select.value);
      refresh();
      onChange();
    };
    refresh();
    return {card,refresh};
  }

  for (const key of ["med:cleanstr","immunity:sepsisres"]) {
    const state = resolve(key);
    const {skill,perk,role} = state;
    const card = node("div",null,"surgery-perk");
    card.append(heading(state),node("small",role+" · "+skill.displayNameEn),
      node("p",key==="med:cleanstr" ? "Reduces contamination from hands and tools." :
        "Reduces the patient's chance of contamination during surgery."),
      node("small","Tiers 1–"+perk.stagesCount+" require levels "+perk.requiredSkillLevels.join(", ")+" respectively. Tier unknown."));
    related.append(card);
  }

  const speed = input("med:surgeon");
  let success;
  function setProcedure(next) {
    procedure = next;
    success = input("med:"+successPerks[next]);
    modeled.replaceChildren(success.card,speed.card);
  }
  setProcedure(procedure);
  function tiers() {
    return {rank:resolve("med:"+successPerks[procedure]).active ?? 0,
            speed:resolve("med:surgeon").active ?? 0};
  }
  return {element,setProcedure,tiers,get valid(){return !Number.isNaN(level.value)}};
}
