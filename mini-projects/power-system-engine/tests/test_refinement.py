
import unittest

from models.facts import Fact, FactPattern, FactTemplate, TruthValue
from models.inference import InferenceRule
from engine.inference import InferenceEngine


class TestInferenceRefinement(unittest.TestCase):

    def setUp(self):
        self.engine = InferenceEngine()

    @staticmethod
    def make_rule(rule_id, source, destination):
        return InferenceRule(
            id=rule_id,
            name=rule_id,
            premises=(
                FactPattern(source, ("?character",)),
            ),
            conclusion=FactTemplate(
                destination,
                ("?character",)
            )
        )

    def test_long_inference_chain(self):
        facts = [Fact("state_0", ("Ignis",))]

        rules = [
            self.make_rule(
                f"rule_{i}",
                f"state_{i}",
                f"state_{i + 1}"
            )
            for i in range(15)
        ]

        result = self.engine.run(facts, rules)

        expected = Fact("state_15", ("Ignis",))

        self.assertIn(expected, result.facts)
        self.assertEqual(len(result.derived_facts), 15)

    def test_rule_order_does_not_change_final_facts(self):
        facts = [Fact("state_0", ("Ignis",))]

        rule_one = self.make_rule(
            "rule_one",
            "state_0",
            "state_1"
        )

        rule_two = self.make_rule(
            "rule_two",
            "state_1",
            "state_2"
        )

        forward = self.engine.run(
            facts,
            [rule_one, rule_two]
        )

        reverse = self.engine.run(
            facts,
            [rule_two, rule_one]
        )

        self.assertEqual(
            set(forward.facts),
            set(reverse.facts)
        )

    def test_alternative_support_paths_remain_separate(self):
        facts = [
            Fact("owns_fire", ("Ignis",)),
            Fact("controls_fire", ("Ignis",))
        ]

        rule_one = self.make_rule(
            "ownership",
            "owns_fire",
            "fire_user"
        )

        rule_two = self.make_rule(
            "control",
            "controls_fire",
            "fire_user"
        )

        result = self.engine.run(facts, [rule_one, rule_two])

        conclusion = Fact("fire_user", ("Ignis",))
        dependency = result.get_dependency(conclusion)

        expected_supports = {
            (facts[0],),
            (facts[1],)
        }

        self.assertEqual(
            {frozenset(support) for support in dependency.root_supports},
            {frozenset(support) for support in expected_supports}
        )

    def test_multiple_premises_form_one_complete_support_path(self):
        facts = [
            Fact("owns_fire", ("Ignis",)),
            Fact("likes_fire", ("Ignis",))
        ]

        rule = InferenceRule(
            id="combined",
            name="Combined Evidence",
            premises=(
                FactPattern("owns_fire", ("?character",)),
                FactPattern("likes_fire", ("?character",))
            ),
            conclusion=FactTemplate(
                "confirmed_interest",
                ("?character",)
            )
        )

        result = self.engine.run(facts, [rule])

        conclusion = Fact("confirmed_interest", ("Ignis",))
        dependency = result.get_dependency(conclusion)

        self.assertEqual(len(dependency.root_supports), 1)

        self.assertEqual(
            set(dependency.root_supports[0]),
            set(facts)
        )

    def test_empty_world(self):
        result = self.engine.run([], [])

        self.assertEqual(result.facts, ())
        self.assertEqual(result.derived_facts, ())
        self.assertEqual(result.derivations, ())
        self.assertEqual(result.dependencies, ())

    def test_world_without_rules(self):
        facts = [
            Fact("can_generate", ("Ignis", "fire"))
        ]

        result = self.engine.run(facts, [])

        self.assertEqual(result.facts, tuple(facts))
        self.assertEqual(result.derived_facts, ())
        self.assertEqual(result.derivations, ())

    def test_duplicate_initial_facts_are_stored_once(self):
        fact = Fact("can_generate", ("Ignis", "fire"))

        result = self.engine.run([fact, fact], [])

        self.assertEqual(result.facts, (fact,))

    def test_conflicted_fact_has_no_root_support(self):
        true_fact = Fact("can_generate", ("Ignis", "fire"))
        false_fact = Fact(
            "can_generate",
            ("Ignis", "fire"),
            TruthValue.FALSE
        )

        result = self.engine.run([true_fact, false_fact], [])

        dependency = result.get_dependency(true_fact)

        self.assertEqual(dependency.root_supports, ())

    def test_cyclic_chain_preserves_original_support(self):
        initial = Fact("state_a", ("Ignis",))

        rule_one = self.make_rule(
            "a_to_b",
            "state_a",
            "state_b"
        )

        rule_two = self.make_rule(
            "b_to_a",
            "state_b",
            "state_a"
        )

        result = self.engine.run(
            [initial],
            [rule_one, rule_two]
        )

        dependency = result.get_dependency(
            Fact("state_b", ("Ignis",))
        )

        self.assertEqual(
            dependency.root_supports,
            ((initial,),)
        )

    def test_conflicting_fact_cannot_start_an_inference_chain(self):
        facts = [
            Fact("state_a", ("Ignis",)),
            Fact("state_a", ("Ignis",), TruthValue.FALSE)
        ]

        rule = self.make_rule(
            "a_to_b",
            "state_a",
            "state_b"
        )

        result = self.engine.run(facts, [rule])

        self.assertNotIn(
            Fact("state_b", ("Ignis",)),
            result.facts
        )


if __name__ == "__main__":
    unittest.main()
