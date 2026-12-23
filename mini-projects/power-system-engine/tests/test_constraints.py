import unittest

from models.constraints import WorldConstraint
from models.rules import Comparison


class WorldConstraintValidationTests(unittest.TestCase):
    def test_accepts_numeric_value(self):
        constraint = WorldConstraint(
            "ignis", "energy", Comparison.GREATER_EQUAL, value=0
        )
        self.assertEqual(constraint.value, 0)

    def test_rejects_boolean_value(self):
        with self.assertRaises(ValueError):
            WorldConstraint(
                "ignis", "energy", Comparison.GREATER_EQUAL, value=True
            )

    def test_rejects_non_numeric_value(self):
        with self.assertRaises(ValueError):
            WorldConstraint(
                "ignis", "energy", Comparison.GREATER_EQUAL, value="high"
            )

    def test_rejects_empty_character_or_attribute(self):
        with self.assertRaises(ValueError):
            WorldConstraint(
                "", "energy", Comparison.GREATER_EQUAL, value=0
            )

    def test_rejects_empty_related_attribute(self):
        with self.assertRaises(ValueError):
            WorldConstraint(
                "ignis",
                "energy",
                Comparison.LESS_EQUAL,
                other_attribute=" ",
            )


if __name__ == "__main__":
    unittest.main()