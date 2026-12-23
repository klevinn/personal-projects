
import unittest

from models.facts import Fact, FactPattern, FactTemplate, TruthValue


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

    def test_rejects_string_as_argument_container(self):
        with self.assertRaises(ValueError):
            Fact("can_generate", "Ignis")

    def test_rejects_none_as_argument_container(self):
        with self.assertRaises(ValueError):
            Fact("can_generate", None)

    def test_accepts_list_and_converts_to_tuple(self):
        fact = Fact("can_generate", ["Ignis", "fire"])

        self.assertEqual(fact.arguments, ("Ignis", "fire"))

    def test_rejects_invalid_argument_types(self):
        with self.assertRaises(ValueError):
            Fact("can_generate", ("Ignis", 123))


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

    def test_rejects_string_as_argument_container(self):
        with self.assertRaises(ValueError):
            FactPattern("can_generate", "Ignis")

    def test_rejects_none_as_argument_container(self):
        with self.assertRaises(ValueError):
            FactPattern("can_generate", None)

    def test_rejects_invalid_variable_name(self):
        with self.assertRaises(ValueError):
            FactPattern("can_generate", ("?invalid-name",))

    def test_rejects_non_fact_during_matching(self):
        pattern = FactPattern("can_generate", ("?character",))

        with self.assertRaises(TypeError):
            pattern.match("not a fact")


class TestFactTemplate(unittest.TestCase):

    def test_rejects_string_as_argument_container(self):
        with self.assertRaises(ValueError):
            FactTemplate("can_generate", "Ignis")

    def test_rejects_none_as_argument_container(self):
        with self.assertRaises(ValueError):
            FactTemplate("can_generate", None)

    def test_rejects_invalid_variable_name(self):
        with self.assertRaises(ValueError):
            FactTemplate("can_generate", ("?invalid-name",))

    def test_rejects_non_dictionary_bindings(self):
        template = FactTemplate(
            "can_generate",
            ("?character",)
        )

        with self.assertRaises(TypeError):
            template.instantiate(["Ignis"])

    def test_rejects_missing_binding(self):
        template = FactTemplate(
            "can_generate",
            ("?character", "fire")
        )

        with self.assertRaises(ValueError):
            template.instantiate({})

    def test_instantiates_valid_bindings(self):
        template = FactTemplate(
            "can_generate",
            ("?character", "fire")
        )

        fact = template.instantiate({"character": "Ignis"})

        self.assertEqual(
            fact,
            Fact("can_generate", ("Ignis", "fire"))
        )

    def test_instantiated_fact_validates_binding_values(self):
        template = FactTemplate(
            "can_generate",
            ("?character",)
        )

        with self.assertRaises(ValueError):
            template.instantiate({"character": ""})

    def test_instantiates_multiple_variables(self):
        template = FactTemplate(
            "potential_advantage",
            ("?attacker", "?defender")
        )

        fact = template.instantiate({
            "attacker": "Ignis",
            "defender": "Glacia"
        })

        self.assertEqual(
            fact.arguments,
            ("Ignis", "Glacia")
        )



if __name__ == "__main__":
    unittest.main()
