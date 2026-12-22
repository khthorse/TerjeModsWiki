"""Offline reference cases for the W23 static trace, without a DayZ runtime."""
import json
import unittest
from bisect import bisect_right
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text())


INDEX = read("data/start-screen.raw.json")
RULES = read("data/character-lifecycle.json")
SKILLS = read("data/skills.raw.json")


def default(name):
    return INDEX["settings"]["StartScreen." + name]["default"]


def after_death(xp, reset=False, percentage=-1, modifier=1):
    if reset:
        return 0, True
    if percentage > 0:
        delta = int(-xp * min(1, percentage))
    else:
        delta = int(SKILLS["expLoseOnDeath"] * modifier)
    return max(0, xp + delta), False


def active(xp, paid, requirements):
    level = bisect_right(SKILLS["levels"], xp)
    return max((i for i, need in enumerate(requirements[:paid], 1) if level >= need), default=0)


def gain_allowed(now, stamp, timeout):
    return timeout <= 0 or stamp is None or now >= stamp + timeout


class CharacterLifecycle(unittest.TestCase):
    def test_inventory(self):
        for data in INDEX, RULES, SKILLS:
            self.assertEqual(data["commit"], read("research/source-lock.json")["commit"])
        self.assertEqual(len(INDEX["scripts"]), 56)
        self.assertEqual(len(INDEX["resources"]), 91)
        self.assertEqual(len(INDEX["settings"]), 56)
        self.assertEqual(sum("Respawns_" in p for p in INDEX["templateExamples"]), 8)
        for path, ids in INDEX["templateExamples"].items():
            self.assertIn(path, INDEX["resources"])
            self.assertEqual(len(ids), len(set(ids)))
        for page in RULES["creation"]["pages"]:
            self.assertTrue(default(page + "PageEnabled"))
            for kind in ("Page", "Context"):
                self.assertTrue(any(p.endswith(f"/TerjeStartScreen{kind}{page}.c") for p in INDEX["scripts"]))

    def test_evidence(self):
        for section in ("creation", "allocation", "equipment", "persistence", "souls", "respawn", "passport"):
            stem, method = RULES[section]["source"].split(".")
            matches = [v for p, v in INDEX["scripts"].items() if Path(p).stem == stem]
            self.assertEqual(len(matches), 1)
            self.assertGreater(matches[0][method][0], 0)
        hunter = RULES["equipment"]["hunter"]
        skill = next(s for s in SKILLS["skills"] if s["id"] == hunter["skillId"])
        perk = next(p for p in skill["perks"] if p["id"] == hunter["perkId"])
        self.assertLessEqual(perk["requiredSkillLevels"][hunter["requiredStage"] - 1], hunter["requiredLevel"])

    def test_allocation(self):
        levels = SKILLS["levels"]
        budget = default("SkillsPagePoints")
        for chosen, expected in [([5, 5], [500, 500]), ([0, 10], [0, 1500]), ([6, 5], None)]:
            actual = None
            if sum(chosen) <= budget and all(0 <= n <= len(levels) for n in chosen):
                actual = [levels[n-1] if n else 0 for n in chosen]
            self.assertEqual(actual, expected)

    def test_death_priority_and_boundaries(self):
        self.assertEqual(after_death(250), (150, False))
        self.assertEqual(after_death(99), (0, False))
        self.assertEqual(after_death(250, percentage=0, modifier=0), (250, False))
        self.assertEqual(after_death(251, percentage=.5, modifier=0), (126, False))
        self.assertEqual(after_death(250, percentage=2), (0, False))
        self.assertEqual(after_death(250, reset=True, percentage=.5), (0, True))

    def test_paid_and_active(self):
        needs = [1, 2, 5]
        self.assertEqual([active(x, 2, needs) for x in (250, 150, 99, 200, 500)], [2, 1, 0, 2, 2])

    def test_souls(self):
        step = default("SoulsLongSurviveTime")
        power = default("SoulsLongSurvivePow")
        self.assertEqual([step + int((step*c)**power) for c in range(2)], [14400, 1742400])
        stamp = 100 + 30
        self.assertFalse(gain_allowed(159, stamp, 30))
        self.assertTrue(gain_allowed(160, stamp, 30))
        self.assertTrue(gain_allowed(100, stamp, default("SoulsGainTimeout")))
        self.assertTrue(gain_allowed(100, None, 30))
        cap = max(1, default("SoulsMaxCount"))
        delta = RULES["souls"]["deathDelta"]
        self.assertEqual([min(cap, max(0, x + delta)) for x in (0, 1, 3, 9)], [0, 0, 2, 7])
        chances = [default("SoulsOnKill" + key + "Chance") for key in RULES["souls"]["killSettings"]]
        self.assertEqual(chances, [1, .25, .01, .05])

    def test_conditions_and_equipment(self):
        self.assertEqual(len(INDEX["conditions"]), 20)
        for tag in ("SkillLevel", "SkillPerk", "Timeout", "One", "Any", "All"):
            entry = INDEX["conditions"][tag]
            self.assertEqual(Path(entry["path"]).stem, entry["symbol"])
        remaining = 20
        accepted = []
        for cost in [5, -1, 15, 1, 0]:
            if cost >= 0:
                remaining -= cost
                if remaining >= 0:
                    accepted.append(cost)
        self.assertEqual(accepted, [5, 15])

    def test_last_draw_and_issue_marker(self):
        attempts = default("MapPageAttempts")
        draws = [False] * attempts
        chosen = next(i for i, safe in enumerate(draws, 1) if safe or i == attempts)
        self.assertEqual(chosen, 8)
        self.assertFalse(default("PassportSpawn"))
        self.assertFalse(default("PassportSpawnOnce"))
        self.assertEqual(RULES["passport"]["class"], "TerjePassport")
