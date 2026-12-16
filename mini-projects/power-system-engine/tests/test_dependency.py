
import unittest

from models.facts import Fact, FactPattern, FactTemplate
from models.inference import InferenceRule
from engine.inference import InferenceEngine


class TestDependencyTracking(unittest.TestCase):

    def setUp(self):
        self.engine = InferenceEngine()

        self.initial_fact = Fact(
            "can_generate",
            ("Ignis", "fire")
        )

        self.rule_one = InferenceRule(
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

        self.rule_two = InferenceRule(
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

        self.result = self.engine.run(
            [self.initial_fact],
            [self.rule_one, self.rule_two]
        )

    def test_initial_fact_is_identified(self):
        dependency = self.result.get_dependency(self.initial_fact)

        self.assertIsNotNone(dependency)
        self.assertTrue(dependency.is_initial)

    def test_derived_fact_is_not_initial(self):
        fact = Fact("has_fire_ability", ("Ignis",))
        dependency = self.result.get_dependency(fact)

        self.assertIsNotNone(dependency)
        self.assertFalse(dependency.is_initial)

    def test_direct_dependency_is_recorded(self):
        fact = Fact("has_fire_ability", ("Ignis",))
        dependency = self.result.get_dependency(fact)

        self.assertEqual(
            dependency.direct_dependencies,
            (self.initial_fact,)
        )

    def test_multiple_step_root_dependency(self):
        fact = Fact("is_elemental_user", ("Ignis",))

        self.assertEqual(
            self.result.get_root_facts(fact),
            (self.initial_fact,)
        )

    def test_derivation_id_is_recorded(self):
        fact = Fact("has_fire_ability", ("Ignis",))
        dependency = self.result.get_dependency(fact)

        self.assertEqual(dependency.derivation_ids, (1,))

    def test_missing_fact_returns_none(self):
        fact = Fact("unknown_fact", ("Ignis",))

        self.assertIsNone(self.result.get_dependency(fact))

    def test_missing_fact_has_no_roots(self):
        fact = Fact("unknown_fact", ("Ignis",))

        self.assertEqual(
            self.result.get_root_facts(fact),
            ()
        )

    def test_multiple_original_facts_support_conclusion(self):
        facts = [
            Fact("owns", ("Ignis", "fire")),
            Fact("likes", ("Ignis", "fire"))
        ]

        rule = InferenceRule(
            id="combined_rule",
            name="Combined Evidence",
            premises=(
                FactPattern("owns", ("?character", "fire")),
                FactPattern("likes", ("?character", "fire"))
            ),
            conclusion=FactTemplate(
                "confirmed_interest",
                ("?character",)
            )
        )

        result = self.engine.run(facts, [rule])

        conclusion = Fact("confirmed_interest", ("Ignis",))

        self.assertEqual(
            set(result.get_root_facts(conclusion)),
            set(facts)
        )

    def test_multiple_derivations_are_tracked(self):
        facts = [
            Fact("owns_fire", ("Ignis",)),
            Fact("controls_fire", ("Ignis",))
        ]

        rule_one = InferenceRule(
            id="ownership",
            name="Ownership Evidence",
            premises=(
                FactPattern("owns_fire", ("?character",)),
            ),
            conclusion=FactTemplate(
                "fire_user",
                ("?character",)
            )
        )

        rule_two = InferenceRule(
            id="control",
            name="Control Evidence",
            premises=(
                FactPattern("controls_fire", ("?character",)),
            ),
            conclusion=FactTemplate(
                "fire_user",
                ("?character",)
            )
        )

        result = self.engine.run(facts, [rule_one, rule_two])

        conclusion = Fact("fire_user", ("Ignis",))
        dependency = result.get_dependency(conclusion)

        self.assertEqual(len(dependency.derivation_ids), 2)

        self.assertEqual(
            set(dependency.root_facts),
            set(facts)
        )

    def test_initial_fact_can_also_have_a_derivation(self):
        initial = Fact("fire_user", ("Ignis",))

        rule = InferenceRule(
            id="identify_fire_user",
            name="Identify Fire User",
            premises=(
                FactPattern("owns_fire", ("?character",)),
            ),
            conclusion=FactTemplate(
                "fire_user",
                ("?character",)
            )
        )

        result = self.engine.run(
            [initial, Fact("owns_fire", ("Ignis",))],
            [rule]
        )

        dependency = result.get_dependency(initial)

        self.assertTrue(dependency.is_initial)
        self.assertEqual(len(dependency.derivation_ids), 1)


if __name__ == "__main__":
    unittest.main()
