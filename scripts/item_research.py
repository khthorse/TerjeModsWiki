"""Join local resolved item configs with public script and reviewed catalogue evidence."""
import argparse
import json
from pathlib import Path
import re
import sqlite3

from scripts import enforce_index as idx

KEY = re.compile(r'^    ("(?:\\.|[^"\\])*"): \{(?:\r?\n)?$')
IDENT = re.compile(r"^[A-Za-z_][A-Za-z_0-9]*$")
SELECTED = {
    "": ("weight", "itemSize", "itemsCargoSize", "itemInfo", "varQuantityInit",
         "varQuantityMin", "varQuantityMax", "varQuantityDestroyOnMin",
         "repairableWithKits", "repairCosts", "terjeSkinningExpModifier",
         "terjeSkinningKnifeDamageModifier", "terjeOnButchFishingExp"),
    "DamageSystem/GlobalHealth/Health": ("hitpoints",),
    "Cargo": ("itemsCargoSize",),
    "EnergyManager": ("energyAtSpawn", "energyStorageMax", "energyUsagePerSecond"),
}


def iter_config_classes(path, identifiers=None):
    """Select records from the resolver's pretty-printed full JSON in one pass.

    This is an export reader, not another config parser. Full resolver snapshots
    can be very large. Read only requested CfgVehicles records and their nested
    blocks, preserving case and provenance. Other export formats are rejected.
    """
    names = None if identifiers is None else set(identifiers)
    with open(path, encoding="utf-8-sig") as stream:
        for line in stream:
            if line.rstrip("\r\n") == '  "classes": {':
                break
        else:
            raise ValueError("Expected full pretty-printed dayz_config snapshot with classes")
        for line in stream:
            if line.rstrip("\r\n") in ("  },", "  }"):
                return
            match = KEY.fullmatch(line)
            if not match:
                raise ValueError("Unexpected format in config classes object")
            key = json.loads(match[1])
            parts = key.split("/")
            wanted = len(parts) >= 2 and parts[0].casefold() == "cfgvehicles" and (names is None or parts[1] in names)
            lines = ["{"] if wanted else None
            for part in stream:
                if part.rstrip("\r\n") in ("    },", "    }"):
                    if wanted:
                        yield key, json.loads("".join(lines) + "}")
                    break
                if wanted:
                    lines.append(part)
            else:
                raise ValueError("Incomplete config class record")
    raise ValueError("Incomplete config classes object")


def read_config_classes(path, identifiers):
    return dict(iter_config_classes(path, identifiers))


def config_evidence(records, name):
    matches = sorted(k for k in records if len(k.split("/")) == 2 and
                     k.split("/")[0].casefold() == "cfgvehicles" and k.split("/")[1] == name)
    if len(matches) != 1:
        return {"status":"ambiguous" if matches else "not_found", "candidate_paths":matches}
    path = matches[0]
    row = records[path]
    return {"status":"resolved_record", "path":path, "record":row,
            "nested":{k[len(path)+1:]:v for k,v in sorted(records.items()) if k.startswith(path+"/")},
            "scope":"provided local resolver snapshot; game build and load order not independently established"}


def compact_config(config):
    if config["status"] != "resolved_record":
        return config
    row = config["record"]
    values = {}
    for nested, keys in SELECTED.items():
        block = row if not nested else config["nested"].get(nested, {})
        for key in keys:
            prop = block.get("properties", {}).get(key)
            if prop is not None:
                label = (nested+"/" if nested else "")+key
                # Retain completeness separately from property status.
                history = prop.get("history", [])
                last = history[-1] if history else {}
                values[label] = {k:prop.get(k) for k in ("value","status","declaring","inherited")}
                values[label]["complete_ancestry"] = block.get("complete")
                values[label]["last_declaration"] = {k:last[k] for k in ("source","unit","line","path","op") if k in last}
    return {"status":config["status"],"scope":config["scope"],"path":config["path"],
            "complete":row.get("complete"),"chain":row.get("chain",[]),"properties":values}


