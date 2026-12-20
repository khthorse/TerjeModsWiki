// Run from wiki root with Node 22+ and a clean, pinned TerjeMods checkout.
import fs from 'node:fs'
import {execFileSync} from 'node:child_process'
const root=process.argv[2]
const {commit}=JSON.parse(fs.readFileSync('research/source-lock.json','utf8'))
const git=(...args)=>execFileSync('git',['-C',root,...args],{encoding:'utf8'}).trim()
if(!root||git('rev-parse','HEAD')!==commit||git('status','--porcelain'))throw Error('Expected clean checkout at '+commit)
const paths=git('ls-files').split('\n').filter(p=>/^Terje(Skills|Medicine|Core|Radiation|StartScreen)\/(Scripts\/.*\.c|[^/]+\.hpp|(?:.*\/)?config\.cpp)$/.test(p)).sort()
const read=p=>fs.readFileSync(root+'/'+p,'utf8').replaceAll('\r\n','\n')
const format=x=>JSON.stringify(x,null,2).replace(/\[\s*([^\[\]{}]+?)\s*\]/g,(a,b)=>a.includes('\n')?'['+b.replace(/,\s*\n\s*/g,', ')+']':a)+'\n'

function build(read, paths, commit) {
 const dict={}
 for(const mod of ['TerjeMedicine','TerjeSkills','TerjeRadiation']){
  for(const line of read(mod+'/stringtable.csv').split('\n')){
   const match=line.match(/^"([^"]+)","(?:[^"]|"")*","((?:[^"]|"")*)"/)
   if(match)dict['#'+match[1].toUpperCase()]=match[2].replaceAll('""','"')
  }
 }
 const levels=read('TerjeSkills/config.cpp').split('levels[]=')[1].split('}')[0].replace(/\/\/.*/g,'').match(/\d+/g).map(Number)
 const skills=paths.filter(x=>x.endsWith('.hpp')).map(path=>{
  const source=read(path)
  function fields(body){
   const row={}
   for(const [,key,value] of body.matchAll(/(\w+)(?:\[\])?\s*=\s*([^;]+);/g)){
    const val=JSON.parse(value.replace(/^\{/,'[').replace(/\}$/,']'))
    row[key]=val
    if(key==='hints')row.hintsEn=val.map(k=>dict[k])
    if(['displayName','description','text'].includes(key))row[key+'En']=dict[val.toUpperCase()]||null
   }
   return row
  }
  const [head,perks]=source.split('class Perks')
  const [base,mods='']=head.split('class Modifiers')
  function children(part){
   return Array.from(part.matchAll(/class (\w+)\s*\{([\s\S]*?)\n\s*\};/g),m=>({symbol:m[1],...fields(m[2])}))
  }
  const radiation='TerjeRadiation/config.cpp'
  const extensions=path.endsWith('immunity.hpp')?children(read(radiation).split('class Perks')[1]).map(p=>({...p,path:radiation,requires:'TerjeRadiation'})):[]
  return {path,symbol:base.match(/class (\w+)/)[1],category:path.split('/')[0],perkPointsPerLevel:Number(read('TerjeSkills/config.cpp').match(/perkPointsPerLevel=(\d+)/)[1]),...fields(base),modifiers:children(mods),perks:children(perks).concat(extensions)}
 })
 return {commit,status:'raw_config',levels,expLoseOnDeath:Number(read('TerjeSkills/config.cpp').match(/expLoseOnDeath=(-?\d+)/)[1]),skills}
}

