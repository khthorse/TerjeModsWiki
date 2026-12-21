// Local data only. Diagnostics deliberately omit arbitrary names, text and values.
const decimal = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i;
const safeText = s => typeof s === "string" && /^[\p{L}\d ._()-]{1,80}$/u.test(s) && !/\d{15}/.test(s);
const record = x => !!x && typeof x === "object" && !Array.isArray(x);
const valid = (type, x) => {
  switch (type) {
    case "Bool": return typeof x === "boolean";
    case "Int": return Number.isInteger(x) && x >= -2147483648 && x <= 2147483647;
    case "Float": return Number.isFinite(x) && Number.isFinite(Math.fround(x)) &&
      (!x || Math.fround(x) !== 0) && !(Number.isInteger(x) && !Number.isSafeInteger(x));
    case "String": {
      if (typeof x !== "string" || /\d{15}/.test(x)) return false;
      const parts = x.trim().split(/\s+/);
      return parts.length === 3 && parts.every(p => decimal.test(p) && valid("Float", Number(p)));
    }
    default: return false;
  }
};

function convert(type, raw) {
  if (type === "Bool") return /^(true|false)$/i.test(raw) ? raw.toLowerCase() === "true" : null;
  if (type === "String") return /^".*"$/.test(raw) ? raw.slice(1,-1) : null;
  if (!(type === "Int" ? /^[+-]?\d+$/ : decimal).test(raw)) return null;
  const n = Number(raw);
  return n === 0 && /[1-9]/.test(raw.split(/e/i)[0]) ? null : n;
}

function requireValid(ok) {
  if (!ok) throw Error("Invalid server profile or settings catalog");
}