def cfg_ancestors(config):
    if config["status"] != "resolved_record":
        return []
    # Configuration ancestry is a separate namespace from script ancestry.
    return [p.split("/")[1] for p in config["record"].get("chain",[])[1:]
            if len(p.split("/"))==2 and p.split("/")[0].casefold()=="cfgvehicles"]


def recipe_candidates(recipes,name,ancestors):
    matches = []
    for recipe, record in sorted(recipes.items()):
        roles = {}
        for n, slot in enumerate(record.get("inputs", [])):
            roles[f"ingredient_{n}"] = slot
        for role in ("tools","outputs","spawns"):
            roles[role] = record.get(role, [])
        links = []
        for role, ids in roles.items():
            if name in ids:
                links.append({"role":role,"identifier":name,"relation":"exact"})
            # A parent ingredient may accept descendants; a parent output is
            # not evidence that a particular descendant will be produced.
            if role.startswith("ingredient_") or role=="tools":
                links.extend({"role":role,"identifier":a,"relation":"config_ancestor_candidate"}
                             for a in dict.fromkeys(ancestors) if a in ids and a!=name)
        if links:
            evidence = {k:record[k] for k in ("state","behavior","category","modules","sources",
                         "events","fields","settings","perks") if k in record}
            matches.append({"recipe":recipe,"matches":links,**evidence})
    return matches


def script_link(db,snapshot,name,ancestors):
    for candidate in dict.fromkeys([name]+ancestors):
        classes = idx.records(db,snapshot,"class",name=candidate)
        if not any(not c["owner"] and not c["forward"] for c in classes):
            continue
        chain = idx.ancestry(db,snapshot,candidate)
        owners = list(dict.fromkeys(c["qualified"] for c in chain["declarations"] if not c["owner"]))
        edges = sorted({(c["qualified"],c["parent"]) for c in chain["declarations"]
                        if not c["owner"] and c["parent"]})
        return {"status":"exact_name_candidate" if candidate==name else "config_ancestor_candidate",
                "linked_class":candidate,"ancestry":chain,"owners":owners,
                "inheritance_edges":[{"child":c,"parent":p} for c,p in edges],
                "scope":"name-based lexical link; not a verified engine type mapping"}
    return {"status":"no_script_link","owners":[]}


def action_candidates(link, registrations, declared_classes):
    result = []
    for ref in registrations:
        if ref["owner"] not in link["owners"]:
            continue
        argument = ref.get("args","").strip()
        declared = bool(IDENT.fullmatch(argument) and argument in declared_classes)
        result.append({**ref,"action":argument if declared else None,
                       "argument_resolution":"declared_class_candidate" if declared else "unresolved_argument",
                       "relationship":"linked_class" if ref["owner"]==link.get("linked_class") else "script_ancestor",
                       "scope":"lexical registration or removal; effective availability unresolved"})
    return result


def references_for_owners(db,snapshot,owners):
    if not owners:
        return []
    rows = []
    # Keep the query below SQLite's variable limit for large ancestries.
    for i in range(0,len(owners),200):
        batch = owners[i:i+200]
        sql = ("SELECT f.source,f.path,s.revision,y.ordinal,y.payload,r.payload AS ref"+idx.JOIN+
               " JOIN refs r ON r.oid=y.oid AND r.version=y.version AND r.ordinal=y.ordinal"
               " WHERE f.snapshot=? AND y.owner IN ("+",".join("?" for _ in batch)+")"
               " AND r.kind IN ('setting','perk_or_modifier','xp','config')"
               " ORDER BY f.source,f.path,y.ordinal,r.rowid")
        for row in db.execute(sql,[snapshot,*batch]):
            symbol = idx.provenance(row)
            ref = json.loads(row["ref"])
            ref.pop("symbol",None)
            rows.append(dict(ref,source=symbol["source"],revision=symbol["revision"],
                             path=symbol["path"],owner=symbol["owner"],method=symbol["name"]))
    return rows


