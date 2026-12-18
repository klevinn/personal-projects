
import unittest

from engine.inference import InferenceEngine
from engine.matchup import MatchupAnalyzer, RelativeResult
from models.attributes import Attribute, AttributeCategory
from models.character import Character
from models.facts import Fact, FactPattern, FactTemplate, TruthValue
from models.inference import InferenceRule


class TestMatchupAnalyzer(unittest.TestCase):
    def setUp(self):
        self.ignis = Character(
            "ignis", "Ignis",
            attributes=[
                Attribute("power", 70, AttributeCategory.COMBAT),
                Attribute("speed", 60, AttributeCategory.COMBAT),
                Attribute("energy", 80, AttributeCategory.RESOURCE, "energy"),
                Attribute("range", 20, AttributeCategory.PHYSICAL, "metres"),
            ],
        )
        self.glacia = Character(
            "glacia", "Glacia",
            attributes=[
                Attribute("power", 65, AttributeCategory.COMBAT),
                Attribute("durability", 85, AttributeCategory.COMBAT),
                Attribute("energy", 90, AttributeCategory.RESOURCE, "energy"),
                Attribute("range", 15, AttributeCategory.PHYSICAL, "metres"),
            ],
        )
        self.analyzer = MatchupAnalyzer()

    def test_compares_shared_attributes(self):
        report = self.analyzer.analyze(self.ignis, self.glacia)
        comparisons = {item.attribute: item for item in report.comparisons}

        self.assertEqual(
            comparisons["power"].result,
            RelativeResult.CHARACTER_A_HIGHER
        )
        self.assertEqual(
            comparisons["energy"].result,
            RelativeResult.CHARACTER_B_HIGHER
        )
        self.assertEqual(
            comparisons["range"].result,
            RelativeResult.CHARACTER_A_HIGHER
        )

    def test_only_combat_stats_become_statistical_edges(self):
        report = self.analyzer.analyze(self.ignis, self.glacia)

        self.assertEqual(
            [item.attribute for item in report.advantages_a],
            ["power"]
        )
        self.assertEqual(report.advantages_b, ())

    def test_reports_other_character_combat_edge(self):
        report = self.analyzer.analyze(self.glacia, self.ignis)

        self.assertIn(
            "power",
            [item.attribute for item in report.advantages_b]
        )

    def test_equal_values_are_not_edges(self):
        self.glacia.attributes[0].value = 70
        report = self.analyzer.analyze(self.ignis, self.glacia)

        power = next(
            item for item in report.comparisons
            if item.attribute == "power"
        )

        self.assertEqual(power.result, RelativeResult.EQUAL)
        self.assertNotIn(power, report.advantages_a)
        self.assertNotIn(power, report.advantages_b)

    def test_missing_attributes_are_reported_as_unknown(self):
        report = self.analyzer.analyze(self.ignis, self.glacia)

        self.assertTrue(any(item.topic == "speed" for item in report.unknowns))
        self.assertTrue(any(item.topic == "durability" for item in report.unknowns))

    def test_incompatible_units_are_not_compared(self):
        self.glacia.attributes[-1].unit = "kilometres"
        report = self.analyzer.analyze(self.ignis, self.glacia)

        self.assertNotIn(
            "range",
            [item.attribute for item in report.comparisons]
        )
        self.assertTrue(any(item.topic == "range" for item in report.unknowns))

    def test_incompatible_categories_are_not_compared(self):
        self.glacia.attributes[0].category = AttributeCategory.PHYSICAL
        self.glacia.attributes[0].unit = "points"
        report = self.analyzer.analyze(self.ignis, self.glacia)

        self.assertNotIn(
            "power",
            [item.attribute for item in report.comparisons]
        )
        self.assertTrue(any(item.topic == "power" for item in report.unknowns))

    def test_detects_explicit_interaction_fact(self):
        facts = [
            Fact(
                "potential_interaction_advantage",
                ("Ignis", "Glacia", "fire", "ordinary_ice")
            )
        ]
        report = self.analyzer.analyze(
            self.ignis,
            self.glacia,
            facts=facts
        )

        self.assertEqual(len(report.interactions), 1)
        self.assertEqual(report.interactions[0].attacker, "Ignis")
        self.assertEqual(report.interactions[0].defender, "Glacia")

    def test_detects_reverse_direction_interaction(self):
        facts = [
            Fact("elemental_counter", ("Glacia", "Ignis", "ice", "fire"))
        ]
        report = self.analyzer.analyze(
            self.ignis,
            self.glacia,
            facts=facts
        )

        self.assertEqual(report.interactions[0].attacker, "Glacia")
        self.assertEqual(report.interactions[0].defender, "Ignis")

    def test_false_interaction_fact_is_not_reported_as_advantage(self):
        facts = [
            Fact(
                "potential_interaction_advantage",
                ("Ignis", "Glacia", "fire"),
                TruthValue.FALSE
            )
        ]
        report = self.analyzer.analyze(
            self.ignis,
            self.glacia,
            facts=facts
        )

        self.assertEqual(report.interactions, ())

    def test_unrelated_interaction_fact_is_ignored(self):
        facts = [
            Fact(
                "potential_interaction_advantage",
                ("Volt", "Glacia", "lightning")
            )
        ]
        report = self.analyzer.analyze(
            self.ignis,
            self.glacia,
            facts=facts
        )

        self.assertEqual(report.interactions, ())

    def test_inference_result_facts_are_used(self):
        initial = [Fact("can_generate", ("Ignis", "fire"))]
        rules = [
            InferenceRule(
                "i1",
                "Recognise fire",
                (FactPattern("can_generate", ("?user", "fire")),),
                FactTemplate(
                    "potential_interaction_advantage",
                    ("?user", "Glacia", "fire")
                ),
            )
        ]

        result = InferenceEngine().run(initial, rules)
        report = self.analyzer.analyze(
            self.ignis,
            self.glacia,
            inference_result=result
        )

        self.assertEqual(len(report.interactions), 1)

    def test_inferred_interaction_preserves_root_support(self):
        initial = [Fact("can_generate", ("Ignis", "fire"))]
        rules = [
            InferenceRule(
                "i1",
                "Recognise fire",
                (FactPattern("can_generate", ("?user", "fire")),),
                FactTemplate(
                    "potential_interaction_advantage",
                    ("?user", "Glacia", "fire")
                ),
            )
        ]

        result = InferenceEngine().run(initial, rules)
        report = self.analyzer.analyze(
            self.ignis,
            self.glacia,
            inference_result=result
        )

        interaction = report.interactions[0]
        self.assertEqual(interaction.supporting_facts, tuple(initial))

    def test_missing_interaction_is_explicitly_unknown(self):
        report = self.analyzer.analyze(self.ignis, self.glacia)

        self.assertTrue(any(
            item.topic == "Ability interactions"
            for item in report.unknowns
        ))

    def test_does_not_infer_interactions_from_ability_descriptions(self):
        report = self.analyzer.analyze(self.ignis, self.glacia)
        self.assertEqual(report.interactions, ())

    def test_same_character_is_rejected(self):
        with self.assertRaises(ValueError):
            self.analyzer.analyze(self.ignis, self.ignis)

    def test_duplicate_character_id_is_rejected(self):
        duplicate = Character("ignis", "Another Ignis")

        with self.assertRaises(ValueError):
            self.analyzer.analyze(self.ignis, duplicate)

    def test_invalid_character_input_is_rejected(self):
        with self.assertRaises(TypeError):
            self.analyzer.analyze("Ignis", self.glacia)

    def test_invalid_fact_input_is_rejected(self):
        with self.assertRaises(TypeError):
            self.analyzer.analyze(
                self.ignis,
                self.glacia,
                facts=["not a fact"]
            )

    def test_report_does_not_declare_a_winner(self):
        report = self.analyzer.analyze(self.ignis, self.glacia)

        self.assertIn(
            "No definitive winner is determined",
            report.format_report()
        )

    def test_report_contains_limitations(self):
        report = self.analyzer.analyze(self.ignis, self.glacia)
        self.assertGreaterEqual(len(report.limitations), 3)

    def test_report_identifies_comparable_combat_stats(self):
        report = self.analyzer.analyze(self.ignis, self.glacia)
        self.assertTrue(report.has_comparable_combat_stats)

    def test_report_identifies_absence_of_interactions(self):
        report = self.analyzer.analyze(self.ignis, self.glacia)
        self.assertFalse(report.has_explicit_interactions)


if __name__ == "__main__":
    unittest.main()
