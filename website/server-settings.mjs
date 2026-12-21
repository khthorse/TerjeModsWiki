// Browser-only inputs: pass await file.text() and file.name. No I/O or persistence.
export function settingsCatalog(index, medicine, notes) {
  if (index.schema !== 1 || index.commit !== medicine.source.commit ||
      (notes && notes.commit !== index.commit)) throw Error("Incompatible settings sources");
  const meds = new Map(medicine.entries.map(row => [row.id,row]));
  const settings = new Map();
  for (const [id,entry] of Object.entries(index.registry)) {
    const row = {...entry,...meds.get(id),id};
    if (!row.symbol) throw Error("Missing definition " + id);
    const consumers = index.consumers[row.symbol] ?? [];
    const annotation = notes?.symbols[row.symbol];
    settings.set(id,{...row,file:row.category+".cfg",module:"Terje"+row.category,
      registrationFunction:"OnInit",scope:row.registration_flag ? "server" : "sync-eligible",
      consumers,usage:annotation ? "reviewed" : consumers.length ? "referenced" : "untraced",
      restart:"plugin-init",existingCharacters:null,dependencies:null,unit:null,
      consumerRange:null,...annotation});
  }
  return {commit:index.commit,settings};
}

function convert(type, raw) {
  if (type === "String") return /^".*"$/.test(raw) ? {value:raw.slice(1,-1)} : {error:"quotes"};
  if (type === "Bool") return {value:raw.toLowerCase()==="true",
    warning:/^(true|false)$/i.test(raw) ? null : "coerced-false"};
  const pattern = type === "Int" ? /^-?\d+$/ : /^-?(?:\d+(?:\.\d*)?|\.\d+)$/;
  if (!pattern.test(raw)) return {error:"unresolved-number"};
  const value = Number(raw);
  if (type === "Int" ? value < -2147483648 || value > 2147483647 :
      !Number.isFinite(Math.fround(value)) || (Math.fround(value)===0 && /[1-9]/.test(raw)))
    return {error:"numeric-range"};
  return {value};
}

export function parseSettings(text, file, catalog) {
  const result = {file,commit:catalog.commit,overrides:Object.create(null),
    errors:[],warnings:[],unknown:[],invalid:Object.create(null)};
  for (const [index,input] of text.split(/\r\n?|\n/).entries()) {
    const line = input.trim();
    if (!line || line.startsWith("//")) continue;
    const eq = line.indexOf("="), id = (eq<0 ? line : line.slice(0,eq)).trim();
    const rhs = line.slice(eq+1).trim(), end = rhs.indexOf(";");
    const at = {file,line:index+1,id};
    if (eq<0 || !rhs || end<0 || end===rhs.length-1) {
      result.errors.push({...at,code:"ignored-line"});
      continue;
    }
    const raw = rhs.slice(0,end).trim(), row = catalog.settings.get(id);
    if (!row) {
      result.unknown.push({...at,raw});
      continue;
    }
    if (file!==row.file) result.warnings.push({...at,code:"unexpected-file"});
    if (Object.hasOwn(result.overrides,id) || Object.hasOwn(result.invalid,id))
      result.warnings.push({...at,code:"duplicate"});
    const {error,warning,value} = convert(row.type,raw);
    if (error) {
      result.errors.push({...at,raw,code:error});
      // A rejected string leaves the previous value intact. Native numeric conversion is opaque.
      if (error==="quotes" && Object.hasOwn(result.overrides,id)) continue;
      delete result.overrides[id];
      result.invalid[id] = {...at,raw,code:error};
      continue;
    }
    if (warning) result.warnings.push({...at,code:warning});
    delete result.invalid[id];
    result.overrides[id] = {...at,raw,value};
  }
  return result;
}

export function serverProfile(catalog, meta, imports) {
  const {name,modules=null,revision=null,map=null,season=null,source=null} = meta;
  const profile = {schema:1,name,modules,revision,map,season,source,verification:"unverified",
    defaultsRevision:catalog.commit,files:[],overrides:Object.create(null),unknown:[],
    errors:[],warnings:[],unresolved:Object.create(null),overlays:{}};
  for (const part of imports) {
    if (part.commit!==catalog.commit) throw Error("Mismatched import revision");
    const recognized = [...catalog.settings.values()].some(row=>row.file===part.file);
    profile.files.push(part.file);
    for (const key of ["unknown","errors","warnings"]) profile[key].push(...part[key]);
    for (const entry of [...Object.values(part.overrides),...Object.values(part.invalid)]) {
      const {id} = entry;
      if (Object.hasOwn(profile.unresolved,id) || Object.hasOwn(profile.overrides,id)) {
        const previous = profile.unresolved[id] ?? profile.overrides[id];
        profile.unresolved[id] = {code:"file-conflict",previous,entry};
        delete profile.overrides[id];
      } else if (!recognized) profile.unresolved[id] = {code:"unknown-file",entry};
      else if (entry.code) profile.unresolved[id] = entry;
      else profile.overrides[id] = entry;
    }
  }
  return profile;
}

export function effectiveSetting(catalog,id,profile=null,{assume=false}={}) {
  const row = catalog.settings.get(id);
  if (!row) return {status:"missing",id};
  const baseline = {id,value:row.default,commit:catalog.commit,evidence:row.evidence};
  if (profile===null) return {...baseline,status:"upstream-default"};
  if (profile.schema!==1 || profile.defaultsRevision!==catalog.commit ||
      (profile.revision!=null && profile.revision!==catalog.commit) ||
      !profile.overrides || !profile.unresolved || Object.hasOwn(profile.unresolved,id))
    return {id,status:"invalid"};
  if (profile.modules!=null && (!Array.isArray(profile.modules) ||
      !profile.modules.includes(row.module) ||
      (row.requires && !profile.modules.includes(row.requires.split("/")[0]))))
    return {id,status:"missing"};
  if (Object.hasOwn(profile.overrides,id)) {
    const entry = profile.overrides[id];
    if (entry?.id!==id || typeof entry.raw!=="string" || entry.value===undefined ||
        convert(row.type,entry.raw).value!==entry.value) return {id,status:"invalid"};
    if (profile.modules && !profile.modules.some(module=>module==="Terje"+entry.file?.replace(/\.cfg$/,"")))
      return {id,status:"invalid"};
    return {id,status:"server-override",value:entry.value,evidence:entry,
      verification:profile.verification,revision:profile.revision};
  }
  return assume ? {...baseline,status:"assumption"} : {id,status:"missing"};
}
