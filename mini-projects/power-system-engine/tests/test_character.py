
import unittest

from models.attributes import Attribute, AttributeCategory
from models.character import Character


class TestCharacterValidation(unittest.TestCase):

    def setUp(self):
        self.power = Attribute(
            "power",
            70,
            AttributeCategory.COMBAT
        )

        self.speed = Attribute(
            "speed",
            80,
            AttributeCategory.COMBAT
        )

        self.character = Character(
            "ignis",
            "Ignis",
            attributes=[self.power, self.speed]
        )

    def test_rejects_duplicate_attribute_on_append(self):
        duplicate = Attribute(
            "power",
            90,
            AttributeCategory.COMBAT
        )

        with self.assertRaises(ValueError):
            self.character.attributes.append(duplicate)

        self.assertEqual(len(self.character.attributes), 2)

    def test_rejects_duplicate_attribute_on_extend(self):
        duplicate = Attribute(
            "power",
            90,
            AttributeCategory.COMBAT
        )

        with self.assertRaises(ValueError):
            self.character.attributes.extend([duplicate])

        self.assertEqual(len(self.character.attributes), 2)

    def test_rejects_duplicate_attribute_on_item_replacement(self):
        duplicate = Attribute(
            "power",
            90,
            AttributeCategory.COMBAT
        )

        with self.assertRaises(ValueError):
            self.character.attributes[1] = duplicate

        self.assertIs(self.character.attributes[0], self.power)
        self.assertIs(self.character.attributes[1], self.speed)

    def test_rejects_duplicate_attribute_on_slice_replacement(self):
        duplicate_attributes = [
            Attribute("speed", 60, AttributeCategory.COMBAT),
            Attribute("speed", 80, AttributeCategory.COMBAT),
        ]

        with self.assertRaises(ValueError):
            self.character.attributes[:] = duplicate_attributes

        self.assertEqual(
            self.character.attributes,
            [self.power, self.speed]
        )

    def test_rejects_invalid_attribute_type(self):
        with self.assertRaises(ValueError):
            self.character.attributes.append("not an attribute")

        self.assertEqual(
            self.character.attributes,
            [self.power, self.speed]
        )

    def test_rejects_duplicate_attribute_on_list_reassignment(self):
        duplicate = Attribute(
            "power",
            90,
            AttributeCategory.COMBAT
        )

        with self.assertRaises(ValueError):
            self.character.attributes = [self.power, duplicate]

        self.assertEqual(
            self.character.attributes,
            [self.power, self.speed]
        )

    def test_rejects_invalid_ability_type(self):
        with self.assertRaises(ValueError):
            self.character.abilities.append("not an ability")

        self.assertEqual(self.character.abilities, [])

    def test_rejects_invalid_transformation_type(self):
        with self.assertRaises(ValueError):
            self.character.transformations.append(
                "not a transformation"
            )

        self.assertEqual(self.character.transformations, [])

    def test_rejects_empty_character_id_assignment(self):
        with self.assertRaises(ValueError):
            self.character.id = ""

        self.assertEqual(self.character.id, "ignis")

    def test_rejects_empty_character_name_assignment(self):
        with self.assertRaises(ValueError):
            self.character.name = " "

        self.assertEqual(self.character.name, "Ignis")

    def test_allows_valid_attribute_append(self):
        stamina = Attribute(
            "stamina",
            60,
            AttributeCategory.COMBAT
        )

        self.character.attributes.append(stamina)

        self.assertEqual(len(self.character.attributes), 3)
        self.assertIs(self.character.attributes[2], stamina)


if __name__ == "__main__":
    unittest.main()
