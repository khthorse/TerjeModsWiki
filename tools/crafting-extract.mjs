// Run from the wiki root, like tools/skills-extract.mjs.
import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
import {extract, compare, serialize} from './crafting.mjs'

const json = p=>JSON.parse(fs.readFileSync(p,'utf8'))
const [mod,game,mode='--check',revision,vanillaRevision] = process.argv.slice(2)
if (!mod || !game || !['--check','--write','--compare'].includes(mode))
  throw Error('Expected TerjeMods DayZ-Script-Diff [--check|--write|--compare] [terjeSHA] [dayzSHA]')
const pinned = {terje:json('research/source-lock.json').commit,dayz:'806f1085c4f350b96ea2adfb314d16738f634659'}
const revisions = {terje:revision || pinned.terje,dayz:vanillaRevision || pinned.dayz}
if (mode==='--write' && JSON.stringify(revisions)!==JSON.stringify(pinned))
  throw Error('Compare unreviewed revisions without changing the pinned dataset')
const files={}
function checkout(root,sha,prefix,include) {
  const git=(...args)=>execFileSync('git',['-C',root,...args],{encoding:'utf8',maxBuffer:64*1024*1024}).trim()
  if (git('rev-parse','HEAD')!==sha || git('status','--porcelain')) throw Error('Expected clean checkout at '+sha)
  for (const p of git('ls-files','-z').split('\0').filter(include))
    files[prefix+'/'+p]=fs.readFileSync(root+'/'+p,'utf8')
}
checkout(mod,revisions.terje,'mod',p=>/\.c$/i.test(p) || /^Terje(Skills|Medicine|Radiation)\/stringtable\.csv$/.test(p))
checkout(game,revisions.dayz,'dayz',p=>/^scripts\/4_world\/classes\/(recipes\/.*|useractionscomponent\/actions\/continuous\/actioncraft(?:boneknife(?:env)?|stoneknifeenv))\.c$/i.test(p))
const target='data/crafting.json'
const review=json('research/crafting-reviewed.json')
const next=extract(files,json('data/item-catalog.raw.json').entries,revisions,review)
const output=serialize(next)
if (mode==='--write') {
  for (const id of Object.keys(review)) if (!next.recipes[id]) throw Error('Missing reviewed recipe '+id)
  fs.writeFileSync(target,output)
} else {
  const previous=json(target)
  console.log(JSON.stringify(compare(previous,next),null,2))
  if (mode==='--check' && serialize(previous)!==output) process.exitCode=1
}
console.log(next.issues)
