import unittest

from engine.inference import KnowledgeBase
from models.facts import Fact, FactPattern, TruthValue


class KnowledgeBaseIndexTests(unittest.TestCase):
    def test_find_only_returns_matching_predicate(self):
        knowledge = KnowledgeBase((
            Fact("owns", ("A", "sword")),
            Fact("knows", ("A", "fire")),
            Fact("owns", ("B", "shield")),
        ))

        result = knowledge.find(
            FactPattern("owns", ("?owner", "?item"))
        )

        self.assertEqual(
            result,
            (
                Fact("owns", ("A", "sword")),
                Fact("owns", ("B", "shield")),
            ),
        )

    def test_conflicted_fact_is_excluded_from_indexed_lookup(self):
        knowledge = KnowledgeBase((
            Fact("owns", ("A", "sword")),
            Fact("owns", ("A", "sword"), TruthValue.FALSE),
        ))

        self.assertEqual(
            knowledge.find(
                FactPattern("owns", ("?owner", "?item"))
            ),
            (),
        )

        self.assertTrue(
            knowledge.is_conflicted("owns", ("A", "sword"))
        )

    def test_adding_second_truth_value_does_not_duplicate_predicate_key(self):
        knowledge = KnowledgeBase()
        true_fact = Fact("owns", ("A", "sword"))
        false_fact = Fact("owns", ("A", "sword"), TruthValue.FALSE)

        self.assertTrue(knowledge.add_fact(true_fact))
        self.assertTrue(knowledge.add_fact(false_fact))
        self.assertEqual(len(knowledge._by_predicate["owns"]), 1)
        self.assertEqual(len(knowledge.get_facts()), 2)


if __name__ == "__main__":
    unittest.main()