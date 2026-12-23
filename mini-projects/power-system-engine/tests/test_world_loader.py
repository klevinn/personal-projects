
import json
from pathlib import Path
import tempfile
import unittest

from data.world_loader import load_world


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_WORLD = PROJECT_ROOT / "data" / "example_world.json"
SECOND_WORLD = PROJECT_ROOT / "data" / "astral_frontier.json"


class WorldLoaderTests(unittest.TestCase):
    def test_loads_example_world(self):
        world = load_world(EXAMPLE_WORLD)

        self.assertEqual(world.name, "Example Elemental World")
        self.assertEqual(
            [item.name for item in world.characters],
            ["Ignis", "Glacia", "Volt"],
        )
        self.assertEqual(len(world.rules), 1)
        self.assertEqual(len(world.facts), 3)
        self.assertEqual(len(world.inference_rules), 2)
        self.assertEqual(len(world.constraints), 3)
        self.assertEqual(
            world.characters[0].transformations[0].name,
            "Awakened Form",
        )

    def test_loads_a_second_independent_world(self):
        world = load_world(SECOND_WORLD)

        self.assertEqual(world.name, "Astral Frontier")
        self.assertEqual(
            [item.name for item in world.characters],
            ["Astra", "Orion"],
        )
        self.assertEqual(
            world.rules[0].name,
            "Focused Stellar Output",
        )
        self.assertEqual(world.inference_rules, ())

    def test_missing_file_raises_clear_error(self):
        with self.assertRaisesRegex(
            FileNotFoundError,
            "World file not found",
        ):
            load_world(PROJECT_ROOT / "data" / "does_not_exist.json")

    def test_invalid_json_reports_location(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.json"
            path.write_text('{"characters": [}', encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Invalid JSON.*line"):
                load_world(path)

    def test_missing_top_level_field_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.json"
            path.write_text(
                json.dumps({"characters": []}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "missing fields"):
                load_world(path)

    def test_invalid_enum_is_rejected_with_field_path(self):
        with tempfile.TemporaryDirectory() as directory:
            data = json.loads(
                EXAMPLE_WORLD.read_text(encoding="utf-8")
            )
            data["characters"][0]["attributes"][0]["category"] = "magical"

            path = Path(directory) / "invalid_enum.json"
            path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(
                ValueError,
                r"characters\[0\].attributes\[0\].category",
            ):
                load_world(path)

    def test_unknown_fields_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            data = json.loads(
                EXAMPLE_WORLD.read_text(encoding="utf-8")
            )
            data["characters"][0]["mystery"] = "ignored?"

            path = Path(directory) / "unknown_field.json"
            path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "unknown fields"):
                load_world(path)

    def test_duplicate_identifiers_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            data = json.loads(
                EXAMPLE_WORLD.read_text(encoding="utf-8")
            )
            data["characters"][1]["id"] = data["characters"][0]["id"]

            path = Path(directory) / "duplicate.json"
            path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(
                ValueError,
                "duplicate character IDs",
            ):
                load_world(path)

    def test_non_finite_rule_values_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            data = json.loads(
                EXAMPLE_WORLD.read_text(encoding="utf-8")
            )
            data["rules"][0]["effects"][0]["value"] = float("inf")

            path = Path(directory) / "infinite_value.json"
            path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "finite number"):
                load_world(path)

    def test_rule_priority_must_be_an_integer(self):
        with tempfile.TemporaryDirectory() as directory:
            data = json.loads(
                EXAMPLE_WORLD.read_text(encoding="utf-8")
            )
            data["rules"][0]["priority"] = 1.5

            path = Path(directory) / "invalid_priority.json"
            path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(
                ValueError,
                "priority must be an integer",
            ):
                load_world(path)

    def test_constraint_must_reference_existing_character(self):
        with tempfile.TemporaryDirectory() as directory:
            data = json.loads(
                EXAMPLE_WORLD.read_text(encoding="utf-8")
            )
            data["constraints"][0]["character_id"] = "missing_character"

            path = Path(directory) / "bad_reference.json"
            path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "unknown character"):
                load_world(path)


if __name__ == "__main__":
    unittest.main()
