
import unittest

from models.attributes import Attribute, AttributeCategory
from models.character import Character
from models.rules import (
    Condition,
    Effect,
    Transformation,
    Comparison,
    EffectOperation,
    ReversalStrategy
)
from engine.evaluator import EvaluationError
from engine.transformations import TransformationEngine


class TestTransformationEngine(unittest.TestCase):

    def setUp(self):
        self.ignis = Character(
            id="char_001",
            name="Ignis",
            attributes=[
                Attribute("power", 70, AttributeCategory.COMBAT),
                Attribute("speed", 60, AttributeCategory.COMBAT),
                Attribute("energy", 100, AttributeCategory.RESOURCE, "energy")
            ]
        )

        self.engine = TransformationEngine()

    def create_transformation(
        self,
        strategy=ReversalStrategy.SNAPSHOT,
        energy_cost=25,
        effects=None,
        conditions=None
    ):
        return Transformation(
            id="transform_test",
            name="Awakened Form",
            activation_conditions=conditions or [],
            effects=effects or [
                Effect("self", "power", EffectOperation.ADD, 30),
                Effect("self", "speed", EffectOperation.ADD, 20)
            ],
            energy_cost=energy_cost,
            reversible=strategy
        )

    def get_value(self, name):
        return next(
            attribute.value
            for attribute in self.ignis.attributes
            if attribute.name == name
        )

    def test_snapshot_activation(self):
        transformation = self.create_transformation()

        result = self.engine.activate(self.ignis, transformation)

        self.assertTrue(result.success)
        self.assertEqual(self.get_value("power"), 100)
        self.assertEqual(self.get_value("speed"), 80)
        self.assertEqual(self.get_value("energy"), 75)

    def test_snapshot_reversal(self):
        transformation = self.create_transformation()

        self.engine.activate(self.ignis, transformation)
        result = self.engine.revert(self.ignis)

        self.assertTrue(result.success)
        self.assertEqual(self.get_value("power"), 70)
        self.assertEqual(self.get_value("speed"), 60)

    def test_energy_is_not_refunded(self):
        transformation = self.create_transformation()

        self.engine.activate(self.ignis, transformation)
        self.engine.revert(self.ignis)

        self.assertEqual(self.get_value("energy"), 75)

    def test_reverse_effects_strategy(self):
        transformation = self.create_transformation(
            strategy=ReversalStrategy.REVERSE_EFFECTS,
            effects=[
                Effect("self", "power", EffectOperation.ADD, 20)
            ]
        )

        self.engine.activate(self.ignis, transformation)
        self.assertEqual(self.get_value("power"), 90)

        # An unrelated additive effect occurs while transformed.
        self.ignis.attributes[0].value += 5

        self.engine.revert(self.ignis)

        self.assertEqual(self.get_value("power"), 75)

    def test_insufficient_energy(self):
        self.ignis.attributes[2].value = 10

        transformation = self.create_transformation()

        result = self.engine.activate(self.ignis, transformation)

        self.assertFalse(result.success)
        self.assertEqual(self.get_value("power"), 70)
        self.assertEqual(self.get_value("energy"), 10)
        self.assertFalse(self.engine.is_transformed(self.ignis))

    def test_activation_conditions(self):
        transformation = self.create_transformation(
            conditions=[
                Condition(
                    "self", "energy",
                    Comparison.GREATER, 150, "energy"
                )
            ]
        )

        result = self.engine.activate(self.ignis, transformation)

        self.assertFalse(result.success)
        self.assertEqual(self.get_value("power"), 70)

    def test_duplicate_transformation_rejected(self):
        transformation = self.create_transformation()

        self.engine.activate(self.ignis, transformation)

        with self.assertRaises(EvaluationError):
            self.engine.activate(self.ignis, transformation)

    def test_cannot_revert_without_active_transformation(self):
        with self.assertRaises(EvaluationError):
            self.engine.revert(self.ignis)

    def test_irreversible_transformation(self):
        transformation = self.create_transformation(
            strategy=None
        )

        self.engine.activate(self.ignis, transformation)

        with self.assertRaises(EvaluationError):
            self.engine.revert(self.ignis)

        self.assertTrue(self.engine.is_transformed(self.ignis))

    def test_multiply_rejected_for_reverse_effects(self):
        transformation = self.create_transformation(
            strategy=ReversalStrategy.REVERSE_EFFECTS,
            effects=[
                Effect("self", "power", EffectOperation.MULTIPLY, 1.2)
            ]
        )

        with self.assertRaises(EvaluationError):
            self.engine.activate(self.ignis, transformation)

        self.assertEqual(self.get_value("power"), 70)

    def test_atomic_activation(self):
        transformation = self.create_transformation(
            effects=[
                Effect("self", "power", EffectOperation.ADD, 10),
                Effect("self", "unknown_attribute", EffectOperation.ADD, 5)
            ]
        )

        with self.assertRaises(EvaluationError):
            self.engine.activate(self.ignis, transformation)

        self.assertEqual(self.get_value("power"), 70)
        self.assertEqual(self.get_value("energy"), 100)
        self.assertFalse(self.engine.is_transformed(self.ignis))

    def test_target_effect_rejected(self):
        transformation = self.create_transformation(
            effects=[
                Effect("target", "power", EffectOperation.ADD, 10)
            ]
        )

        with self.assertRaises(EvaluationError):
            self.engine.activate(self.ignis, transformation)

        self.assertEqual(self.get_value("power"), 70)


if __name__ == "__main__":
    unittest.main()