def datasets(pins):
    def read(filename):
        return json.loads((idx.ROOT/"data"/filename).read_text(encoding="utf-8"))
    expected = {"terje":pins.get("mod"),"dayz":pins.get("dayz")}
    recipes = read("crafting.json")
    skills = read("skills.raw.json")
    survival = read("survival-tools.json")
    catalogue = read("item-catalog.raw.json")
    settings = [read("server-settings.raw.json"),read("medicine-settings.raw.json")]
    compatible = {"crafting":recipes["revisions"]==expected,
                  "skills":skills["commit"]==pins.get("mod"),
                  "survival_tools":survival["revisions"]==expected,
                  "settings":all(d["source"]["commit"]==pins.get("mod") for d in settings),
                  "catalogue_mod_pin":catalogue["source"]["commit"]==pins.get("mod")}
    return {
        "compatible":compatible,
        "recipes":recipes["recipes"] if compatible["crafting"] else {},
        "skills":{s["id"]+":"+p["id"]:p for s in skills["skills"] for p in s["perks"]} if compatible["skills"] else {},
        "modifiers":{s["id"]+":"+m["id"]:m for s in skills["skills"] for m in s.get("modifiers",[])} if compatible["skills"] else {},
        "catalogue":{e["id"]:e for e in catalogue["entries"]} if compatible["catalogue_mod_pin"] else {},
        "settings":[r for d in settings for r in d["entries"]] if compatible["settings"] else [],
        "survival":survival["items"] if compatible["survival_tools"] else {},
    }


def item_packet(db,snapshot,name,config_records,data,registrations):
    config = config_evidence(config_records,name) if config_records is not None else {"status":"not_supplied"}
    ancestors = cfg_ancestors(config)
    link = script_link(db,snapshot,name,ancestors)
    possible_names = {r.get("args","").strip() for r in registrations if r["owner"] in link["owners"]}
    declared_classes = {n for n in possible_names if IDENT.fullmatch(n) and
                        any(not c["owner"] and not c["forward"] for c in idx.records(db,snapshot,"class",name=n))}
    actions = action_candidates(link,registrations,declared_classes)
    recipes = recipe_candidates(data["recipes"],name,ancestors)
    action_names = sorted({a["action"] for a in actions if a["action"]})
    # Action and recipe declarations are candidates; no claim that the action
    # is available or recipe condition succeeds for this particular item.
    related = sorted(set(link["owners"])|set(action_names)|{r["recipe"] for r in recipes})
    declarations = {n:idx.records(db,snapshot,"class",name=n) for n in action_names}
    recipe_declarations = {r["recipe"]:idx.records(db,snapshot,"class",name=r["recipe"]) for r in recipes}
    refs = references_for_owners(db,snapshot,related)
    setting_ids = {r["target"] for r in refs if r["kind"]=="setting"}
    perk_ids = {r["target"] for r in refs if r["kind"]=="perk_or_modifier"}
    for r in recipes:
        setting_ids.update(r.get("settings",[]))
        perk_ids.update(r.get("perks",[]))
    return {"item":name,"config":config,"script_link":link,"actions":actions,
            "action_declarations":declarations,"recipes":recipes,
            "recipe_declarations":recipe_declarations,"related_references":refs,
            "setting_candidates":[r for r in data["settings"] if r["symbol"] in setting_ids],
            "perk_candidates":{p:data["skills"][p] for p in sorted(perk_ids) if p in data["skills"]},
            "unresolved_setting_symbols":sorted(setting_ids-{r["symbol"] for r in data["settings"]}),
            "modifier_candidates":{p:data.get("modifiers",{})[p] for p in sorted(perk_ids) if p in data.get("modifiers",{})},
            "unresolved_perk_or_modifier_ids":sorted(perk_ids-data["skills"].keys()-data.get("modifiers",{}).keys()),
            "catalogue_entry":data.get("catalogue",{}).get(name),
            "existing_survival_fixture":data["survival"].get(name)}


