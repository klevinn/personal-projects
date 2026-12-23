
import unittest

from engine.analysis import ConsistencyAnalyzer, IssueSeverity
from models.ability import Ability
from models.attributes import Attribute, AttributeCategory
from models.character import Character
from models.constraints import WorldConstraint
from models.facts import Fact, FactPattern, FactTemplate, TruthValue
from models.inference import InferenceRule
from models.rules import (
    Comparison,
    Condition,
    Effect,
    EffectOperation,
    Rule,
)


class TestConsistencyAnalyzer(unittest.TestCase):
    def setUp(self):
        self.character = Character(
            id="c1",
            name="Test",
            attributes=[
                Attribute("power", 50, AttributeCategory.COMBAT),
                Attribute("energy", 40, AttributeCategory.RESOURCE, "energy"),
                Attribute("energy_capacity", 60, AttributeCategory.RESOURCE, "energy"),
            ],
        )

    @staticmethod
    def find_issues(report, code):
        return [issue for issue in report.issues if issue.code == code]

    def test_clean_world_has_no_findings(self):
        report = ConsistencyAnalyzer().analyze(characters=[self.character])
        self.assertEqual(report.issues, ())
        self.assertTrue(report.is_consistent)

    def test_detects_true_false_fact_conflict(self):
        facts = [
            Fact("can_fly", ("Aster",), TruthValue.TRUE),
            Fact("can_fly", ("Aster",), TruthValue.FALSE),
        ]
        report = ConsistencyAnalyzer().analyze(facts=facts)
        self.assertEqual(len(self.find_issues(report, "FACT_CONTRADICTION")), 1)
        self.assertFalse(report.is_consistent)

    def test_detects_conflict_in_inference_result(self):
        class Result:
            facts = (
                Fact("exists", ("thing",), TruthValue.TRUE),
                Fact("exists", ("thing",), TruthValue.FALSE),
            )

        report = ConsistencyAnalyzer().analyze(inference_result=Result())
        self.assertEqual(len(self.find_issues(report, "FACT_CONTRADICTION")), 1)

    def test_detects_combat_attribute_out_of_range_after_mutation(self):
        # Deliberately bypass Attribute validation to simulate corrupted data.
        object.__setattr__(self.character.attributes[0], "value", 120)

        report = ConsistencyAnalyzer().analyze(characters=[self.character])
        self.assertTrue(self.find_issues(report, "COMBAT_ATTRIBUTE_OUT_OF_RANGE"))

    def test_detects_negative_resource_after_mutation(self):
        self.character.attributes[1].value = -1
        report = ConsistencyAnalyzer().analyze(characters=[self.character])
        self.assertTrue(self.find_issues(report, "NEGATIVE_RESOURCE"))

    def test_checks_explicit_attribute_relation(self):
        self.character.attributes[1].value = 70
        constraint = WorldConstraint(
            character_id="c1",
            attribute="energy",
            operator=Comparison.LESS_EQUAL,
            other_attribute="energy_capacity",
            description="Energy cannot exceed capacity.",
        )
        report = ConsistencyAnalyzer().analyze(
            characters=[self.character], constraints=[constraint]
        )
        issue = self.find_issues(report, "WORLD_CONSTRAINT_VIOLATION")[0]
        self.assertEqual(issue.severity, IssueSeverity.ERROR)

    def test_does_not_assume_undeclared_energy_capacity_rule(self):
        self.character.attributes[1].value = 70
        report = ConsistencyAnalyzer().analyze(characters=[self.character])
        self.assertFalse(self.find_issues(report, "WORLD_CONSTRAINT_VIOLATION"))

    def test_missing_constraint_attribute_is_reported(self):
        constraint = WorldConstraint(
            character_id="c1",
            attribute="mana",
            operator=Comparison.GREATER,
            value=0,
            unit="mana",
        )
        report = ConsistencyAnalyzer().analyze(
            characters=[self.character], constraints=[constraint]
        )
        self.assertTrue(self.find_issues(report, "CONSTRAINT_ATTRIBUTE_MISSING"))

    def test_constraint_unit_mismatch_is_reported(self):
        constraint = WorldConstraint(
            character_id="c1",
            attribute="energy",
            operator=Comparison.LESS_EQUAL,
            value=50,
            unit="mana",
        )
        report = ConsistencyAnalyzer().analyze(
            characters=[self.character], constraints=[constraint]
        )
        self.assertTrue(self.find_issues(report, "CONSTRAINT_UNIT_MISMATCH"))

    def test_detects_conflicting_set_effects(self):
        condition = [Condition("self", "power", Comparison.GREATER, 10)]
        rules = [
            Rule("r1", "Set A", conditions=condition, effects=[
                Effect("self", "power", EffectOperation.SET, 40)
            ]),
            Rule("r2", "Set B", conditions=condition, effects=[
                Effect("self", "power", EffectOperation.SET, 60)
            ]),
        ]
        report = ConsistencyAnalyzer().analyze(rules=rules)
        self.assertTrue(self.find_issues(report, "CONFLICTING_RULE_EFFECTS"))

    def test_detects_potential_stacking_rules(self):
        condition = [
            Condition("self", "energy", Comparison.GREATER_EQUAL, 10, "energy")
        ]
        rules = [
            Rule("r1", "Boost A", conditions=condition, effects=[
                Effect("self", "power", EffectOperation.ADD, 10)
            ]),
            Rule("r2", "Boost B", conditions=condition, effects=[
                Effect("self", "power", EffectOperation.ADD, 15)
            ]),
        ]
        report = ConsistencyAnalyzer().analyze(rules=rules)
        issue = self.find_issues(report, "POTENTIAL_RULE_STACKING")[0]
        self.assertEqual(issue.severity, IssueSeverity.WARNING)

    def test_does_not_flag_rules_with_different_conditions(self):
        rules = [
            Rule("r1", "Boost A", conditions=[
                Condition("self", "energy", Comparison.GREATER, 10, "energy")
            ], effects=[
                Effect("self", "power", EffectOperation.ADD, 10)
            ]),
            Rule("r2", "Boost B", conditions=[
                Condition("self", "energy", Comparison.LESS, 10, "energy")
            ], effects=[
                Effect("self", "power", EffectOperation.ADD, 15)
            ]),
        ]
        report = ConsistencyAnalyzer().analyze(rules=rules)
        self.assertFalse(self.find_issues(report, "POTENTIAL_RULE_STACKING"))

    def test_detects_multi_predicate_inference_cycle(self):
        rules = [
            InferenceRule(
                "i1", "A to B",
                (FactPattern("a", ("?x",)),),
                FactTemplate("b", ("?x",)),
            ),
            InferenceRule(
                "i2", "B to A",
                (FactPattern("b", ("?x",)),),
                FactTemplate("a", ("?x",)),
            ),
        ]
        report = ConsistencyAnalyzer().analyze(inference_rules=rules)
        self.assertTrue(
            self.find_issues(report, "CIRCULAR_INFERENCE_DEPENDENCY")
        )

    def test_detects_self_referential_inference_cycle(self):
        rules = [
            InferenceRule(
                "i1", "A to A",
                (FactPattern("a", ("?x",)),),
                FactTemplate("a", ("?x",)),
            )
        ]
        report = ConsistencyAnalyzer().analyze(inference_rules=rules)
        self.assertTrue(
            self.find_issues(report, "CIRCULAR_INFERENCE_DEPENDENCY")
        )

    def test_acyclic_inference_is_not_flagged(self):
        rules = [
            InferenceRule(
                "i1", "A to B",
                (FactPattern("a", ("?x",)),),
                FactTemplate("b", ("?x",)),
            )
        ]
        report = ConsistencyAnalyzer().analyze(inference_rules=rules)
        self.assertFalse(
            self.find_issues(report, "CIRCULAR_INFERENCE_DEPENDENCY")
        )

    def test_report_counts_components(self):
        report = ConsistencyAnalyzer().analyze(
            characters=[self.character],
            rules=[Rule("r1", "No-op")],
            facts=[Fact("alive", ("Test",))],
            constraints=[
                WorldConstraint(
                    "c1", "energy",
                    Comparison.GREATER_EQUAL,
                    value=0,
                    unit="energy",
                )
            ],
        )
        self.assertEqual(report.characters_checked, 1)
        self.assertEqual(report.rules_checked, 1)
        self.assertEqual(report.facts_checked, 1)
        self.assertEqual(report.constraints_checked, 1)

    def test_rejects_invalid_constraint_target(self):
        with self.assertRaises(ValueError):
            WorldConstraint(
                "c1", "energy",
                Comparison.GREATER,
                value=0,
                other_attribute="power",
            )

    def test_rejects_non_fact_analysis_input(self):
        with self.assertRaises(TypeError):
            ConsistencyAnalyzer().analyze(facts=["not a fact"])

    def test_checks_ability_attributes_for_invalid_values(self):
        ability = Ability(
            "a1",
            "Power Surge",
            "A test ability.",
            [
                Attribute(
                    "cost", 5,
                    AttributeCategory.RESOURCE,
                    "energy",
                )
            ],
        )
        character = Character("c1", "Test", abilities=[ability])
        ability.attributes[0].value = -5
        report = ConsistencyAnalyzer().analyze(characters=[character])
        self.assertTrue(self.find_issues(report, "NEGATIVE_RESOURCE"))

    def test_report_discloses_unmodeled_ability_interaction_analysis(self):
        ability = Ability("a1", "Flight", "Allows flight.")
        character = Character("c1", "Test", abilities=[ability])
        report = ConsistencyAnalyzer().analyze(characters=[character])
        self.assertTrue(report.limitations)
        self.assertTrue(any(
            "formal ability conditions and effects" in item
            for item in report.limitations
        ))


if __name__ == "__main__":
    unittest.main()
