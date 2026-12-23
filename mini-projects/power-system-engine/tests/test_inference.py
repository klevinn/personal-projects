
import unittest

from models.facts import FactPattern, FactTemplate
from models.inference import InferenceRule


class TestInferenceRule(unittest.TestCase):

    def setUp(self):
        self.premises = (
            FactPattern("can_generate", ("?attacker", "fire")),
            FactPattern("can_create", ("?defender", "ordinary_ice")),
            FactPattern("melts", ("fire", "ordinary_ice"))
        )

        self.conclusion = FactTemplate(
            "potential_advantage",
            ("?attacker", "?defender", "fire_against_ice")
        )

    def test_create_inference_rule(self):
        rule = InferenceRule(
            id="fire_vs_ice",
            name="Fire Against Ice",
            premises=self.premises,
            conclusion=self.conclusion
        )

        self.assertEqual(rule.id, "fire_vs_ice")
        self.assertEqual(len(rule.premises), 3)

    def test_rule_requires_at_least_one_premise(self):
        with self.assertRaises(ValueError):
            InferenceRule(
                id="invalid",
                name="Invalid Rule",
                premises=(),
                conclusion=self.conclusion
            )

    def test_rule_rejects_unbound_variables(self):
        invalid_conclusion = FactTemplate(
            "potential_advantage",
            ("?attacker", "?opponent")
        )

        with self.assertRaises(ValueError):
            InferenceRule(
                id="invalid",
                name="Invalid Rule",
                premises=self.premises,
                conclusion=invalid_conclusion
            )

    def test_rule_rejects_empty_id(self):
        with self.assertRaises(ValueError):
            InferenceRule(
                id="",
                name="Invalid Rule",
                premises=self.premises,
                conclusion=self.conclusion
            )


if __name__ == "__main__":
    unittest.main()
