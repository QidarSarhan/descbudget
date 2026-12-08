"""Guard the facts and evidence consumed by the package generator."""
import json
from pathlib import Path
import unittest

from test_requirements import lint


ROOT = Path(__file__).resolve().parents[1]


class Facts(unittest.TestCase):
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
                         {"PARTIAL", "UNVERIFIED"})
        for claim in product["evidence"].values():
            path, _, method = claim["test"].split("::")
            self.assertIn(f"def {method}(", (ROOT / path).read_text(encoding="utf-8"))


    def test_collision_evidence_matches_rules_and_readmes(self):
        product = json.loads((ROOT / "product.json").read_text(encoding="utf-8"))
        evidence = product["evidence"]["collisions"]
        rules = json.loads(lint.COLLISION_RULES_PATH.read_text(encoding="utf-8"))
        self.assertEqual(evidence["status"], "UNVERIFIED")
        self.assertEqual(evidence["agents"], {
            agent: lint.COLLISION_EVIDENCE[rule["evidence"]]
            for agent, rule in rules.items() if not agent.startswith("_")
        })
        for path in ("README.md", "README.ar.md"):
            readme = (ROOT / path).read_text(encoding="utf-8")
            for agent, label in evidence["agents"].items():
                self.assertIn(f"| `{agent}` | `{label}` |", readme)
