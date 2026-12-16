
from dataclasses import dataclass

from models.facts import Fact, TruthValue
from engine.inference import InferenceResult, Derivation


@dataclass(frozen=True)
class ReasoningBranch:
    """One rule-based explanation for a conclusion."""
    derivation: Derivation
    premises: tuple["ReasoningNode", ...]


@dataclass(frozen=True)
class ReasoningNode:
    """A recursively explainable fact."""
    fact: Fact
    is_initial: bool
    branches: tuple[ReasoningBranch, ...] = ()
    cycle_detected: bool = False


@dataclass(frozen=True)
class ReasoningReport:
    """A complete explanation report for a requested fact."""
    fact: Fact
    status: str
    explanation: ReasoningNode | None = None


class ReasoningTrace:
    """Builds and formats explanations from inference results."""

    def __init__(self, result: InferenceResult):
        if not isinstance(result, InferenceResult):
            raise TypeError("Expected an InferenceResult")

        self.result = result

        self._derivations = {}

        for derivation in result.derivations:
            self._derivations.setdefault(
                derivation.conclusion, []
            ).append(derivation)

    def _build_node(self, fact: Fact, visited: frozenset) -> ReasoningNode:
        """Recursively construct the explanation tree."""

        if fact in visited:
            return ReasoningNode(
                fact=fact,
                is_initial=False,
                cycle_detected=True
            )

        dependency = self.result.get_dependency(fact)

        if dependency is None:
            return ReasoningNode(
                fact=fact,
                is_initial=False
            )

        next_visited = visited | {fact}
        branches = []

        for derivation in self._derivations.get(fact, []):
            premise_nodes = tuple(
                self._build_node(premise, next_visited)
                for premise in derivation.premises
            )

            branches.append(
                ReasoningBranch(
                    derivation=derivation,
                    premises=premise_nodes
                )
            )

        return ReasoningNode(
            fact=fact,
            is_initial=dependency.is_initial,
            branches=tuple(branches)
        )

    def explain(self, fact: Fact) -> ReasoningReport:
        """Explain a fact using the available inference history."""

        if not isinstance(fact, Fact):
            raise TypeError("Expected a Fact instance")

        matching_facts = [
            existing
            for existing in self.result.facts
            if (
                existing.predicate == fact.predicate
                and existing.arguments == fact.arguments
            )
        ]

        if not matching_facts:
            return ReasoningReport(
                fact=fact,
                status="UNKNOWN"
            )

        has_true = any(
            item.truth_value == TruthValue.TRUE
            for item in matching_facts
        )

        has_false = any(
            item.truth_value == TruthValue.FALSE
            for item in matching_facts
        )

        if has_true and has_false:
            return ReasoningReport(
                fact=fact,
                status="CONFLICTING"
            )

        if has_false:
            return ReasoningReport(
                fact=fact,
                status="FALSE"
            )

        requested_fact = next(
            item for item in matching_facts
            if item.truth_value == TruthValue.TRUE
        )

        node = self._build_node(requested_fact, frozenset())

        if node.is_initial and node.branches:
            status = "INITIAL AND DERIVED"
        elif node.is_initial:
            status = "INITIAL FACT"
        else:
            status = "DERIVED"

        return ReasoningReport(
            fact=requested_fact,
            status=status,
            explanation=node
        )

    @staticmethod
    def _format_fact(fact: Fact) -> str:
        arguments = ", ".join(fact.arguments)
        return f"{fact.predicate}({arguments})"

    def _format_node(
        self,
        node: ReasoningNode,
        indent: int,
        lines: list[str],
        path_number: int | None = None
    ):
        prefix = " " * indent

        if path_number is not None:
            lines.append(f"{prefix}ALTERNATIVE {path_number}")

        lines.append(
            f"{prefix}FACT: {self._format_fact(node.fact)}"
        )

        if node.cycle_detected:
            lines.append(
                f"{prefix}  Cycle detected; tracing stopped."
            )
            return

        if node.is_initial:
            lines.append(f"{prefix}  Source: Original input fact")

        for index, branch in enumerate(node.branches, start=1):
            lines.append(
                f"{prefix}  RULE: {branch.derivation.rule_name}"
            )
            lines.append(
                f"{prefix}  Rule ID: {branch.derivation.rule_id}"
            )

            lines.append(f"{prefix}  PREMISES:")

            for premise in branch.premises:
                self._format_node(
                    premise,
                    indent + 4,
                    lines
                )

            lines.append(
                f"{prefix}  CONCLUSION: "
                f"{self._format_fact(branch.derivation.conclusion)}"
            )

            if index < len(node.branches):
                lines.append("")

    def format_report(self, fact: Fact) -> str:
        """Generate a human-readable report for a fact."""

        report = self.explain(fact)

        lines = [
            "=" * 55,
            "REASONING REPORT",
            "=" * 55,
            "",
            f"QUERY: {self._format_fact(report.fact)}",
            f"STATUS: {report.status}",
            ""
        ]

        if report.status == "UNKNOWN":
            lines.append(
                "No supporting information was found in the knowledge base."
            )

        elif report.status == "FALSE":
            lines.append(
                "The knowledge base contains an explicit FALSE assertion."
            )

        elif report.status == "CONFLICTING":
            lines.append(
                "Both TRUE and FALSE assertions exist for this statement."
            )
            lines.append(
                "The conclusion cannot be treated as unambiguous."
            )

        elif report.explanation is not None:
            lines.append("REASONING:")

            self._format_node(
                report.explanation,
                2,
                lines
            )

        lines.extend(["", "=" * 55])

        return "\n".join(lines)
