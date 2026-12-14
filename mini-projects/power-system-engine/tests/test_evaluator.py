
import unittest

from models.attributes import Attribute, AttributeCategory
from models.character import Character
from models.rules import (
    Condition,
    Effect,
    Rule,
    Comparison,
    EffectOperation
)
from engine.evaluator import (
    EvaluationError,
    get_attribute_value,
    compare_values,
    evaluate_condition,
    evaluate_conditions,
    apply_effect,
    execute_rule
)


class TestRuleEvaluator(unittest.TestCase):

    def setUp(self):
        self.ignis = Character(
            id="char_001",
            name="Ignis",
            attributes=[
                Attribute("power", 70, AttributeCategory.COMBAT),
                Attribute("energy", 100, AttributeCategory.RESOURCE, "energy"),
                Attribute("speed", 60, AttributeCategory.COMBAT)
            ]
        )

        self.glacia = Character(
            id="char_002",
            name="Glacia",
            attributes=[
                Attribute("durability", 85, AttributeCategory.COMBAT),
                Attribute("energy", 40, AttributeCategory.RESOURCE, "energy")
            ]
        )

    def test_attribute_lookup(self):
        self.assertEqual(
            get_attribute_value(self.ignis, "power"),
            70
        )

    def test_missing_attribute(self):
        with self.assertRaises(EvaluationError):
            get_attribute_value(self.ignis, "durability")

    def test_unit_validation(self):
        with self.assertRaises(EvaluationError):
            get_attribute_value(self.ignis, "energy", "metres")

    def test_comparison_operators(self):
        self.assertTrue(compare_values(70, Comparison.GREATER, 50))
        self.assertTrue(compare_values(70, Comparison.GREATER_EQUAL, 70))
        self.assertTrue(compare_values(70, Comparison.LESS, 80))
        self.assertTrue(compare_values(70, Comparison.LESS_EQUAL, 70))
        self.assertTrue(compare_values(70, Comparison.EQUAL, 70))
        self.assertTrue(compare_values(70, Comparison.NOT_EQUAL, 50))

    def test_self_condition(self):
        condition = Condition(
            "self", "energy",
            Comparison.GREATER_EQUAL, 50, "energy"
        )
        self.assertTrue(evaluate_condition(condition, self.ignis))

    def test_target_condition(self):
        condition = Condition(
            "target", "energy",
            Comparison.LESS, 50, "energy"
        )
        self.assertTrue(
            evaluate_condition(condition, self.ignis, self.glacia)
        )

    def test_missing_target(self):
        condition = Condition(
            "target", "energy",
            Comparison.GREATER, 50, "energy"
        )
        with self.assertRaises(EvaluationError):
            evaluate_condition(condition, self.ignis)

    def test_multiple_conditions(self):
        conditions = [
            Condition("self", "energy", Comparison.GREATER_EQUAL, 50, "energy"),
            Condition("self", "power", Comparison.GREATER_EQUAL, 60)
        ]
        self.assertTrue(evaluate_conditions(conditions, self.ignis))

    def test_failed_multiple_conditions(self):
        conditions = [
            Condition("self", "energy", Comparison.GREATER_EQUAL, 50, "energy"),
            Condition("self", "power", Comparison.GREATER, 80)
        ]
        self.assertFalse(evaluate_conditions(conditions, self.ignis))

    def test_add_effect(self):
        effect = Effect(
            "self", "power",
            EffectOperation.ADD, 5
        )
        apply_effect(effect, self.ignis)
        self.assertEqual(
            get_attribute_value(self.ignis, "power"),
            75
        )

    def test_subtract_effect(self):
        effect = Effect(
            "self", "energy",
            EffectOperation.SUBTRACT, 25, "energy"
        )
        apply_effect(effect, self.ignis)
        self.assertEqual(
            get_attribute_value(self.ignis, "energy", "energy"),
            75
        )

    def test_set_effect(self):
        effect = Effect(
            "self", "power",
            EffectOperation.SET, 90
        )
        apply_effect(effect, self.ignis)
        self.assertEqual(
            get_attribute_value(self.ignis, "power"),
            90
        )


    def test_multiply_effect(self):
        effect = Effect(
            "self", "power",
            EffectOperation.MULTIPLY, 1.2
        )
        apply_effect(effect, self.ignis)
        self.assertEqual(
            get_attribute_value(self.ignis, "power"),
            84
        )

    def test_combat_attribute_limit(self):
        effect = Effect(
            "self", "power",
            EffectOperation.ADD, 50
        )
        with self.assertRaises(EvaluationError):
            apply_effect(effect, self.ignis)

        self.assertEqual(
            get_attribute_value(self.ignis, "power"),
            70
        )

    def test_resource_cannot_be_negative(self):
        effect = Effect(
            "self", "energy",
            EffectOperation.SUBTRACT, 150, "energy"
        )
        with self.assertRaises(EvaluationError):
            apply_effect(effect, self.ignis)

        self.assertEqual(
            get_attribute_value(self.ignis, "energy", "energy"),
            100
        )

    def test_rule_execution(self):
        rule = Rule(
            id="rule_test",
            name="Energy Amplification",
            conditions=[
                Condition(
                    "self", "energy",
                    Comparison.GREATER_EQUAL, 50, "energy"
                )
            ],
            effects=[
                Effect(
                    "self", "power",
                    EffectOperation.ADD, 5
                )
            ]
        )

        result = execute_rule(rule, self.ignis)

        self.assertTrue(result.activated)
        self.assertEqual(
            get_attribute_value(self.ignis, "power"),
            75
        )

    def test_rule_does_not_activate(self):
        rule = Rule(
            id="rule_test",
            name="Energy Amplification",
            conditions=[
                Condition(
                    "self", "energy",
                    Comparison.GREATER_EQUAL, 50, "energy"
                )
            ],
            effects=[
                Effect(
                    "self", "power",
                    EffectOperation.ADD, 5
                )
            ]
        )

        result = execute_rule(rule, self.glacia)

        self.assertFalse(result.activated)
        self.assertEqual(
            get_attribute_value(self.glacia, "durability"),
            85
        )

    def test_rule_is_atomic(self):
        rule = Rule(
            id="rule_atomic",
            name="Invalid Multi-effect Rule",
            effects=[
                Effect("self", "power", EffectOperation.ADD, 5),
                Effect("self", "energy", EffectOperation.SUBTRACT, 150, "energy")
            ]
        )

        with self.assertRaises(EvaluationError):
            execute_rule(rule, self.ignis)

        self.assertEqual(
            get_attribute_value(self.ignis, "power"),
            70
        )
        self.assertEqual(
            get_attribute_value(self.ignis, "energy", "energy"),
            100
        )

    def test_multiply_exceeds_combat_limit(self):
        effect = Effect(
            "self", "power",
            EffectOperation.MULTIPLY, 2
        )

        with self.assertRaises(EvaluationError):
            apply_effect(effect, self.ignis)

        self.assertEqual(
            get_attribute_value(self.ignis, "power"),
            70
        )



if __name__ == "__main__":
    unittest.main()
