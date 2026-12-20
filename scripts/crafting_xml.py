"""Inspect a trusted TerjeCore Recipes.xml locally. Never execute conditions."""
import argparse
import json
import xml.etree.ElementTree as ET

INGREDIENT = dict(singleUse=False, minQuantity=-1, maxQuantity=-1,
                  minDamage=-1, maxDamage=-1, addHealth=0, setHealth=-1, addQuantity=0)
RESULT = dict(setFullQuantity=False, setQuantity=-1, setHealth=-1,
              inheritsHealth=-1, inheritsColor=-1, spawnMode=-2)


def attributes(node, defaults):
    values = defaults.copy()
    for key, value in node.attrib.items():
        if key in defaults:
            if isinstance(defaults[key], bool):
                values[key] = value == "1"
            elif key in ("inheritsHealth", "inheritsColor", "spawnMode"):
                values[key] = int(value)
            else:
                values[key] = float(value)
    return values


def profile(root, profile_id):
    if root.tag != "Recipes":
        raise ValueError("Expected Recipes root")
    rows = {}
    for index, node in enumerate(root.findall("Recipe")):
        warnings, slots, results = [], [], []
        for key in ("FirstIngredient", "SecondIngredient"):
            slot = node.find(key)
            items = [] if slot is None else [c.text.strip() for c in slot.findall("Item")
                                             if c.text and c.text.strip()]
            if not items:
                warnings.append("Missing alternatives in " + key)
            slots.append(dict(items=items, fields=attributes(slot, INGREDIENT) if slot is not None else None))
        for child in node.findall("CraftingResults/Result"):
            if child.text and child.text.strip():
                results.append(dict(item=child.text.strip(), fields=attributes(child, RESULT)))
        if len(results) > 10:
            warnings.append("Exceeds vanilla MAXIMUM_RESULTS")
        conditions = node.find("Conditions")
        time = float(node.get("time", "-1"))
        rows[f"TerjeCustomRecipe/{profile_id}/{index}"] = dict(
            runtime="TerjeCustomRecipe", name=node.get("displayName", "UNKNOWN RECIPE"),
            enabled=node.get("enabled") == "1", instant=time < 0, animationLength=max(time, 0),
            slots=slots, results=results, warnings=warnings,
            conditions=None if conditions is None else ET.tostring(conditions, encoding="unicode").strip())
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("profile_id")
    args = parser.parse_args()
    print(json.dumps(profile(ET.parse(args.source).getroot(), args.profile_id), indent=2, allow_nan=False))
