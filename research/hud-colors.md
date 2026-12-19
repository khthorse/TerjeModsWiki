# Medical HUD colors

Pinned upstream revision: e924a028ac68bd433786c4394ee5ec4759998984.

Core.ColorizedHudBadges defaults to true (PluginTerjeSettings.c:330,375). The core HUD uses RGB 220/220/220 for default, 220/220/0 for warning and 220/0/0 for critical. DisplayBadge applies overrides to the icon and counter only when the option is enabled. Leveled badges show Roman numerals I–X, counters show numeric counts. See TerjeCore/Scripts/5_Mission/IngameHud.c:144–228.

TerjeMedicine/Scripts/5_Mission/IngameHud.c:151–195 specifies fixed yellow for concussion, dirty bandages and dirty sutures; fixed red for bullet wounds, internal injury, stab wounds and zombie virus; yellow through level II then red for biohazard, pain, overdose, sepsis, influenza, poison and rabies; yellow through count 8 then red for hematomas. Other medicine badges have no color override in this method. These are badge value rules, not a complete mapping of underlying stat thresholds or treatment priority. Server overrides are unverified. Documentation glyphs are used until atlas sprites are extracted.
