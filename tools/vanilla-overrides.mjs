// Lexical leads only. Keep offsets stable when removing strings and comments.
export function scan(path, source) {
  const script = /\.c$/i.test(path)
  const code = source.replace(/\/\/[^\n]*|\/\*[\s\S]*?\*\/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'/g,
    hit => hit.replace(/[^\n]/g, ' '))
  const stack = [], ends = new Map(), rows = []
  for (let i = 0; i < code.length; i++) {
    if (code[i] === '{') stack.push(i)
    if (code[i] === '}' && stack.length) ends.set(stack.pop(), i)
  }
  const line = i => code.slice(0, i).split('\n').length
  const classes = []
  const owner = i => classes.findLast(c => c.start < i && i < c.end)
  for (const m of code.matchAll(/\b(modded\s+)?class\s+(\w+)(?:\s*(?:extends\b|:)\s*(\w+))?\s*\{/g)) {
    const end = ends.get(m.index + m[0].length - 1)
    if (!end) continue
    const name = [owner(m.index)?.name, m[2]].filter(Boolean).join('.')
    classes.push({name, start:m.index, end})
    rows.push([line(m.index), script ? (m[1] ? 'modded' : 'class') : 'config', name, m[3] || ''])
  }
  for (const m of code.matchAll(/\boverride\s+[\w<>, \t\n\r]+?\b(\w+)\s*\([^(){};]*\)\s*\{/g)) {
    const start = m.index + m[0].length
    const end = ends.get(start - 1)
    if (!end) continue
    const body = code.slice(start, end)
    const match = new RegExp('\\bsuper\\s*\\.\\s*' + m[1] + '\\s*\\(').exec(body)
    const guarded = match && /\b(if|switch|return|while|for|foreach)\b|&&|\|\||\?/.test(
      body.slice(0, match.index).replace(/\breturn\s*$/, ''))
    rows.push([line(m.index), 'override', (owner(m.index)?.name || '?') + '.' + m[1],
      match ? (guarded ? 'possibly conditional' : 'seen') : 'none seen'])
  }
  for (const m of code.matchAll(/\b(RegisterRecipe|UnregisterRecipe|UnRegisterRecipe|RegisterRecipies|AddAction|RemoveAction|RegisterAction|UnregisterAction|actions\s*\.\s*Insert)\s*\(\s*(?:new\s+)?(\w+)\s*[,)]/g))
    rows.push([line(m.index), 'registration', owner(m.index)?.name || '?', m[1], m[2]])
  for (const m of code.matchAll(/\b(?:const\s+\w+\s+(\w+)|([A-Z][A-Z_0-9]+))\s*=\s*(-?[\d.]+)\s*;/g))
    rows.push([line(m.index), 'constant', (owner(m.index)?.name || '?') + '.' + (m[1] || m[2]), m[3]])
  return rows.sort((a,b) => a[0]-b[0])
}

export function inventory(files, base = {}) {
  const known = new Map()
  for (const [path, source] of Object.entries(base))
    for (const [line,kind,name,value] of scan(path, source))
      if (['class','config','constant'].includes(kind)) known.set(name, [path,line,value])
  return Object.keys(files).sort().map(path => ({
    path, candidates: scan(path, files[path]).map(row => {
      const key = row[1] === 'override' ? row[2].split('.')[0] : row[2]
      const ref = known.get(key)
      if (ref && row[1] === 'constant' && ref[2] !== row[3]) row[1] = 'constant change'
      return ref ? [...row, {baseline:ref}] : row
    })
  }))
}
import {execFileSync} from 'node:child_process'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'

export function checkout(root, commit) {
  const git = (...args) => execFileSync('git',['-C',root,...args], {encoding:'utf8',maxBuffer:64*1024*1024}).trim()
  if (git('rev-parse','HEAD') !== commit || git('status','--porcelain'))
    throw Error('Expected clean checkout at ' + commit)
  return Object.fromEntries(git('ls-files','-z').split('\0').filter(p => /\.(c|cpp|hpp)$/i.test(p))
    .map(p => [p,readFileSync(resolve(root,p),'utf8')]))
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const [mod,rev,base,baseRev] = process.argv.slice(2)
  if (!mod || !rev || Boolean(base) !== Boolean(baseRev)) throw Error('Use MOD SHA [BASE SHA]')
  const files = checkout(mod,rev)
  const baseline = base ? checkout(base,baseRev) : {}
  console.log(JSON.stringify({rev,baseRev,files:inventory(files,baseline)},null,2))
}
