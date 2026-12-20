from dataclasses import dataclass
from itertools import product
from typing import Iterator

from models.facts import Fact, FactPattern, TruthValue
from models.inference import InferenceRule


class InferenceError(Exception):
    """Raised when inference cannot be completed safely."""


class KnowledgeBase:
    """Stores facts with predicate indexing and conflict-aware lookups."""

    def __init__(self, facts=()):
        self._facts = {}
        self._by_predicate = {}

        for fact in facts:
            self.add_fact(fact)

    @staticmethod
    def _fact_key(fact):
        return fact.predicate, fact.arguments

    def add_fact(self, fact: Fact) -> bool:
        """Add an assertion and index its key by predicate."""
        if not isinstance(fact, Fact):
            raise TypeError("Knowledge base only accepts Fact instances")

        key = self._fact_key(fact)
        assertions = self._facts.setdefault(key, {})

        if fact.truth_value in assertions:
            return False

        if not assertions:
            self._by_predicate.setdefault(fact.predicate, []).append(key)

        assertions[fact.truth_value] = fact
        return True

    def get_facts(self) -> tuple[Fact, ...]:
        """Return all stored assertions in insertion order."""
        return tuple(
            fact
            for assertions in self._facts.values()
            for fact in assertions.values()
        )

    def is_conflicted(self, predicate: str, arguments: tuple[str, ...]) -> bool:
        """Check whether TRUE and FALSE assertions coexist."""
        assertions = self._facts.get((predicate, tuple(arguments)), {})
        return (
            TruthValue.TRUE in assertions
            and TruthValue.FALSE in assertions
        )

    def find(self, pattern: FactPattern) -> tuple[Fact, ...]:
        """Find unconflicted TRUE facts using a predicate-specific index."""
        if not isinstance(pattern, FactPattern):
            raise TypeError("Expected a FactPattern")

        matches = []

        for key in self._by_predicate.get(pattern.predicate, ()):
            assertions = self._facts[key]

            if TruthValue.TRUE not in assertions or TruthValue.FALSE in assertions:
                continue

            fact = assertions[TruthValue.TRUE]

            if pattern.match(fact) is not None:
                matches.append(fact)

        return tuple(matches)


@dataclass(frozen=True)
class Derivation:
    """Records how an inference rule produced a conclusion."""
    rule_id: str
    rule_name: str
    premises: tuple[Fact, ...]
    conclusion: Fact
    derivation_id: int


@dataclass(frozen=True)
class FactDependency:
    """Describes the provenance of a fact."""
    fact: Fact
    is_initial: bool
    derivation_ids: tuple[int, ...]
    direct_dependencies: tuple[Fact, ...]
    root_supports: tuple[tuple[Fact, ...], ...]

    @property
    def root_facts(self) -> tuple[Fact, ...]:
        """Return the unique original facts across all support paths."""
        roots = []

        for support in self.root_supports:
            for fact in support:
                if fact not in roots:
                    roots.append(fact)

        return tuple(roots)


@dataclass(frozen=True)
class InferenceResult:
    """Contains completed inference and dependency information."""
    facts: tuple[Fact, ...]
    derived_facts: tuple[Fact, ...]
    derivations: tuple[Derivation, ...]
    dependencies: tuple[FactDependency, ...]
    iterations: int

    def get_dependency(self, fact: Fact) -> FactDependency | None:
        """Retrieve dependency information for a specific fact."""
        return next(
            (
                dependency
                for dependency in self.dependencies
                if dependency.fact == fact
            ),
            None
        )

    def get_root_facts(self, fact: Fact) -> tuple[Fact, ...]:
        """Retrieve original facts supporting a conclusion."""
        dependency = self.get_dependency(fact)

        if dependency is None:
            return ()

        return dependency.root_facts