export function serverSettings(...datasets) {
  const revision = datasets[0].source.commit;
  const rows = new Map();
  const files = new Set();
  const modules = new Set();
  for (const {source, entries} of datasets) {
    requireValid(source.commit === revision);
    for (const row of entries) {
      requireValid(!rows.has(row.id) && valid(row.type, row.default));
      rows.set(row.id, row);
      files.add(row.file);
      modules.add(row.module);
    }
  }

  function parse(file, text) {
    requireValid(files.has(file) && typeof text === "string" && text.length <= 2000000);
    requireValid(!/-----BEGIN [^-]*PRIVATE KEY-----/i.test(text));
    const imported = {}, issues = [], seen = new Set();
    for (const [i, input] of text.split(/\r\n?|\n/).entries()) {
      const line = input.trim();
      if (!line || line.startsWith("//")) continue;
      const eq = line.indexOf("=");
      const key = eq < 0 ? "" : line.slice(0,eq).trim();
      const row = rows.get(key);
      const issue = code => issues.push({file, line:i+1, code, ...(row && {id:key})});
      const rest = line.slice(eq+1).trim();
      const end = rest.indexOf(";");
      if (eq <= 0 || end < 0 || end === rest.length-1) {
        issue("unsupported");
        continue;
      }
      if (!row) {
        issue("unknown");
        continue;
      }
      if (row.file !== file) issue("crossFile");
      if (seen.has(key)) issue("duplicate");
      seen.add(key);
      const value = convert(row.type, rest.slice(0,end).trim());
      if (!valid(row.type, value)) {
        delete imported[key];
        issue("invalid");
        continue;
      }
      imported[key] = {value, file, line:i+1};
    }
    return {imported, issues};
  }

  // Reconstruct from an allowlist on both import and export.
  function profile(input) {
    const p = typeof input === "string" ? JSON.parse(input) : input;
    requireValid(record(p) && p.version === 1 && p.revision === revision &&
      safeText(p.id) && safeText(p.name) && typeof p.verified === "boolean" &&
      (p.modules === null || (Array.isArray(p.modules) && p.modules.every(m => modules.has(m)))) &&
      typeof p.date === "string" && /^\d{4}-\d\d-\d\d$/.test(p.date) &&
      Number.isFinite(Date.parse(p.date)) && new Date(p.date).toISOString().startsWith(p.date));
    const result = {version:1, revision, id:p.id, name:p.name, verified:p.verified,
      modules:p.modules?.slice() ?? null, date:p.date, imported:{}, overrides:{}, issues:[]};
    for (const field of ["map","season","provenance","compatibility"]) {
      if (p[field] == null) continue;
      requireValid(safeText(p[field]));
      result[field] = p[field];
    }
    if (p.mods != null) {
      requireValid(Array.isArray(p.mods) && p.mods.every(safeText));
      result.mods = p.mods.slice();
    }
    requireValid(!p.verified || !!result.provenance);
    requireValid(record(p.imported) && record(p.overrides) && Array.isArray(p.issues));
    for (const [key, item] of Object.entries(p.imported)) {
      requireValid(record(item) && files.has(item.file) && Number.isSafeInteger(item.line) &&
        item.line > 0 && valid(rows.get(key)?.type, item.value));
      result.imported[key] = {value:item.value, file:item.file, line:item.line};
    }
    for (const [key, value] of Object.entries(p.overrides)) {
      requireValid(valid(rows.get(key)?.type, value));
      result.overrides[key] = value;
    }
    for (const item of p.issues) {
      requireValid(record(item) && files.has(item.file) && Number.isSafeInteger(item.line) &&
        item.line > 0 && ["invalid","unsupported","unknown","crossFile","duplicate"].includes(item.code)
        && (item.id === undefined || rows.has(item.id)));
      result.issues.push({file:item.file, line:item.line, code:item.code, ...(item.id && {id:item.id})});
    }
    return result;
  }

  function select(input = null) {
    const p = input === null ? null : profile(input);
    function read(key) {
      const row = rows.get(key);
      requireValid(row);
      const override = !!p && Object.hasOwn(p.overrides,key);
      const imported = p?.imported[key];
      const assumed = !!p && !override && !imported;
      const value = override ? p.overrides[key] : imported?.value ?? row.default;
      const disabled = !!p?.modules && (!p.modules.includes(row.module) ||
        (row.provider && !p.modules.includes(row.provider)) || !p.modules.includes("TerjeCore"));
      const verified = !!p?.verified && !!imported && !override && !disabled &&
        !p.issues.some(issue => issue.id === key && ["invalid","crossFile","unsupported"].includes(issue.code));
      const changed = value !== row.default;
      let label = "Upstream default";
      if (p) label = assumed ? "Unknown server behavior · assuming upstream default" :
        override ? "Local override" : verified ? "Verified server value" : "Unverified server value";
      if (changed) label += " · changed";
      if (disabled) label = "Module disabled";
      return {key, value, upstream:row.default, changed, override, assumed, disabled,
        verified, serverVerified:!!p?.verified, source:imported ? {...imported} : null, label};
    }
    function mechanic(key, gates = []) {
      const row = rows.get(key);
      const checks = [...gates];
      if (["Medicine.HematomasHealCommonModifier","Medicine.HematomasHealMedsModifier",
           "Medicine.HematomasCriticalCount","Medicine.HematomasCriticalDamage"].includes(key)) {
        checks.push(["Medicine.HematomasEnabled", true]);
      }
      if (row?.perk) checks.push(["Skills.EnableSkill_"+row.skill, true], [key,true]);
      if (key === "StartScreen.TeleportSafePos") checks.push(["StartScreen.OnActiveSafePos",true]);
      const setting = read(key);
      const dependencies = checks.map(([id, test]) => {
        const dep = read(id);
        const active = typeof test === "function" ? test(dep.value) : dep.value === test;
        return {...dep, active};
      });
      const all = [setting,...dependencies];
      const disabled = setting.disabled || dependencies.some(d => d.disabled || !d.active);
      return {setting, dependencies, disabled, assumed:all.some(s => s.assumed),
        verified:all.every(s => s.verified), value:disabled ? null : setting.value,
        label:disabled ? "Mechanic disabled" : all.map(s => s.label).join(" / ")};
    }
    return {read, mechanic, unresolved:[...rows.keys()].filter(key => read(key).assumed)};
  }
  return {revision, parse, profile, select};
}