function index(db,read,paths){
 const settings=[],items=[],files=[],xp=[],routes={}
 const skills=db.skills
 for(const path of paths.filter(p=>/\.c$|config.cpp$/.test(p))){
  const lines=read(path).split('\n')
  let symbol=null
  lines.forEach((line,i)=>{
   const ref=()=>{
    if(!files.includes(path))files.push(path)
    return [files.indexOf(path),i+1]
   }
   const cls=line.match(/^\s*class\s+(\w+)/)
   if(cls)symbol=cls[1]
   if(path.endsWith('.cpp')){
    const m=line.match(/^\s*(\w*(?:SkillExp\w*|SkillIncrement|SkillId|SkillMinLevel|SkillMaxLevel|HuntingExp|FishingExp\w*|Skinning\w*))\s*=\s*("[^"]*"|-?[\d.]+);/i)
    if(m)items.push([symbol,m[1],JSON.parse(m[2]),...ref()])
    return
   }
   const setting=line.match(/^\s*(\w+)\s*=\s*RegisterSetting(?:Float|Bool|Int)\("([^"]+)".*,\s*(-?[\d.]+|true|false),\s*(?:true|false)\);/)
   if(setting&&/^(SKILLS_|MEDICINE_(IMMUNITY|MEDICINE)_|RADIATION_IMMUNITY)|SKILL|PERK|EXP_GAIN/.test(setting[1]))settings.push([setting[1],setting[2],JSON.parse(setting[3]),...ref()])
   if(/AddSkillExperience\(/.test(line)&&!line.includes('string skillId'))xp.push([line.split('AddSkillExperience(')[1].split(');')[0],...ref()])
   if(!line.includes('"'))return
   for(const s of skills)for(const p of [...s.perks,...s.modifiers]){
    if(!line.includes('"'+p.id+'"'))continue
    if(p.id==='coldres'&&!line.includes('"'+s.id+'"'))continue
    const key=s.id+':'+p.id
    ;(routes[key]??=[]).push(ref())
   }
  })
 }
 return {commit:db.commit,files,settings,items,xp,routes}
}

function validate(db,index){
 const ids=new Set()
 let count=0,tiers=0
 function check(condition,key){if(!condition)throw Error(key)}
 check(db.levels.length===50&&db.levels.every((x,i)=>x>(db.levels[i-1]||0)),'levels')
 for(const s of db.skills){
 check(!ids.has(s.id)&&s.displayNameEn&&s.descriptionEn,s.id)
 ids.add(s.id)
 for(const p of [...s.perks,...s.modifiers]){
 const key=s.id+':'+p.id
 check(!ids.has(key)&&index.routes[key]?.length,key)
 ids.add(key)
 if(s.modifiers.includes(p)){check(p.textEn&&Number.isFinite(p.value),key);continue}
 check(p.displayNameEn&&p.descriptionEn&&p.stagesCount>0,key)
 for(const a of [p.requiredSkillLevels,p.requiredPerkPoints,p.values])check(a.length===p.stagesCount&&a.every(Number.isFinite),key)
 check(p.requiredSkillLevels.every((x,i)=>x>=0&&x<=50&&x>=(p.requiredSkillLevels[i-1]||0))&&p.requiredPerkPoints.every(x=>Number.isInteger(x)&&x>=0),key)
 count++
 tiers+=p.stagesCount
 }
 }
 check(db.skills.length===10&&count===121&&tiers===565,'inventory')
 const level=x=>db.levels.filter(n=>n<=x).length
 for(const [x,n] of [[0,0],[99,0],[100,1],[499,4],[500,5],[99999,49],[100000,50],[110000,50]])check(level(x)===n,'xp '+x)
 const credit=(current,high,next,rate)=>next>current&&next>high?(next-current)*rate:0
 check(credit(4,5,5,1)===0&&credit(4,5,6,1)===2&&credit(5,5,6,2)===2,'high range')
 const quick=db.skills.find(s=>s.id==='athlc').perks.find(p=>p.id==='quickf')
 const effective=(xp,bought)=>quick.values[quick.requiredSkillLevels.slice(0,bought).findLastIndex(n=>n<=level(xp))]??null
 check(effective(499,2)===-0.05&&effective(500,2)===-0.1&&effective(500,0)===null,'tier fallback')
 return {count,tiers}
}

const db=build(read,paths,commit)
const evidence=index(db,read,paths)
console.log(validate(db,evidence))
for(const [file,value] of [['data/skills.raw.json',db],['data/skill-sources.json',evidence]]){
 if(process.argv.includes('--write'))fs.writeFileSync(file,format(value))
 else if(JSON.stringify(JSON.parse(fs.readFileSync(file,'utf8')))!==JSON.stringify(value))throw Error('Drift in '+file)
}
