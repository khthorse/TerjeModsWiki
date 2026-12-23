import {visualVariants} from "./model.mjs";

// Keep the mechanics ID on the button, and navigation outside its hit target.
export function calculatorTiles(el, kind, title, choices, select) {
  const node = el("div", undefined, "calculator-tiles " + kind + "-tiles");
  node.setAttribute("role", "group");
  node.setAttribute("aria-label", title);
  const buttons = choices.map(choice => {
    const wrapper = el("div", undefined, "calculator-choice");
    const button = el("button", undefined, "calculator-tile");
    button.type = "button";
    button.dataset.id = choice.id;
    button.addEventListener("click", () => select(choice.id));
    const preview = el("span", undefined, "treatment-candidate-thumb");
    preview.setAttribute("aria-hidden", "true");
    button.append(preview, el("span", choice.label));
    if(choice.note) button.append(el("small",choice.note));
    wrapper.append(button);
    if (choice.item) {
      const link = el("a", "Details");
      link.href = "#item/" + encodeURIComponent(choice.item.id);
      link.setAttribute("aria-label", "Details for " + choice.label);
      wrapper.append(link);
    }
    node.append(wrapper);
    if (choice.image) {
      const fallback = () => preview.replaceChildren(el("small", "No image"));
      choice.image.addEventListener("error", fallback, {once:true});
      preview.append(choice.image);
    } else if (!choice.badge) {
      preview.append(el("small", "No image"));
    }
    return (id, count) => {
      const selected = id === choice.id;
      button.setAttribute("aria-pressed", String(selected));
      const value = selected && choice.counter ? count : undefined;
      button.setAttribute("aria-label", choice.label + (choice.note?", "+choice.note:"") + (value == null ? "" : ", count " + value));
      if (choice.badge) preview.replaceChildren(choice.badge(value));
      else if (choice.counter) preview.replaceChildren(el("small", value == null ? "No image" : "Count " + value));
    };
  });
  return {node, update:(id, count) => buttons.forEach(update => update(id, count))};
}

// Some technical bases have children in separate appearance groups. Select the
// first approved appearance of a concrete class inheriting these mechanics.
export function equipmentChoice(tool, items, appearanceOptions, thumbnailImage) {
  const variants = visualVariants(items.filter(i => i.id === tool.id || i.parent === tool.id));
  const choice = {id:tool.id, label:tool.name.replace(/ \(base class\)$/, ""), item:variants[0]};
  for (const item of variants) {
    for (const option of appearanceOptions(item)) {
      const image = thumbnailImage(option);
      if (image) return {...choice, item:option.id ? option : item, image};
    }
  }
  return choice;
}

const injuries = {bullet:"bullet_wound", stab:"stab_wound", internal:"internal_injury"};

export function capacityLabel(tool) {
  const n=tool.resources.full_attempts;
  return n==null?"Capacity unknown":tool.resources.delete_if_no_quantity?
    "1 attempt (inferred)":n+" attempts when full";
}

export function surgeryTiles({tools, items, conditions, icons, appearanceOptions, thumbnailImage, coloredBadge, el, onTool, onProcedure}) {
  const equipment = calculatorTiles(el, "equipment", "Surgery equipment",
    tools.map(tool => ({...equipmentChoice(tool, items, appearanceOptions, thumbnailImage), note:capacityLabel(tool)})), onTool);
  const wounds = calculatorTiles(el, "wound", "Injury", Object.entries(injuries).map(([id, injury]) => {
    const condition = conditions.find(c => c.id === injury);
    const icon = icons.find(i => i.id === condition?.icon_id);
    return {
      id,
      label:condition?.name ?? injury.replaceAll("_", " "),
      counter:icon ? icon.type === "COUNTER" : id !== "internal",
      badge:icon?.visual?.path ? value => coloredBadge(icon, value) : null
    };
  }), onProcedure);
  return {
    equipment:equipment.node, wounds:wounds.node,
    bandageBadge(kind, count) {
      const icon = icons.find(i => i.id === "TERJE_BADGE_BANDAGED_" + kind.toUpperCase());
      const node = icon?.visual?.path ? coloredBadge(icon, count) : el("small", "Count " + count);
      node.setAttribute("role", "img");
      node.setAttribute("aria-label", kind + " bandages, count " + count);
      return node;
    },
    update(toolId, procedure, count) {
      equipment.update(toolId);
      wounds.update(procedure, count);
    }
  };
}
