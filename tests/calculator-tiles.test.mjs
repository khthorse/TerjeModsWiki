import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {surgeryTiles} from "../website/calculator-tiles.mjs";

const entries = file => JSON.parse(readFileSync(new URL("../data/" + file + ".json", import.meta.url))).entries;
const tools = entries("surgery-tools.raw");
const items = entries("item-catalog.raw");
const conditions = entries("medical-injuries");
const icons = entries("medical-icons.raw");

function el(tag, text) {
  return {
    tag, text, children:[], dataset:{},
    setAttribute(key, value) { this[key] = value; },
    append(...nodes) { this.children.push(...nodes); },
    replaceChildren(...nodes) { this.children = nodes; },
    addEventListener(event, listener) { this[event] = listener; }
  };
}

function picker(options = {}) {
  return surgeryTiles({
    tools, items, conditions, icons, el,
    appearanceOptions:item => item.presentation.appearances,
    thumbnailImage:option => option.thumbnail?.status === "verified" ? el("img", option.thumbnail.path) : null,
    coloredBadge:(icon, value) => ({...el("span"), id:icon.id, value}),
    ...options
  });
}

test("equipment retains the five mechanics IDs and links to concrete published classes", () => {
  let selected;
  const tiles = picker({onTool:id => selected = id});
  const ids = ["SewingKit", "TerjeSurgicalTool_White", "TerjeSurgicalKit", "TerjeFirstAidKitIndividual_Black", "TerjeFirstAidKitAdvance_Black"];
  assert.equal(tiles.equipment.children.length, ids.length);
  tiles.equipment.children.forEach(({children:[button, link]}, index) => {
    button.click();
    assert.equal(selected, tools[index].id);
    tiles.update(selected, "bullet", 1);
    assert.equal(button["aria-pressed"], "true");
    assert.doesNotMatch(button["aria-label"], /base class/);
    assert.equal(link.href, "#item/" + ids[index]);
    assert.equal(button.children[0].children[0].text, items.find(i => i.id === ids[index]).presentation.thumbnail.path);
  });
});

test("missing or failed thumbnails keep the equipment name and a visible fallback", () => {
  for (const tiles of [picker({thumbnailImage:() => null}), picker()]) {
    tiles.update("SewingKit", "bullet", 1);
    const button = tiles.equipment.children[0].children[0];
    const preview = button.children[0];
    preview.children[0].error?.();
    assert.equal(preview.children[0].text, "No image");
    assert.equal(button["aria-label"], "Sewing kit, Capacity unknown");
  }
});

test("only the selected count-based wound shows a number, with separate bandage counters", () => {
  let selected;
  const tiles = picker({onProcedure:id => selected = id});
  const buttons = tiles.wounds.children.map(wrapper => wrapper.children[0]);
  const badges = () => buttons.map(button => button.children[0].children[0]);
  for (const button of buttons) {
    button.click();
    tiles.update("SewingKit", selected, 3);
    assert.equal(button["aria-pressed"], "true");
    assert.deepEqual(badges().map(b => b.id), ["TERJE_BADGE_BULLETWOUND", "TERJE_BADGE_STUBWOUND", "TERJE_BADGE_VISCERA"]);
    assert.deepEqual(badges().map(b => b.value), [selected === "bullet" ? 3 : undefined, selected === "stab" ? 3 : undefined, undefined]);
  }
  tiles.update("SewingKit", "bullet", 0);
  assert.equal(badges()[0].value, 0);
  assert.match(buttons[0]["aria-label"], /count 0/);
  assert.equal(tiles.bandageBadge("clean", 2).id, "TERJE_BADGE_BANDAGED_CLEAN");
  assert.equal(tiles.bandageBadge("dirty", 1).id, "TERJE_BADGE_BANDAGED_DIRTY");
  const fallback = picker({icons:[]});
  fallback.update("SewingKit", "bullet", 4);
  assert.equal(fallback.wounds.children[0].children[0].children[0].children[0].text, "Count 4");
});
