
import unittest

from models.attributes import Attribute, AttributeCategory


class TestAttributeValidation(unittest.TestCase):

    def setUp(self):
        self.power = Attribute(
            "power",
            70,
            AttributeCategory.COMBAT
        )

        self.mass = Attribute(
            "mass",
            50,
            AttributeCategory.PHYSICAL,
            "kg"
        )

    def test_rejects_invalid_value_assignment(self):
        with self.assertRaises(ValueError):
            self.power.value = 101

        self.assertEqual(self.power.value, 70)

    def test_rejects_non_finite_value_assignment(self):
        with self.assertRaises(ValueError):
            self.power.value = float("nan")

        self.assertEqual(self.power.value, 70)

    def test_rejects_boolean_value_assignment(self):
        with self.assertRaises(ValueError):
            self.power.value = True

        self.assertEqual(self.power.value, 70)

    def test_rejects_invalid_category_assignment(self):
        with self.assertRaises(ValueError):
            self.power.category = "combat"

        self.assertEqual(
            self.power.category,
            AttributeCategory.COMBAT
        )

    def test_rejects_unit_assignment_to_combat_attribute(self):
        with self.assertRaises(ValueError):
            self.power.unit = "points"

        self.assertIsNone(self.power.unit)

    def test_rejects_removing_required_unit(self):
        with self.assertRaises(ValueError):
            self.mass.unit = None

        self.assertEqual(self.mass.unit, "kg")

    def test_rejects_invalid_attribute_name_assignment(self):
        with self.assertRaises(ValueError):
            self.power.name = ""

        self.assertEqual(self.power.name, "power")

    def test_accepts_valid_value_assignment(self):
        self.power.value = 85
        self.mass.value = 55

        self.assertEqual(self.power.value, 85)
        self.assertEqual(self.mass.value, 55)


if __name__ == "__main__":
    unittest.main()
