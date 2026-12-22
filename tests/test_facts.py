"""Guard the facts and evidence consumed by the package generator."""
import json
from pathlib import Path
import unittest

from test_requirements import lint


ROOT = Path(__file__).resolve().parents[1]


class Facts(unittest.TestCase):
    def test_codex_evidence_and_documented_options(self):
        rules = json.loads(lint.RULES_PATH.read_text(encoding="utf-8"))
        url = "https://learn.chatgpt.com/docs/build-skills"
        self.assertIn(url, rules["codex"]["sources"])
        for rule in rules.values():
            self.assertEqual(rule["checked_on"], "2026-12-22")
        for name in ("README.md", "README.ar.md", "skills/descbudget/references/cli.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            for term in (url, "0.176.0", "--codex-descriptions", "--codex-location-prefix",
                         "--codex-max-context-tokens", "omit_skill_descriptions = false"):
                self.assertIn(term, text)

    def test_facts_match_runtime(self):
        product = json.loads((ROOT / "product.json").read_text(encoding="utf-8"))
        facts = {key: item["value"] for key, item in product["facts"].items()}
        rules = json.loads(lint.RULES_PATH.read_text(encoding="utf-8"))
        self.assertEqual(facts, {
            "scripts": len(list(lint.RULES_PATH.parent.glob("*.py"))),
            "dependencies": 0,
            "agents": len(rules),
            "description_limit": lint.DESCRIPTION_LIMIT,
        })
        self.assertRegex(product["repo"], r"^(<owner>|[A-Za-z0-9-]+)/descbudget$")
        for agent, rule in rules.items():
            self.assertEqual(rule["evidence"], product["evidence"][agent]["status"])
            self.assertEqual(rule["sources"], product["evidence"][agent]["sources"])
        self.assertEqual({claim["status"] for claim in product["evidence"].values()},
                         {"PARTIAL", "Estimate based on the local allocation model", "Modeled from bundled precedence rules; compare in the target client", "Estimate based on token-set similarity"})
        for claim in product["evidence"].values():
            path, _, method = claim["test"].split("::")
            self.assertIn(f"def {method}(", (ROOT / path).read_text(encoding="utf-8"))


    def test_collision_evidence_matches_rules_and_readmes(self):
        product = json.loads((ROOT / "product.json").read_text(encoding="utf-8"))
        evidence = product["evidence"]["collisions"]
        rules = json.loads(lint.COLLISION_RULES_PATH.read_text(encoding="utf-8"))
        self.assertEqual(evidence["status"], "Modeled from bundled precedence rules; compare in the target client")
        self.assertEqual(evidence["agents"], {
            agent: lint.COLLISION_EVIDENCE[rule["evidence"]]
            for agent, rule in rules.items() if not agent.startswith("_")
        })
        for path in ("README.md", "README.ar.md"):
            readme = (ROOT / path).read_text(encoding="utf-8")
            for agent, label in evidence["agents"].items():
                if label == "unknown":
                    wording = "No precedence rule recorded" if path == "README.md" else "لا توجد قاعدة موثّقة في المستودع"
                else:
                    wording = f"`{label}`"
                self.assertIn(f"| `{agent}` | {wording} |", readme)
