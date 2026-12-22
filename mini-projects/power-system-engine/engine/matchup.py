
"""Evidence-based, conditional matchup analysis for fictional characters."""

from dataclasses import dataclass
from enum import Enum

from models.character import Character
from models.facts import Fact, TruthValue


class RelativeResult(Enum):
    CHARACTER_A_HIGHER = "character_a_higher"
    CHARACTER_B_HIGHER = "character_b_higher"
    EQUAL = "equal"


@dataclass(frozen=True)
class AttributeComparison:
    attribute: str
    category: str
    unit: str | None
    character_a_value: float
    character_b_value: float
    result: RelativeResult


@dataclass(frozen=True)
class MatchupInteraction:
    attacker: str
    defender: str
    predicate: str
    details: tuple[str, ...]
    supporting_facts: tuple[Fact, ...] = ()


@dataclass(frozen=True)
class MatchupUnknown:
    topic: str
    reason: str


@dataclass(frozen=True)
class MatchupReport:
    character_a: str
    character_b: str
    comparisons: tuple[AttributeComparison, ...]
    advantages_a: tuple[AttributeComparison, ...]
    advantages_b: tuple[AttributeComparison, ...]
    interactions: tuple[MatchupInteraction, ...]
    unknowns: tuple[MatchupUnknown, ...]
    limitations: tuple[str, ...]

    @property
    def combat_comparisons(self):
        return tuple(
            item for item in self.comparisons
            if item.category == "combat"
        )

    @property
    def physical_comparisons(self):
        return tuple(
            item for item in self.comparisons
            if item.category == "physical"
        )

    @property
    def resource_comparisons(self):
        return tuple(
            item for item in self.comparisons
            if item.category == "resource"
        )

    @property
    def other_comparisons(self):
        known_categories = {"combat", "physical", "resource"}
        return tuple(
            item for item in self.comparisons
            if item.category not in known_categories
        )

    @property
    def has_explicit_interactions(self):
        return bool(self.interactions)

    @property
    def has_comparable_combat_stats(self):
        return bool(self.combat_comparisons)

    def _format_comparison(self, item):
        unit = f" {item.unit}" if item.unit else ""

        if item.result == RelativeResult.CHARACTER_A_HIGHER:
            relation = f"{self.character_a} higher"
        elif item.result == RelativeResult.CHARACTER_B_HIGHER:
            relation = f"{self.character_b} higher"
        else:
            relation = "Equal"

        return (
            f"{item.attribute}: {self.character_a} "
            f"{item.character_a_value}{unit} | {self.character_b} "
            f"{item.character_b_value}{unit} ({relation})"
        )

    def _append_comparison_section(self, lines, heading, comparisons):
        lines.extend(["", heading, "-" * 35])

        if not comparisons:
            lines.append("No directly comparable attributes were found.")
            return

        lines.extend(
            self._format_comparison(item)
            for item in comparisons
        )

    def format_report(self):
        """Return a readable terminal report without declaring a winner."""
        lines = [
            "MATCHUP ANALYSIS",
            "=" * 55,
            f"{self.character_a} vs {self.character_b}",
        ]

        self._append_comparison_section(
            lines,
            "COMBAT STATISTICS",
            self.combat_comparisons,
        )

        lines.extend(["", "STATISTICAL EDGES", "-" * 35])

        if not self.advantages_a and not self.advantages_b:
            lines.append("No unequal, comparable combat attributes were found.")

        for item in self.advantages_a:
            lines.append(
                f"{self.character_a}: higher {item.attribute} "
                f"({item.character_a_value} vs {item.character_b_value})."
            )

        for item in self.advantages_b:
            lines.append(
                f"{self.character_b}: higher {item.attribute} "
                f"({item.character_b_value} vs {item.character_a_value})."
            )

        self._append_comparison_section(
            lines,
            "PHYSICAL ATTRIBUTE COMPARISONS",
            self.physical_comparisons,
        )

        self._append_comparison_section(
            lines,
            "RESOURCE COMPARISONS",
            self.resource_comparisons,
        )

        self._append_comparison_section(
            lines,
            "OTHER ATTRIBUTE COMPARISONS",
            self.other_comparisons,
        )

        lines.extend(["", "EXPLICIT ABILITY INTERACTIONS", "-" * 35])

        if not self.interactions:
            lines.append("No explicit interaction advantages were established.")

        for interaction in self.interactions:
            details = ", ".join(interaction.details)
            suffix = f" ({details})" if details else ""

            lines.append(
                f"{interaction.attacker} -> {interaction.defender}: "
                f"{interaction.predicate}{suffix}"
            )

            for fact in interaction.supporting_facts:
                lines.append(
                    f"  Supported by: {fact.predicate}{fact.arguments}"
                )

        lines.extend(["", "UNKNOWN OR UNRESOLVED", "-" * 35])

        if not self.unknowns:
            lines.append("No additional unknowns were identified by these checks.")

        for unknown in self.unknowns:
            lines.append(f"{unknown.topic}: {unknown.reason}")

        lines.extend(["", "LIMITATIONS", "-" * 35])
        lines.extend(f"- {item}" for item in self.limitations)

        lines.extend([
            "",
            "RESULT: No definitive winner is determined.",
            "=" * 55,
        ])

        return "\n".join(lines)


