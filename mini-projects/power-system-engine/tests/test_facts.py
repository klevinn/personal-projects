
import unittest

from models.facts import Fact, FactPattern, TruthValue


class TestFact(unittest.TestCase):

    def test_create_fact(self):
        fact = Fact("can_generate", ("Ignis", "fire"))

        self.assertEqual(fact.predicate, "can_generate")
        self.assertEqual(fact.arguments, ("Ignis", "fire"))
        self.assertEqual(fact.truth_value, TruthValue.TRUE)

    def test_create_false_fact(self):
        fact = Fact(
            "can_generate",
            ("Glacia", "fire"),
            TruthValue.FALSE
        )

        self.assertEqual(fact.truth_value, TruthValue.FALSE)

    def test_unknown_fact_is_rejected(self):
        with self.assertRaises(ValueError):
            Fact(
                "can_generate",
                ("Ignis", "fire"),
                TruthValue.UNKNOWN
            )

    def test_empty_predicate_is_rejected(self):
        with self.assertRaises(ValueError):
            Fact("", ("Ignis", "fire"))

    def test_empty_argument_is_rejected(self):
        with self.assertRaises(ValueError):
            Fact("can_generate", ("Ignis", ""))


class TestFactPattern(unittest.TestCase):

    def test_pattern_matches_variables(self):
        fact = Fact("can_generate", ("Ignis", "fire"))
        pattern = FactPattern(
            "can_generate",
            ("?character", "?element")
        )

        self.assertEqual(
            pattern.match(fact),
            {"character": "Ignis", "element": "fire"}
        )

    def test_pattern_matches_fixed_arguments(self):
        fact = Fact("can_generate", ("Ignis", "fire"))
        pattern = FactPattern(
            "can_generate",
            ("Ignis", "?element")
        )

        self.assertEqual(
            pattern.match(fact),
            {"element": "fire"}
        )

    def test_pattern_rejects_different_predicate(self):
        fact = Fact("can_generate", ("Ignis", "fire"))
        pattern = FactPattern(
            "can_control",
            ("?character", "?element")
        )

        self.assertIsNone(pattern.match(fact))

    def test_pattern_rejects_different_argument_count(self):
        fact = Fact("can_generate", ("Ignis", "fire"))
        pattern = FactPattern(
            "can_generate",
            ("?character",)
        )

        self.assertIsNone(pattern.match(fact))

    def test_repeated_variable_must_match(self):
        fact = Fact("connected_to", ("Ignis", "Glacia"))
        pattern = FactPattern(
            "connected_to",
            ("?entity", "?entity")
        )

        self.assertIsNone(pattern.match(fact))

    def test_repeated_variable_matches_same_value(self):
        fact = Fact("connected_to", ("Ignis", "Ignis"))
        pattern = FactPattern(
            "connected_to",
            ("?entity", "?entity")
        )

        self.assertEqual(
            pattern.match(fact),
            {"entity": "Ignis"}
        )

    def test_pattern_rejects_unnamed_variable(self):
        with self.assertRaises(ValueError):
            FactPattern("can_generate", ("?", "fire"))


if __name__ == "__main__":
    unittest.main()
