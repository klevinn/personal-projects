
import unittest

from models.facts import Fact, FactPattern, FactTemplate
from models.inference import InferenceRule


class TestFactTemplate(unittest.TestCase):

    def test_instantiate_fact(self):
        template = FactTemplate(
            "can_generate",
            ("?character", "fire")
        )

        fact = template.instantiate({"character": "Ignis"})

        self.assertEqual(
            fact,
            Fact("can_generate", ("Ignis", "fire"))
        )

    def test_instantiate_multiple_variables(self):
        template = FactTemplate(
            "potential_advantage",
            ("?attacker", "?defender")
        )

        fact = template.instantiate({
            "attacker": "Ignis",
            "defender": "Glacia"
        })

        self.assertEqual(
            fact.arguments,
            ("Ignis", "Glacia")
        )

    def test_missing_binding_raises_error(self):
        template = FactTemplate(
            "can_generate",
            ("?character", "fire")
        )

        with self.assertRaises(ValueError):
            template.instantiate({})

    def test_invalid_variable_name(self):
        with self.assertRaises(ValueError):
            FactTemplate("can_generate", ("?", "fire"))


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
