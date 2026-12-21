// Pure extraction over committed Enforce sources. Never evaluate script expressions.
const literal = /^(\w+)\s*=\s*RegisterSetting(Bool|Int|Float|String)\("([^"]+)", "(\w+)", "((?:\\.|[^"\\])*)", (-?[\d.]+|true|false|"[^"]*"), (true|false)\);$/;
const family = /^(\w+)\.Set\(.+?, RegisterSetting(Int|Bool)\((.+?), "(\w+)", (.+), (0|true|false), (true|false)\)\);$/;

function expand(expression, skill, perk) {
  return expression.split(" + ").map(part => {
    if (/^skill_\d\.GetId\(\)$/.test(part)) return skill.id;
    if (part === "perk.GetId()") return perk.id;
    if (/^"[^"]*"$/.test(part)) return JSON.parse(part);
    throw Error("Unknown registration expression " + part);
  }).join("");
}

function registrations(line, skills) {
  const fixed = line.match(literal);
  if (fixed) return [fixed.slice(1)];
  const dynamic = line.match(family);
  if (!dynamic) throw Error("Review registration " + line);
  const [,symbol,type,key,category,description,value,flag] = dynamic;
  return skills.filter(s => s.enabled === 1).flatMap(s =>
    (key.includes("perk.GetId()") ? s.perks.filter(p => p.enabled === 1) : [null])
      .map(p => [symbol,type,expand(key,s,p),category,expand(description,s,p),value,flag,s.path]));
}

function unitHint(description) {
  // Descriptive hints only. A timer and its rate can share the word "seconds".
  return description.match(/\(in (seconds|minutes|kilograms|meters|hours)\)/i)?.[1].toLowerCase() ?? null;
}

export function extract(files, commit, medicine, skills) {
  if (medicine.source.commit !== commit || skills.commit !== commit) throw Error("Stale inputs");
  const registry = {}, references = new Map();
  for (const path of Object.keys(files).sort()) {
    let fn = null;
    const source = files[path].replace(/"(?:\\.|[^"\\\n])*"|\/\/[^\n]*|\/\*[\s\S]*?\*\//g,
      token => token.startsWith('"') ? token : token.replace(/[^\n]/g," "));
    for (const [index,raw] of source.split("\n").entries()) {
      const line = raw.trim(), number = index+1;
      const method = line.match(/^(?:(?:override|protected|private|static|proto|native|ref|autoptr|event)\s+)*[\w<>,]+\s+(~?\w+)\s*\(/);
      if (method && !/^(return|else|new)\b/.test(line)) fn = method[1];
      if (/\bRegisterSetting\w+\s*\(/.test(line) && !/^protected int RegisterSetting/.test(line)) {
        for (const [symbol,type,id,category,description,value,flag,requires] of registrations(line,skills.skills)) {
          if (Object.hasOwn(registry,id)) throw Error("Duplicate " + id);
          registry[id] = {symbol,type,default:JSON.parse(value),description,registration_flag:flag==="true",
            evidence:{status:"raw_config",path,line:number},category,requires,unitHint:unitHint(description)};
        }
      }
      const code = line.replace(/"(?:\\.|[^"\\])*"/g,'""');
      for (const [,symbol] of code.matchAll(/\bTerjeSettingsCollection\s*\.\s*(\w+)/g)) {
        if (!references.has(symbol)) references.set(symbol,[]);
        references.get(symbol).push([path,number,fn]);
      }
    }
  }

  // Store only supplementary fields for Medicine. Fail on a stale canonical row.
  const mismatches = [];
  for (const {id,...row} of medicine.entries) {
    const found = registry[id];
    if (!found || Object.keys(row).some(k => JSON.stringify(row[k]) !== JSON.stringify(found[k]))) {
      mismatches.push(id);
      continue;
    }
    registry[id] = {category:found.category,unitHint:found.unitHint};
  }
  for (const [id,row] of Object.entries(registry))
    if (row.category === "Medicine" && row.symbol) mismatches.push(id);
  if (mismatches.length) throw Error("Refresh medicine-settings.raw.json first: " + mismatches.join(", "));
  return {schema:1,commit,registry,consumers:Object.fromEntries([...references].sort(([a],[b])=>a<b?-1:1))};
}

export function changes(before, after) {
  const keys = new Set([...Object.keys(before), ...Object.keys(after)]);
  return [...keys].sort().flatMap(id => {
    if (!Object.hasOwn(before,id)) return ["added " + id];
    if (!Object.hasOwn(after,id)) return ["removed " + id];
    return JSON.stringify(before[id]) === JSON.stringify(after[id]) ? [] : ["changed " + id];
  });
}
