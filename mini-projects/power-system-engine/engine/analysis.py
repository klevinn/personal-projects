"""Static consistency and potential exploit analysis for fictional worlds."""

from dataclasses import dataclass
from enum import Enum
import math

from models.facts import Fact, TruthValue
from models.constraints import WorldConstraint
from models.rules import Comparison, EffectOperation


class IssueSeverity(Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass(frozen=True)
class AnalysisIssue:
    code: str
    severity: IssueSeverity
    title: str
    description: str
    evidence: tuple[str, ...] = ()
    recommendation: str = ""


@dataclass(frozen=True)
class ConsistencyReport:
    issues: tuple[AnalysisIssue, ...]
    characters_checked: int
    rules_checked: int
    facts_checked: int
    constraints_checked: int
    limitations: tuple[str, ...] = ()

    @property
    def errors(self):
        return tuple(issue for issue in self.issues if issue.severity == IssueSeverity.ERROR)

    @property
    def warnings(self):
        return tuple(issue for issue in self.issues if issue.severity == IssueSeverity.WARNING)

    @property
    def info(self):
        return tuple(issue for issue in self.issues if issue.severity == IssueSeverity.INFO)

    @property
    def is_consistent(self):
        """True when no definite error was found; warnings may still exist."""
        return not self.errors


class ConsistencyAnalyzer:
    """Inspect explicit world data and inference results for logical risks."""

    _COMPARATORS = {
        Comparison.EQUAL: lambda left, right: left == right,
        Comparison.NOT_EQUAL: lambda left, right: left != right,
        Comparison.GREATER: lambda left, right: left > right,
        Comparison.GREATER_EQUAL: lambda left, right: left >= right,
        Comparison.LESS: lambda left, right: left < right,
        Comparison.LESS_EQUAL: lambda left, right: left <= right,
    }

    @staticmethod
    def _condition_signature(conditions):
        return tuple(sorted(
            (item.subject, item.attribute, item.operator.value, item.value, item.unit or "")
            for item in conditions
        ))

    @staticmethod
    def _effect_groups(effects):
        grouped = {}
        for effect in effects:
            grouped.setdefault((effect.subject, effect.attribute), []).append(effect)
        return grouped

    def _check_facts(self, facts, issues):
        assertions = {}
        for fact in facts:
            key = (fact.predicate, fact.arguments)
            assertions.setdefault(key, {})[fact.truth_value] = fact

        for (predicate, arguments), values in assertions.items():
            if TruthValue.TRUE in values and TruthValue.FALSE in values:
                issues.append(AnalysisIssue(
                    code="FACT_CONTRADICTION",
                    severity=IssueSeverity.ERROR,
                    title="Conflicting fact assertions",
                    description=(
                        f"The same proposition is asserted as both TRUE and FALSE: "
                        f"{predicate}{arguments}."
                    ),
                    evidence=("TRUE and FALSE assertions share the same predicate and arguments.",),
                    recommendation="Resolve the conflicting source facts or represent the uncertainty explicitly outside the fact set."
                ))

    def _check_attributes(self, characters, issues):
        for character in characters:
            owners = [(character.name, character.attributes)]
            owners.extend(
                (f"{character.name}'s ability {ability.name}", ability.attributes)
                for ability in character.abilities
            )
            for owner_name, owner_attributes in owners:
                for attribute in owner_attributes:
                    value = attribute.value
                    self._check_attribute_value(owner_name, attribute, value, issues)

    @staticmethod
    def _check_attribute_value(owner_name, attribute, value, issues):
        if not math.isfinite(value):
            issues.append(AnalysisIssue(
                "INVALID_ATTRIBUTE_VALUE", IssueSeverity.ERROR,
                "Non-finite attribute value",
                f"{owner_name}.{attribute.name} is not finite.",
                (f"Current value: {value}",),
                "Assign a finite numeric value."
            ))
        elif attribute.category.value == "combat" and not 0 <= value <= 100:
            issues.append(AnalysisIssue(
                "COMBAT_ATTRIBUTE_OUT_OF_RANGE", IssueSeverity.ERROR,
                "Combat attribute outside its valid range",
                f"{owner_name}.{attribute.name} must be between 0 and 100.",
                (f"Current value: {value}",),
                "Bring the combat attribute back into the 0–100 range."
            ))
        elif attribute.category.value == "resource" and value < 0:
            issues.append(AnalysisIssue(
                "NEGATIVE_RESOURCE", IssueSeverity.ERROR,
                "Negative resource value",
                f"{owner_name}.{attribute.name} cannot be negative.",
                (f"Current value: {value}",),
                "Correct the resource value or the operation that changed it."
            ))

    def _check_constraints(self, characters, constraints, issues):
        characters_by_id = {character.id: character for character in characters}
        for constraint in constraints:
            character = characters_by_id.get(constraint.character_id)
            if character is None:
                issues.append(AnalysisIssue(
                    "CONSTRAINT_CHARACTER_MISSING", IssueSeverity.ERROR,
                    "Constraint references an unknown character",
                    f"Constraint references character ID '{constraint.character_id}'.",
                    recommendation="Correct the character ID or remove the stale constraint."
                ))
                continue

            attributes = {item.name: item for item in character.attributes}
            left = attributes.get(constraint.attribute)
            right = attributes.get(constraint.other_attribute) if constraint.other_attribute else None
            if left is None or (constraint.other_attribute and right is None):
                missing = constraint.attribute if left is None else constraint.other_attribute
                issues.append(AnalysisIssue(
                    "CONSTRAINT_ATTRIBUTE_MISSING", IssueSeverity.ERROR,
                    "Constraint references a missing attribute",
                    f"{character.name} does not have attribute '{missing}'.",
                    recommendation="Correct the constraint to reference existing character attributes."
                ))
                continue

            if right is not None:
                if left.unit != right.unit:
                    issues.append(AnalysisIssue(
                        "CONSTRAINT_UNIT_MISMATCH", IssueSeverity.ERROR,
                        "Constraint compares incompatible units",
                        f"{character.name}.{left.name} uses '{left.unit}' while {right.name} uses '{right.unit}'.",
                        recommendation="Only compare attributes that use compatible units."
                    ))
                    continue
                expected = right.value
                expected_label = f"{right.name} ({expected} {right.unit or ''})".strip()
            else:
                if left.unit != constraint.unit:
                    issues.append(AnalysisIssue(
                        "CONSTRAINT_UNIT_MISMATCH", IssueSeverity.ERROR,
                        "Constraint unit does not match attribute",
                        f"{character.name}.{left.name} uses '{left.unit}', but the constraint uses '{constraint.unit}'.",
                        recommendation="Correct the constraint's unit."
                    ))
                    continue
                expected = constraint.value
                expected_label = str(expected)

            passed = self._COMPARATORS[constraint.operator](left.value, expected)
            if not passed:
                issues.append(AnalysisIssue(
                    "WORLD_CONSTRAINT_VIOLATION", IssueSeverity.ERROR,
                    "Declared world constraint violated",
                    constraint.description or f"{character.name}.{left.name} violates its declared constraint.",
                    (f"{left.name} = {left.value}; required {constraint.operator.value} {expected_label}.",),
                    "Correct the state or revise the declared constraint if the rule is intentional."
                ))

    def _check_rule_conflicts(self, rules, issues):
        for index, first in enumerate(rules):
            first_signature = self._condition_signature(first.conditions)
            first_groups = self._effect_groups(first.effects)
            for second in rules[index + 1:]:
                if first_signature != self._condition_signature(second.conditions):
                    continue
                second_groups = self._effect_groups(second.effects)
                for key in first_groups.keys() & second_groups.keys():
                    first_sets = [effect for effect in first_groups[key] if effect.operation == EffectOperation.SET]
                    second_sets = [effect for effect in second_groups[key] if effect.operation == EffectOperation.SET]
                    for left in first_sets:
                        for right in second_sets:
                            if left.value != right.value or left.unit != right.unit:
                                issues.append(AnalysisIssue(
                                    "CONFLICTING_RULE_EFFECTS", IssueSeverity.WARNING,
                                    "Rules assign incompatible values",
                                    f"'{first.name}' and '{second.name}' have identical conditions but assign different values to {key[0]}.{key[1]}.",
                                    (f"{first.name}: SET {left.value} {left.unit or ''}", f"{second.name}: SET {right.value} {right.unit or ''}"),
                                    "Define precedence, mutually exclusive conditions, or an explicit resolution policy."
                                ))

                    first_adds = [effect for effect in first_groups[key] if effect.operation == EffectOperation.ADD and effect.value != 0]
                    second_adds = [effect for effect in second_groups[key] if effect.operation == EffectOperation.ADD and effect.value != 0]
                    for left in first_adds:
                        for right in second_adds:
                            if (left.value > 0) == (right.value > 0) and left.unit == right.unit:
                                issues.append(AnalysisIssue(
                                    "POTENTIAL_RULE_STACKING", IssueSeverity.WARNING,
                                    "Rules may stack their effects",
                                    f"'{first.name}' and '{second.name}' can both add to {key[0]}.{key[1]} under identical conditions.",
                                    (f"{first.name}: ADD {left.value} {left.unit or ''}", f"{second.name}: ADD {right.value} {right.unit or ''}"),
                                    "Confirm that cumulative application is intended and that attribute limits remain respected."
                                ))

    def _check_inference_cycles(self, inference_rules, issues):
        graph = {}
        for rule in inference_rules:
            conclusion = rule.conclusion.predicate
            for premise in rule.premises:
                graph.setdefault(premise.predicate, set()).add(conclusion)
                graph.setdefault(conclusion, set())

        index = 0
        stack = []
        on_stack = set()
        indices = {}
        lowlinks = {}

        def visit(node):
            nonlocal index
            indices[node] = lowlinks[node] = index
            index += 1
            stack.append(node)
            on_stack.add(node)
            for neighbour in graph.get(node, ()):
                if neighbour not in indices:
                    visit(neighbour)
                    lowlinks[node] = min(lowlinks[node], lowlinks[neighbour])
                elif neighbour in on_stack:
                    lowlinks[node] = min(lowlinks[node], indices[neighbour])
            if lowlinks[node] == indices[node]:
                component = []
                while True:
                    member = stack.pop()
                    on_stack.remove(member)
                    component.append(member)
                    if member == node:
                        break
                if len(component) > 1 or node in graph.get(node, set()):
                    cycle = tuple(sorted(component))
                    issues.append(AnalysisIssue(
                        "CIRCULAR_INFERENCE_DEPENDENCY", IssueSeverity.WARNING,
                        "Circular inference dependency detected",
                        "Inference predicates participate in a dependency cycle: " + ", ".join(cycle) + ".",
                        tuple(f"{rule.id}: {', '.join(p.predicate for p in rule.premises)} -> {rule.conclusion.predicate}" for rule in inference_rules if rule.conclusion.predicate in component),
                        "Review whether the recursion is intentional. Cycles are not automatically errors; forward chaining should still converge over a finite fact set."
                    ))

        for node in graph:
            if node not in indices:
                visit(node)

    def _check_inference_result(self, inference_result, issues):
        if inference_result is None:
            return
        self._check_facts(inference_result.facts, issues)

    def analyze(self, characters=(), rules=(), facts=(), inference_rules=(), inference_result=None, constraints=()):
        """Return evidence-backed findings for the supplied world components."""
        characters = tuple(characters)
        rules = tuple(rules)
        facts = tuple(facts)
        inference_rules = tuple(inference_rules)
        constraints = tuple(constraints)

        if any(not isinstance(fact, Fact) for fact in facts):
            raise TypeError("Analysis facts must be Fact instances")
        if any(not isinstance(item, WorldConstraint) for item in constraints):
            raise TypeError("Constraints must be WorldConstraint instances")

        issues = []
        self._check_facts(facts, issues)
        self._check_attributes(characters, issues)
        self._check_constraints(characters, constraints, issues)
        self._check_rule_conflicts(rules, issues)
        self._check_inference_cycles(inference_rules, issues)
        self._check_inference_result(inference_result, issues)

        # Avoid duplicate conflict findings when the same conflict appears in
        # both the initial facts and the completed inference result.
        unique = {}
        for issue in issues:
            key = (issue.code, issue.title, issue.description, issue.evidence)
            unique[key] = issue

        limitations = [
            "Rule-interaction checks currently compare identical condition sets; "
            "they do not prove all possible overlaps between different conditions.",
            "Analysis checks the current state and declared constraints; it does not "
            "simulate every possible future sequence of rule applications.",
        ]
        if any(character.abilities for character in characters):
            limitations.append(
                "Ability descriptions and ability attributes are metadata only; "
                "ability-combination analysis requires formal ability conditions and effects."
            )

        return ConsistencyReport(
            issues=tuple(unique.values()),
            characters_checked=len(characters),
            rules_checked=len(rules),
            facts_checked=len(inference_result.facts) if inference_result is not None else len(facts),
            constraints_checked=len(constraints),
            limitations=tuple(limitations)
        )
