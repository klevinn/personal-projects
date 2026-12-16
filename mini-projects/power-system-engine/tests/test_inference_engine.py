
import unittest

from models.facts import Fact, FactPattern, FactTemplate, TruthValue
from models.inference import InferenceRule
from engine.inference import InferenceEngine, KnowledgeBase


class TestKnowledgeBase(unittest.TestCase):

    def test_add_fact(self):
        knowledge_base = KnowledgeBase()

        fact = Fact("can_generate", ("Ignis", "fire"))

        self.assertTrue(knowledge_base.add_fact(fact))
        self.assertEqual(knowledge_base.get_facts(), (fact,))

    def test_duplicate_fact_is_rejected(self):
        knowledge_base = KnowledgeBase()
        fact = Fact("can_generate", ("Ignis", "fire"))

        self.assertTrue(knowledge_base.add_fact(fact))
        self.assertFalse(knowledge_base.add_fact(fact))

        self.assertEqual(len(knowledge_base.get_facts()), 1)

    def test_false_fact_is_not_a_positive_match(self):
        knowledge_base = KnowledgeBase([
            Fact(
                "can_generate",
                ("Glacia", "fire"),
                TruthValue.FALSE
            )
        ])

        pattern = FactPattern(
            "can_generate",
            ("?character", "fire")
        )

        self.assertEqual(knowledge_base.find(pattern), ())

    def test_conflicting_facts_are_detected(self):
        knowledge_base = KnowledgeBase([
            Fact("can_generate", ("Ignis", "fire")),
            Fact(
                "can_generate",
                ("Ignis", "fire"),
                TruthValue.FALSE
            )
        ])

        self.assertTrue(
            knowledge_base.is_conflicted(
                "can_generate",
                ("Ignis", "fire")
            )
        )

    def test_conflicting_facts_cannot_match(self):
        knowledge_base = KnowledgeBase([
            Fact("can_generate", ("Ignis", "fire")),
            Fact(
                "can_generate",
                ("Ignis", "fire"),
                TruthValue.FALSE
            )
        ])

        pattern = FactPattern(
            "can_generate",
            ("?character", "fire")
        )

        self.assertEqual(knowledge_base.find(pattern), ())


