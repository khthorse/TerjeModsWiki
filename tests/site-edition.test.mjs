import test from "node:test";
import assert from "node:assert/strict";
import {edition,storageKey} from "../website/site-edition.mjs";
test("release storage remains compatible; development storage is isolated",()=>{
  assert.equal(edition,"release");
  for (const key of ["terje-character-profile-v1","terje-active-character-v1","terje-view-v2-items"]){
    assert.equal(storageKey(key),key);
    assert.equal(storageKey(key,"development"),"dev-"+key);
  }
});
