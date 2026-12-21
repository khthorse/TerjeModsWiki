import {execFileSync} from "node:child_process";
import {readFileSync,writeFileSync,existsSync} from "node:fs";
import {createHash} from "node:crypto";
import {extract,changes} from "./settings-index.mjs";

const [checkout,option] = process.argv.slice(2);
if (!checkout || (option && option !== "--check")) throw Error("Expected checkout [--check]");
const file = path => new URL("../"+path,import.meta.url);
const read = path => JSON.parse(readFileSync(file(path),"utf8"));
const git = (...args) => execFileSync("git",["-C",checkout,...args],
  {encoding:"utf8",maxBuffer:64*1024*1024});
const {commit} = read("research/source-lock.json");
if (git("rev-parse","HEAD").trim() !== commit) throw Error("Checkout HEAD differs from source lock");
// Read objects, independent of local edits, filters and checkout line endings.
const files = {};
for (const path of git("ls-tree","-rz","--name-only",commit).split("\0"))
  if (/^Terje.*\.c$/i.test(path)) files[path] = git("show",commit+":"+path);

const medicine = read("data/medicine-settings.raw.json");
const result = extract(files,commit,medicine,read("data/skills.raw.json"));
for (const row of medicine.entries)
  result.registry[row.id].digest = createHash("sha256").update(JSON.stringify(row)).digest("hex");
const target = file("data/server-settings.raw.json");
const previous = existsSync(target) ? readFileSync(target,"utf8").replaceAll("\r\n","\n") : "";
const old = previous ? JSON.parse(previous) : {};
for (const field of ["registry","consumers"])
  for (const delta of changes(old[field] ?? {},result[field])) console.log(field,delta);
const section = object => "{\n"+Object.entries(object).map(([key,value])=>
  "    "+JSON.stringify(key)+": "+JSON.stringify(value)).join(",\n")+"\n  }";
const output = '{\n  "schema": 1,\n  "commit": "'+commit+'",\n  "registry": '+section(result.registry)+
  ',\n  "consumers": '+section(result.consumers)+'\n}\n';
if (previous !== output) {
  if (option === "--check") throw Error("Stale server settings inventory");
  writeFileSync(target,output);
}