class MatchupAnalyzer:
    """Compare explicitly modelled character data and known interaction facts."""

    INTERACTION_PREDICATES = {
        "potential_interaction_advantage",
        "elemental_counter",
    }

    @staticmethod
    def _index_attributes(character):
        attributes = {}

        for attribute in character.attributes:
            if attribute.name in attributes:
                raise ValueError(
                    f"Duplicate attribute '{attribute.name}' "
                    f"found on {character.name}"
                )

            attributes[attribute.name] = attribute

        return attributes

    @staticmethod
    def _get_facts(facts, inference_result):
        combined = list(facts)

        if inference_result is not None:
            combined.extend(inference_result.facts)

        unique = []
        seen = set()

        for fact in combined:
            if not isinstance(fact, Fact):
                raise TypeError("Matchup facts must be Fact instances")

            key = (fact.predicate, fact.arguments, fact.truth_value)

            if key not in seen:
                seen.add(key)
                unique.append(fact)

        return tuple(unique)

    @staticmethod
    def _compare_attributes(character_a, character_b, unknowns):
        attributes_a = MatchupAnalyzer._index_attributes(character_a)
        attributes_b = MatchupAnalyzer._index_attributes(character_b)
        comparisons = []

        for name in sorted(attributes_a.keys() | attributes_b.keys()):
            first = attributes_a.get(name)
            second = attributes_b.get(name)

            if first is None or second is None:
                present = (
                    character_a.name
                    if first is not None
                    else character_b.name
                )
                missing = (
                    character_b.name
                    if first is not None
                    else character_a.name
                )

                unknowns.append(MatchupUnknown(
                    name,
                    f"{missing} has no '{name}' attribute; "
                    f"{present}'s value cannot be compared directly."
                ))
                continue

            if first.category != second.category or first.unit != second.unit:
                unknowns.append(MatchupUnknown(
                    name,
                    "The attributes use different categories or units, "
                    "so their values are not directly comparable."
                ))
                continue

            if first.value > second.value:
                result = RelativeResult.CHARACTER_A_HIGHER
            elif first.value < second.value:
                result = RelativeResult.CHARACTER_B_HIGHER
            else:
                result = RelativeResult.EQUAL

            comparisons.append(AttributeComparison(
                attribute=name,
                category=first.category.value,
                unit=first.unit,
                character_a_value=first.value,
                character_b_value=second.value,
                result=result,
            ))

        return tuple(comparisons)

    @staticmethod
    def _find_conflicted_interactions(character_a, character_b, facts):
        """Identify interaction assertions supported as both TRUE and FALSE."""
        truth_values = {}

        for fact in facts:
            if fact.predicate not in MatchupAnalyzer.INTERACTION_PREDICATES:
                continue

            if len(fact.arguments) < 2:
                continue

            attacker, defender = fact.arguments[:2]

            valid_pair = (
                (attacker == character_a.name and defender == character_b.name)
                or (attacker == character_b.name and defender == character_a.name)
            )

            if not valid_pair:
                continue

            key = (fact.predicate, fact.arguments)
            truth_values.setdefault(key, set()).add(fact.truth_value)

        conflicts = []

        for (predicate, arguments), values in truth_values.items():
            if (
                TruthValue.TRUE not in values
                or TruthValue.FALSE not in values
            ):
                continue

            attacker, defender = arguments[:2]
            details = ", ".join(arguments[2:])

            topic = f"{predicate}: {attacker} -> {defender}"

            if details:
                topic += f" ({details})"

            conflicts.append(MatchupUnknown(
                topic,
                "Conflicting TRUE and FALSE facts exist for this "
                "interaction. It cannot be treated as established."
            ))

        return tuple(conflicts)

    @staticmethod
    def _find_interactions(character_a, character_b, facts, inference_result):
        interactions = []
        seen = set()
        truth_values = {}

        # Index truth values by the complete fact identity.
        for fact in facts:
            key = (fact.predicate, fact.arguments)
            truth_values.setdefault(key, set()).add(fact.truth_value)

        for fact in facts:
            if fact.truth_value != TruthValue.TRUE:
                continue

            if fact.predicate not in MatchupAnalyzer.INTERACTION_PREDICATES:
                continue

            if len(fact.arguments) < 2:
                continue

            key = (fact.predicate, fact.arguments)

            # A TRUE assertion contradicted by FALSE is not established.
            if TruthValue.FALSE in truth_values.get(key, set()):
                continue

            attacker, defender = fact.arguments[:2]

            valid_pair = (
                (attacker == character_a.name and defender == character_b.name)
                or (attacker == character_b.name and defender == character_a.name)
            )

            if not valid_pair:
                continue

            interaction_key = (
                attacker,
                defender,
                fact.predicate,
                fact.arguments[2:],
            )

            if interaction_key in seen:
                continue

            seen.add(interaction_key)

            if inference_result is not None:
                roots = inference_result.get_root_facts(fact)
                supporting_facts = tuple(roots) if roots else (fact,)
            else:
                supporting_facts = (fact,)

            interactions.append(MatchupInteraction(
                attacker=attacker,
                defender=defender,
                predicate=fact.predicate,
                details=tuple(fact.arguments[2:]),
                supporting_facts=supporting_facts,
            ))

        return tuple(interactions)

    def analyze(self, character_a, character_b, facts=(), inference_result=None):
        """Build a conditional matchup report from two characters and known facts."""
        if not isinstance(character_a, Character) or not isinstance(character_b, Character):
            raise TypeError("Both matchup participants must be Character instances")

        if character_a is character_b or character_a.id == character_b.id:
            raise ValueError("A matchup requires two different characters")

        facts = self._get_facts(facts, inference_result)
        unknowns = []

        comparisons = self._compare_attributes(
            character_a,
            character_b,
            unknowns,
        )

        advantages_a = tuple(
            item for item in comparisons
            if item.category == "combat"
            and item.result == RelativeResult.CHARACTER_A_HIGHER
        )

        advantages_b = tuple(
            item for item in comparisons
            if item.category == "combat"
            and item.result == RelativeResult.CHARACTER_B_HIGHER
        )

        interactions = self._find_interactions(
            character_a,
            character_b,
            facts,
            inference_result,
        )

        # Preserve conflicts as explicit unknowns instead of hiding them.
        unknowns.extend(
            self._find_conflicted_interactions(
                character_a,
                character_b,
                facts,
            )
        )

        if not interactions:
            unknowns.append(MatchupUnknown(
                "Ability interactions",
                "No explicit, rule-derived interaction advantage was found "
                "for this pair. Ability descriptions are not interpreted "
                "as formal rules."
            ))

        if not any(item.category == "combat" for item in comparisons):
            unknowns.append(MatchupUnknown(
                "Combat statistics",
                "The characters have no shared, directly comparable "
                "combat attributes."
            ))

        limitations = (
            "A higher combat attribute is reported as a statistical edge, "
            "not proof of winning an exchange or the matchup.",
            "Physical and resource attributes are compared numerically but "
            "are not automatically labelled advantages; their usefulness "
            "depends on context.",
            "Ability descriptions are metadata. Interactions require explicit "
            "facts or conclusions produced by inference rules.",
            "This analysis does not simulate tactics, timing, terrain, range "
            "positioning, skill, or unmodelled conditions.",
        )

        return MatchupReport(
            character_a=character_a.name,
            character_b=character_b.name,
            comparisons=comparisons,
            advantages_a=advantages_a,
            advantages_b=advantages_b,
            interactions=interactions,
            unknowns=tuple(unknowns),
            limitations=limitations,
        )