class InferenceEngine:
    """Applies rules using forward chaining."""

    def _match_rule(
        self,
        rule: InferenceRule,
        knowledge_base: KnowledgeBase
    ) -> Iterator[tuple[dict[str, str], tuple[Fact, ...]]]:
        """Find consistent combinations satisfying a rule."""

        def match_premise(index, bindings, matched_facts):
            if index == len(rule.premises):
                yield dict(bindings), tuple(matched_facts)
                return

            pattern = rule.premises[index]

            for fact in knowledge_base.find(pattern):
                fact_bindings = pattern.match(fact)

                if fact_bindings is None:
                    continue

                merged_bindings = dict(bindings)
                compatible = True

                for variable, value in fact_bindings.items():
                    if (
                        variable in merged_bindings
                        and merged_bindings[variable] != value
                    ):
                        compatible = False
                        break

                    merged_bindings[variable] = value

                if not compatible:
                    continue

                yield from match_premise(
                    index + 1,
                    merged_bindings,
                    matched_facts + [fact]
                )

        yield from match_premise(0, {}, [])

    @staticmethod
    def _build_dependencies(facts, initial_facts, derivations):
        """Build provenance while preserving alternative support paths."""
        initial_fact_set = set(initial_facts)
        derivations_by_conclusion = {}
        direct_dependencies = {}

        for derivation in derivations:
            conclusion = derivation.conclusion
            derivations_by_conclusion.setdefault(conclusion, []).append(
                derivation
            )
            dependencies = direct_dependencies.setdefault(conclusion, [])

            for premise in derivation.premises:
                if premise not in dependencies:
                    dependencies.append(premise)

        root_supports = {}

        conflicted_keys = {
            (fact.predicate, fact.arguments)
            for fact in facts
            if fact.truth_value == TruthValue.TRUE
            and any(
                other.predicate == fact.predicate
                and other.arguments == fact.arguments
                and other.truth_value == TruthValue.FALSE
                for other in facts
            )
        }

        for fact in facts:
            conflicted = (
                fact.truth_value == TruthValue.TRUE
                and any(
                    other.predicate == fact.predicate
                    and other.arguments == fact.arguments
                    and other.truth_value == TruthValue.FALSE
                    for other in facts
                )
            )

            if (
                fact in initial_fact_set
                and fact.truth_value == TruthValue.TRUE
                and not conflicted
            ):
                root_supports[fact] = [(fact,)]
            else:
                root_supports[fact] = []

        changed = True

        while changed:
            changed = False

            for derivation in derivations:
                if (
                    derivation.conclusion.predicate,
                    derivation.conclusion.arguments
                ) in conflicted_keys:
                    continue

                premise_supports = [
                    root_supports.get(premise, [])
                    for premise in derivation.premises
                ]

                if not premise_supports or any(
                    not supports for supports in premise_supports
                ):
                    continue

                conclusion = derivation.conclusion
                existing_supports = root_supports.setdefault(conclusion, [])

                for combination in product(*premise_supports):
                    combined = []

                    for support in combination:
                        for root in support:
                            if root not in combined:
                                combined.append(root)

                    support = tuple(combined)

                    if support not in existing_supports:
                        existing_supports.append(support)
                        changed = True

        dependencies = []

        for fact in facts:
            fact_derivations = derivations_by_conclusion.get(fact, [])

            dependencies.append(
                FactDependency(
                    fact=fact,
                    is_initial=fact in initial_fact_set,
                    derivation_ids=tuple(
                        derivation.derivation_id
                        for derivation in fact_derivations
                    ),
                    direct_dependencies=tuple(
                        direct_dependencies.get(fact, [])
                    ),
                    root_supports=tuple(root_supports.get(fact, []))
                )
            )

        return tuple(dependencies)

    def run(self, facts, rules) -> InferenceResult:
        """Apply rules repeatedly until no new facts can be derived."""
        facts = tuple(facts)
        rules = tuple(rules)

        if not all(isinstance(fact, Fact) for fact in facts):
            raise TypeError("All initial facts must be Fact instances")

        if not all(isinstance(rule, InferenceRule) for rule in rules):
            raise TypeError("All rules must be InferenceRule instances")

        rule_ids = [rule.id for rule in rules]

        if len(rule_ids) != len(set(rule_ids)):
            raise ValueError("Inference rule IDs must be unique")

        knowledge_base = KnowledgeBase(facts)
        derivations = []
        seen_derivations = set()
        derived_facts = []
        iteration_count = 0

        while True:
            iteration_count += 1
            new_facts_count = 0

            for rule in rules:
                for bindings, matched_premises in self._match_rule(
                    rule,
                    knowledge_base
                ):
                    conclusion = rule.conclusion.instantiate(bindings)
                    derivation_key = (
                        rule.id,
                        matched_premises,
                        conclusion
                    )

                    if derivation_key not in seen_derivations:
                        seen_derivations.add(derivation_key)
                        derivations.append(
                            Derivation(
                                rule_id=rule.id,
                                rule_name=rule.name,
                                premises=matched_premises,
                                conclusion=conclusion,
                                derivation_id=len(derivations) + 1
                            )
                        )

                    if knowledge_base.add_fact(conclusion):
                        new_facts_count += 1
                        derived_facts.append(conclusion)

            if new_facts_count == 0:
                break

        all_facts = knowledge_base.get_facts()
        dependencies = self._build_dependencies(
            all_facts,
            facts,
            derivations
        )

        return InferenceResult(
            facts=all_facts,
            derived_facts=tuple(derived_facts),
            derivations=tuple(derivations),
            dependencies=dependencies,
            iterations=iteration_count
        )