class TestInferenceEngine(unittest.TestCase):

    def setUp(self):
        self.engine = InferenceEngine()

    def test_single_premise_inference(self):
        facts = [
            Fact("can_generate", ("Ignis", "fire"))
        ]

        rule = InferenceRule(
            id="fire_user",
            name="Fire User Recognition",
            premises=(
                FactPattern(
                    "can_generate",
                    ("?character", "fire")
                ),
            ),
            conclusion=FactTemplate(
                "is_fire_user",
                ("?character",)
            )
        )

        result = self.engine.run(facts, [rule])

        self.assertIn(
            Fact("is_fire_user", ("Ignis",)),
            result.derived_facts
        )

    def test_multiple_premises(self):
        facts = [
            Fact("can_generate", ("Ignis", "fire")),
            Fact("can_create", ("Glacia", "ordinary_ice")),
            Fact("melts", ("fire", "ordinary_ice"))
        ]

        rule = InferenceRule(
            id="fire_vs_ice",
            name="Fire Against Ice",
            premises=(
                FactPattern(
                    "can_generate",
                    ("?attacker", "fire")
                ),
                FactPattern(
                    "can_create",
                    ("?defender", "ordinary_ice")
                ),
                FactPattern(
                    "melts",
                    ("fire", "ordinary_ice")
                )
            ),
            conclusion=FactTemplate(
                "potential_advantage",
                ("?attacker", "?defender")
            )
        )

        result = self.engine.run(facts, [rule])

        expected = Fact(
            "potential_advantage",
            ("Ignis", "Glacia")
        )

        self.assertIn(expected, result.derived_facts)

    def test_cross_premise_variables_must_match(self):
        facts = [
            Fact("owns", ("Ignis", "fire")),
            Fact("likes", ("Glacia", "fire"))
        ]

        rule = InferenceRule(
            id="ownership_and_preference",
            name="Ownership and Preference",
            premises=(
                FactPattern("owns", ("?character", "?element")),
                FactPattern("likes", ("?character", "?element"))
            ),
            conclusion=FactTemplate(
                "confirmed_interest",
                ("?character", "?element")
            )
        )

        result = self.engine.run(facts, [rule])

        self.assertEqual(result.derived_facts, ())

    def test_matching_cross_premise_variables(self):
        facts = [
            Fact("owns", ("Ignis", "fire")),
            Fact("likes", ("Ignis", "fire"))
        ]

        rule = InferenceRule(
            id="ownership_and_preference",
            name="Ownership and Preference",
            premises=(
                FactPattern("owns", ("?character", "?element")),
                FactPattern("likes", ("?character", "?element"))
            ),
            conclusion=FactTemplate(
                "confirmed_interest",
                ("?character", "?element")
            )
        )

        result = self.engine.run(facts, [rule])

        self.assertIn(
            Fact("confirmed_interest", ("Ignis", "fire")),
            result.derived_facts
        )

    def test_forward_chaining(self):
        facts = [
            Fact("can_generate", ("Ignis", "fire"))
        ]

        rule_one = InferenceRule(
            id="rule_one",
            name="Identify Fire User",
            premises=(
                FactPattern(
                    "can_generate",
                    ("?character", "fire")
                ),
            ),
            conclusion=FactTemplate(
                "has_fire_ability",
                ("?character",)
            )
        )

        rule_two = InferenceRule(
            id="rule_two",
            name="Identify Elemental User",
            premises=(
                FactPattern(
                    "has_fire_ability",
                    ("?character",)
                ),
            ),
            conclusion=FactTemplate(
                "is_elemental_user",
                ("?character",)
            )
        )

        result = self.engine.run(facts, [rule_one, rule_two])

        self.assertIn(
            Fact("has_fire_ability", ("Ignis",)),
            result.facts
        )

        self.assertIn(
            Fact("is_elemental_user", ("Ignis",)),
            result.facts
        )

    def test_duplicate_conclusions_are_prevented(self):
        facts = [
            Fact("can_generate", ("Ignis", "fire"))
        ]

        rule = InferenceRule(
            id="fire_user",
            name="Fire User Recognition",
            premises=(
                FactPattern(
                    "can_generate",
                    ("?character", "fire")
                ),
            ),
            conclusion=FactTemplate(
                "is_fire_user",
                ("?character",)
            )
        )

        result = self.engine.run(facts, [rule])

        self.assertEqual(len(result.derived_facts), 1)

        self.assertEqual(
            len(set(result.facts)),
            len(result.facts)
        )

    def test_derivation_records_are_created(self):
        facts = [
            Fact("can_generate", ("Ignis", "fire"))
        ]

        rule = InferenceRule(
            id="fire_user",
            name="Fire User Recognition",
            premises=(
                FactPattern(
                    "can_generate",
                    ("?character", "fire")
                ),
            ),
            conclusion=FactTemplate(
                "is_fire_user",
                ("?character",)
            )
        )

        result = self.engine.run(facts, [rule])

        self.assertEqual(len(result.derivations), 1)

        derivation = result.derivations[0]

        self.assertEqual(derivation.rule_id, "fire_user")
        self.assertEqual(derivation.rule_name, "Fire User Recognition")
        self.assertEqual(
            derivation.conclusion,
            Fact("is_fire_user", ("Ignis",))
        )

        self.assertEqual(
            derivation.premises,
            (facts[0],)
        )

    def test_circular_rules_terminate(self):
        facts = [
            Fact("first_state", ("Ignis",))
        ]

        rule_one = InferenceRule(
            id="first_to_second",
            name="First to Second",
            premises=(
                FactPattern("first_state", ("?character",)),
            ),
            conclusion=FactTemplate(
                "second_state",
                ("?character",)
            )
        )

        rule_two = InferenceRule(
            id="second_to_first",
            name="Second to First",
            premises=(
                FactPattern("second_state", ("?character",)),
            ),
            conclusion=FactTemplate(
                "first_state",
                ("?character",)
            )
        )

        result = self.engine.run(facts, [rule_one, rule_two])

        self.assertIn(
            Fact("second_state", ("Ignis",)),
            result.facts
        )

        self.assertLessEqual(result.iterations, 3)

    def test_conflicting_premise_is_not_used(self):
        facts = [
            Fact("can_generate", ("Ignis", "fire")),
            Fact(
                "can_generate",
                ("Ignis", "fire"),
                TruthValue.FALSE
            )
        ]

        rule = InferenceRule(
            id="fire_user",
            name="Fire User Recognition",
            premises=(
                FactPattern(
                    "can_generate",
                    ("?character", "fire")
                ),
            ),
            conclusion=FactTemplate(
                "is_fire_user",
                ("?character",)
            )
        )

        result = self.engine.run(facts, [rule])

        self.assertEqual(result.derived_facts, ())

    def test_duplicate_rule_ids_are_rejected(self):
        rule = InferenceRule(
            id="duplicate",
            name="Test Rule",
            premises=(
                FactPattern("owns", ("?character", "fire")),
            ),
            conclusion=FactTemplate(
                "uses_fire",
                ("?character",)
            )
        )

        with self.assertRaises(ValueError):
            self.engine.run([], [rule, rule])


if __name__ == "__main__":
    unittest.main()