def summary(packet):
    recipes = packet["recipes"]
    exact = sum(any(m["relation"]=="exact" for m in r["matches"]) for r in recipes)
    link = packet["script_link"]
    return {"item":packet["item"],"config":compact_config(packet["config"]),
            "script_link":{k:link[k] for k in ("status","linked_class","owners","inheritance_edges","scope") if k in link},
            "script_ancestry_gaps":link.get("ancestry",{}).get("gaps",[]),
            "action_registration_candidates":sorted({r["action"] for r in packet["actions"] if r["action"] and r["target"]=="AddAction"}),
            "action_removal_candidates":sorted({r["action"] for r in packet["actions"] if r["action"] and r["target"]=="RemoveAction"}),
            "direct_action_candidates":sorted({r["action"] for r in packet["actions"] if r["action"] and r["target"]=="AddAction" and r["relationship"]=="linked_class"}),
            "inherited_action_candidates":sorted({r["action"] for r in packet["actions"] if r["action"] and r["target"]=="AddAction" and r["relationship"]=="script_ancestor"}),
            "action_occurrences":len(packet["actions"]),
            "unresolved_action_arguments":sorted({r.get("args","") for r in packet["actions"] if r["action"] is None}),
            "unresolved_action_occurrences":sum(r["action"] is None for r in packet["actions"]),
            "recipe_candidates":len(recipes),"exact_recipe_candidates":exact,
            "ancestor_only_recipe_candidates":len(recipes)-exact,
            "recipe_ids":[r["recipe"] for r in recipes],
            "setting_candidates":len(packet["setting_candidates"]),
            "perk_candidates":sorted(packet["perk_candidates"]),
            "modifier_candidates":sorted(packet["modifier_candidates"]),
            "catalogue_name":(packet["catalogue_entry"] or {}).get("name"),
            "existing_survival_fixture":packet["existing_survival_fixture"]}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--db",required=True,type=Path)
    cli.add_argument("--snapshot",default="locked")
    config_input=cli.add_mutually_exclusive_group()
    config_input.add_argument("--config",type=Path,help="Full pretty-printed private dayz_config export")
    config_input.add_argument("--config-db",type=Path,help="Local imported config index")
    cli.add_argument("--config-snapshot",default="local")
    cli.add_argument("--summary-only",action="store_true")
    cli.add_argument("items",nargs="+")
    args=cli.parse_args()
    if any(not IDENT.fullmatch(n) for n in args.items):
        cli.error("Use exact item class identifiers")
    # Read-only; a missing or mistyped database cannot be created.
    db=sqlite3.connect(args.db.resolve().as_uri()+"?mode=ro",uri=True)
    db.row_factory=sqlite3.Row
    try:
        pins=dict(db.execute("SELECT source,revision FROM sources WHERE snapshot=?",(args.snapshot,)))
        if not pins:
            cli.error("Unknown snapshot: "+args.snapshot)
        data=datasets(pins)
        config=read_config_classes(args.config,args.items) if args.config else None
        if args.config_db:
            from scripts import config_index
            config=config_index.read_records(args.config_db,args.config_snapshot,args.items)
        registrations=[r for target in ("AddAction","RemoveAction") for r in idx.references(db,args.snapshot,"call",target)]
        packets=[item_packet(db,args.snapshot,n,config,data,registrations) for n in dict.fromkeys(args.items)]
        out={"scope":"candidate static item evidence; no runtime or server verification",
             "source_revisions":pins,"fixture_pin_matches":data["compatible"],
             "config_input":"indexed_snapshot" if args.config_db else "full_export" if args.config else "not_supplied",
             "config_snapshot":args.config_snapshot if args.config_db else None,
             "items":[summary(p) for p in packets] if args.summary_only else packets}
        print(json.dumps(out,ensure_ascii=False,indent=2))
    finally:
        db.close()


if __name__=="__main__":
    main()
