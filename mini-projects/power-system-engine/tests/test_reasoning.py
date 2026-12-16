
import unittest

from models.facts import Fact, FactPattern, FactTemplate, TruthValue
from models.inference import InferenceRule
from engine.inference import InferenceEngine
from engine.reasoning import ReasoningTrace


class TestReasoningTrace(unittest.TestCase):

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

        self.trace = ReasoningTrace(self.result)

    def test_explain_initial_fact(self):
        report = self.trace.explain(self.initial_fact)

        self.assertEqual(report.status, "INITIAL FACT")
        self.assertTrue(report.explanation.is_initial)

    def test_explain_derived_fact(self):
        fact = Fact("has_fire_ability", ("Ignis",))
        report = self.trace.explain(fact)

        self.assertEqual(report.status, "DERIVED")
        self.assertEqual(len(report.explanation.branches), 1)

    def test_explain_multi_step_chain(self):
        fact = Fact("is_elemental_user", ("Ignis",))
        report = self.trace.explain(fact)

        first_branch = report.explanation.branches[0]
        intermediate = first_branch.premises[0]

        self.assertEqual(
            intermediate.fact,
            Fact("has_fire_ability", ("Ignis",))
        )

        self.assertTrue(intermediate.is_initial is False)

        self.assertEqual(
            intermediate.branches[0].premises[0].fact,
            self.initial_fact
        )

    def test_rule_names_are_preserved(self):
        fact = Fact("is_elemental_user", ("Ignis",))
        report = self.trace.explain(fact)

        self.assertEqual(
            report.explanation.branches[0].derivation.rule_name,
            "Identify Elemental User"
        )

    def test_multiple_explanations_are_preserved(self):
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
        trace = ReasoningTrace(result)

        report = trace.explain(
            Fact("fire_user", ("Ignis",))
        )

        self.assertEqual(
            len(report.explanation.branches),
            2
        )

    def test_unknown_fact(self):
        report = self.trace.explain(
            Fact("can_control", ("Ignis", "water"))
        )

        self.assertEqual(report.status, "UNKNOWN")
        self.assertIsNone(report.explanation)

    def test_false_fact(self):
        false_fact = Fact(
            "can_generate",
            ("Glacia", "fire"),
            TruthValue.FALSE
        )

        result = self.engine.run([false_fact], [])
        trace = ReasoningTrace(result)

        report = trace.explain(false_fact)

        self.assertEqual(report.status, "FALSE")

    def test_conflicting_fact(self):
        facts = [
            Fact("can_generate", ("Ignis", "fire")),
            Fact(
                "can_generate",
                ("Ignis", "fire"),
                TruthValue.FALSE
            )
        ]

        result = self.engine.run(facts, [])
        trace = ReasoningTrace(result)

        report = trace.explain(
            Fact("can_generate", ("Ignis", "fire"))
        )

        self.assertEqual(report.status, "CONFLICTING")

    def test_report_contains_conclusion_and_rule(self):
        fact = Fact("is_elemental_user", ("Ignis",))
        output = self.trace.format_report(fact)

        self.assertIn("REASONING REPORT", output)
        self.assertIn("is_elemental_user(Ignis)", output)
        self.assertIn("Identify Elemental User", output)
        self.assertIn("Identify Fire User", output)

    def test_report_identifies_original_fact(self):
        output = self.trace.format_report(
            Fact("is_elemental_user", ("Ignis",))
        )

        self.assertIn("Original input fact", output)

    def test_unknown_report_explains_missing_information(self):
        output = self.trace.format_report(
            Fact("can_control", ("Ignis", "water"))
        )

        self.assertIn("No supporting information", output)

    def test_conflicting_report_explains_conflict(self):
        facts = [
            Fact("can_generate", ("Ignis", "fire")),
            Fact(
                "can_generate",
                ("Ignis", "fire"),
                TruthValue.FALSE
            )
        ]

        trace = ReasoningTrace(self.engine.run(facts, []))
        output = trace.format_report(
            Fact("can_generate", ("Ignis", "fire"))
        )

        self.assertIn("Both TRUE and FALSE", output)

    def test_cycle_does_not_cause_infinite_recursion(self):
        initial = Fact("first_state", ("Ignis",))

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

        result = self.engine.run(
            [initial],
            [rule_one, rule_two]
        )

        trace = ReasoningTrace(result)
        report = trace.explain(initial)

        self.assertEqual(report.status, "INITIAL AND DERIVED")

        output = trace.format_report(initial)

        self.assertIn("Cycle detected", output)


if __name__ == "__main__":
    unittest.main()
