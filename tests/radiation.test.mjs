import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {areaPower, nearby, protection, exposure, contact, meter} from '../research/radiation.mjs';
const read = path => JSON.parse(readFileSync(new URL('../' + path, import.meta.url)));
const data = read('data/radiation.json');
const {settings, slots, sources, detectors} = data;

test('locked inventory and catalogue link', () => {
  assert.deepEqual(data.source, read('research/source-lock.json'));
  assert.equal(Object.keys(settings).length, 36);
  assert.equal(data.files.filter(x => x.endsWith('.c')).length, 48);
  assert.ok(read('data/item-catalog.raw.json').entries.some(x => x.id === data.links.catalog));
});
test('cylinder boundaries and strongest nearby source', () => {
  assert.equal(areaPower(sources.area,25,-100),1);
  assert.equal(areaPower(sources.area,87.5,100),.5);
  assert.equal(areaPower(sources.area,150,0),0);
  assert.equal(areaPower(sources.area,0,101),0);
  assert.equal(nearby([{buffer:2000,distance:1.5},{buffer:500,distance:0}],3,1000),1);
  assert.equal(nearby([],0,0),0);
});
test('strict thresholds and residual perk', () => {
  assert.equal(protection(slots,.59),3.5/6);
  assert.equal(protection(slots,.6),2.875/6);
  assert.equal(protection(slots,1,{Mask:.9},.2),.5);
  assert.equal(protection(slots,.5,{Body:.95}),3.5/6);
});
test('weather, proximity, headroom before shielding and mask drain at ceiling', () => {
  const profile = structuredClone(data);
  profile.settings['Radiation.RadioactiveRainPower'] = 2;
  const input = {rain:.5,snow:1,area:.5,objects:[{buffer:4000,distance:0}]};
  assert.equal(exposure(profile,input).power,2);
  assert.equal(exposure(profile,{...input,roof:true}).power,1);
  assert.equal(exposure(data,{area:1,buffer:999,radres:.5}).buffer,999.5);
  assert.equal(exposure(data,{area:1,buffer:1000,mask:true}).filterRequest,.25);
  assert.equal(exposure(data,{area:8,buffer:4999}).buffer,5000);
});
test('contact dead band, quantity, isolation and remaining gap', () => {
  assert.equal(contact(settings,100,26,1),0);
  assert.equal(contact(settings,100,0,2,.5),.75);
  assert.equal(contact(settings,100,0,2,1,1),0);
  assert.equal(contact(settings,100,24,2),1);
});
test('meter truncation, silence and saturation', () => {
  assert.deepEqual(meter(detectors.TerjeDosimetrDpg05,.009),{value:0,sound:null});
  assert.deepEqual(meter(detectors.TerjeDosimetrMkc01A,4.0009),{value:4000,sound:1});
  assert.deepEqual(meter(detectors.TerjeDosimetrPripyat,1),{value:9999,sound:3});
});
