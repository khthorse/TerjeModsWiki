# Surgical equipment capacity, refill and value

Revision e924a028ac68bd433786c4394ee5ec4759998984. DayZ gameplay only. All data is upstream, not verified on IntenZ.

## Resource consumption

Each completed surgery attempt consumes the item quantity (including failed attempts), default 1 unless terjeOverrideSurgeryConsumeQuantity is positive. Without quantity, the item is deleted. A nonempty item can be eligible even if remaining quantity is less than the override cost. SewingKit declares cost 50; vanilla max/min are unknown. Field surgical kit holds 5; IFAK 10; AFAK 20. Field kit is destroyed at zero, whereas IFAK and AFAK persist. Bowl has no local quantity definition; single-use is inferred assuming inherited HasQuantity false.

Source: [ActionBandageBase](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c), [Tools](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Tools/config.cpp), [FixVanilla](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/FixVanilla/config.cpp), [FirstAidKit](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/FirstAidKit/config.cpp).

Rebandaging also consumes quantity using the same override/default logic. Initial bandaging delegates to vanilla after applying Terje effects, so exact resource cost remains open.

## Refill

Combine a medical bowl with instruments (White or Ceramic subclasses of TerjeSurgicalTool_ColorBase) with compatible non-full equipment. The recipe destroys the bowl, adds one quantity to the kit, and sets kit cleanness to zero if the bowl is dirty. Damage eligibility is configured for both ingredients. Refill flag exists for field kit, IFAK and AFAK. No refill from SewingKit declared. [Recipe](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/Recipes/TerjeRefillSurgicalKit.c).

## Hygiene

Dirty equipment item infection chance returned by the entity methods: sewing kit 0.8, bowl 0.8, field kit 0.4, IFAK/AFAK 0.2. Disinfected returns 0. These are not final probabilities: the surgery check multiplies by operator sterility, target sepsis resistance and server modifier; separate operator hand/glove risk remains. Both success and failure trigger checks.

## Inventory and equipment comparison

IFAK 3×3 inventory, 8×2 cargo; AFAK 4×4 inventory, 8×4 cargo. Both configured weight 500 g and restrict cargo to medicalItem flag. Both have bandaging effectivity 3. AFAK has medBloodStop 3 and strength 3 hemostasis for 60 s, IFAK medBloodStop 2 and no locally declared hemostasis. Exact blood-stop interpretation pending. Base surgery odds identical, IFAK internal surgery slower and stab surgery faster. Medical uses consume a shared resource pool where verified; do not assume all bandaging consumes the same cost.

## Calculator models

For independent repeated attempts with unchanged success probability p and n available attempts:
- expected successful operations = n × p, assuming enough eligible wounds and survival;
- probability of at least one success = 1 − (1−p)^n;
- expected attempts to first success with unlimited resources = 1/p, when p > 0.

These are statistical illustrations rather than guarantees; actual damage, infection, interrupted actions, target death and changed equipment/perks are outside the model. Resource-limited chance should be shown alongside per-attempt probability.

## Evidence

See [structured equipment data](../data/surgery-tools.raw.json). All five base equipment records now include consumption and hygiene notes. No vanilla or live server test performed.

See the [W04 follow-up](equipment-surgery.md) for variant inheritance, action eligibility, refill caveats, syringe durability and the calculator audit.
