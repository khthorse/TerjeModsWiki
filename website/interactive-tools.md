# Interactive learning and quick lookup

## Design principle
Every mechanic should have a short answer, a deeper explanation, and where useful an interactive way to test the rule. Calculators are part of the documentation, not a replacement for it.

## Navigation
- Persistent global search (medicine, skills, icons, equipment and condition names).
- Dedicated Tools hub with surgery, wound recovery, overdose and future skill/medical tools.
- Embed the same calculator on relevant wiki articles and perk/equipment detail views; link from quick lookup to the full tool.
- Preserve relevant selections when opening a linked calculator (equipment, procedure, perk rank, server profile). Share state through URL query parameters where feasible.
- Mobile-friendly and keyboard accessible; usable without scrolling through unrelated documentation.

## First tool: Surgery
Inputs: equipment, procedure, operator's surgery perk, Surgeon speed rank, remaining quantity or number of attempts, selected server profile (with evidence status). Compare equipment side by side, show per-attempt probability, expected successful operations and chance of at least one success with available attempts, duration, resource consumption, refill and hygiene. Separate infection risk from success; never promise survival.

All calculators should use shared tested functions and structured data, not hard-coded copies of values. Show assumptions, units, baseline versus selected server overrides and links to source. If a required server setting or item quantity is unknown, show it as unknown or explicitly allow user-supplied assumptions. A calculator must not silently imply verification.

## Learning pattern
1. Explain the mechanic in plain language.
2. Show a concrete example.
3. Offer an inline interactive calculator prefilled with that example.
4. Link detailed source and relevant perks/items.

No website implementation or deployment yet; this is the agreed design direction.
