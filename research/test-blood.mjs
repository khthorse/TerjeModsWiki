// Run with node research/test-blood.mjs
import { readFileSync } from 'node:fs'
const data = JSON.parse(readFileSync(new URL('./blood-compatibility.json', import.meta.url), 'utf8'))
function check(value, message) {
  if (!value) throw Error(message)
}
function match(d, r) {
  const normalize = x => Object.hasOwn(data.aliases, x) ? data.aliases[x] : x
  d = normalize(d)
  r = normalize(r)
  if (!data.types.includes(d) || !data.types.includes(r)) return 'unknown'
  return data.recipientsByDonor[d].includes(r)
}
// Independent recipient branches from BloodTypes.MatchBloodCompatibility
const accepts = {
  'O-':'O-', 'O+':'O+ O-', 'A-':'A- O-', 'A+':'A+ A- O+ O-',
  'B-':'B- O-', 'B+':'B+ B- O+ O-', 'AB-':'AB- O- A- B-', 'AB+':'AB+ O- O+ A- A+ B- B+ AB-'
}
check(data.types.join(' ') === Object.keys(accepts).join(' '), 'types')
check(Object.keys(data.recipientsByDonor).length === 8, 'donors')
for (const d of data.types) {
  const row = data.recipientsByDonor[d]
  check(new Set(row).size === row.length && row.every(x => data.types.includes(x)), d)
  for (const r of data.types) check(match(d,r) === accepts[r].split(' ').includes(d), d+' to '+r)
}
check(match('0-', '0+') && match('0+', 'O-') === false, 'aliases')
check(match(null,'A+') === 'unknown' && match('O-', '?') === 'unknown', 'unknown')
const m = data.mismatch
for (const [d,r,q,shock,drain] of [
  ['A+','O-',75,false,false], ['A+','O-',75.01,true,false],
  ['A+','O-',175,true,false], ['A+','O-',175.01,true,true],
  ['O-','A+',500,false,false]
]) {
  const failed = match(d,r) === false
  check((failed && q > m.shockAbove) === shock, 'shock '+q)
  check((failed && q > m.hemolysisAbove) === drain, 'reaction '+q)
}
check(m.durationNumerator / m.salineRate === 500/3 && m.drainPerSecond === 7, 'reaction rates')
console.log('64 pairs, aliases, unknowns and reaction checks passed')
