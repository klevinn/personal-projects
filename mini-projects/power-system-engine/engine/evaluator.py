
from dataclasses import dataclass, field
import math

from models.attributes import require_attribute
from models.rules import Comparison, EffectOperation


class EvaluationError(Exception):
    """Raised when a condition or effect cannot be evaluated."""
    pass


@dataclass
class RuleExecutionResult:
    rule_id: str
    rule_name: str
    activated: bool
    changes: list[str] = field(default_factory=list)
    reason: str = ""


def get_attribute_value(character, attribute_name, unit=None):
    """Retrieve a character's attribute value and validate its unit."""
    if character is None:
        raise EvaluationError("Character is missing.")

    try:
        attribute = require_attribute(
            character.attributes,
            attribute_name
        )
    except KeyError as error:
        raise EvaluationError(str(error)) from error

    if attribute.unit != unit:
        raise EvaluationError(
            f"Unit mismatch for {attribute_name}: "
            f"expected {attribute.unit}, received {unit}."
        )

    return attribute.value


def compare_values(actual, operator, expected):
    """Compare two numerical values using a comparison operator."""
    comparisons = {
        Comparison.EQUAL: lambda: actual == expected,
        Comparison.NOT_EQUAL: lambda: actual != expected,
        Comparison.GREATER: lambda: actual > expected,
        Comparison.GREATER_EQUAL: lambda: actual >= expected,
        Comparison.LESS: lambda: actual < expected,
        Comparison.LESS_EQUAL: lambda: actual <= expected
    }

    comparison = comparisons.get(operator)

    if comparison is None:
        raise EvaluationError(
            f"Unsupported comparison operator: {operator}"
        )

    return comparison()


def evaluate_condition(condition, self_character, target_character=None):
    """Evaluate one condition against a character or target."""
    if condition.subject == "self":
        character = self_character
    elif condition.subject == "target":
        character = target_character
    else:
        raise EvaluationError(
            f"Unknown condition subject: {condition.subject}"
        )

    actual_value = get_attribute_value(
        character,
        condition.attribute,
        condition.unit
    )

    return compare_values(
        actual_value,
        condition.operator,
        condition.value
    )


def evaluate_conditions(conditions, self_character, target_character=None):
    """Evaluate all conditions. Every condition must pass."""
    return all(
        evaluate_condition(
            condition,
            self_character,
            target_character
        )
        for condition in conditions
    )


def resolve_subject(subject, self_character, target_character):
    """Resolve whether an effect applies to self or target."""
    if subject == "self":
        character = self_character
    elif subject == "target":
        character = target_character
    else:
        raise EvaluationError(f"Unknown effect subject: {subject}")

    if character is None:
        raise EvaluationError(
            f"Cannot apply effect: {subject} character is missing."
        )

    return character


def calculate_effect_value(attribute, effect, current_value=None):
    """Calculate an effect without modifying the original attribute."""
    current = attribute.value if current_value is None else current_value

    if effect.operation == EffectOperation.MULTIPLY:
        if effect.unit is not None:
            raise EvaluationError(
                "Multiplication requires a unitless multiplier."
            )
        operand = effect.value
    else:
        if effect.unit != attribute.unit:
            raise EvaluationError(
                f"Unit mismatch for {attribute.name}: "
                f"expected {attribute.unit}, received {effect.unit}."
            )
        operand = effect.value

    if effect.operation == EffectOperation.SET:
        result = operand
    elif effect.operation == EffectOperation.ADD:
        result = current + operand
    elif effect.operation == EffectOperation.SUBTRACT:
        result = current - operand
    elif effect.operation == EffectOperation.MULTIPLY:
        result = current * operand
    else:
        raise EvaluationError(
            f"Unsupported effect operation: {effect.operation}"
        )

    if not math.isfinite(result):
        raise EvaluationError("Effect produced a non-finite value.")

    if attribute.category.value == "combat":
        if not 0 <= result <= 100:
            raise EvaluationError(
                f"{attribute.name} must remain between 0 and 100. "
                f"Calculated value: {result}"
            )

    if attribute.category.value == "resource" and result < 0:
        raise EvaluationError(
            f"{attribute.name} cannot become negative."
        )

    return result


def apply_effect(effect, self_character, target_character=None):
    """Apply one effect to a character's attribute."""
    character = resolve_subject(
        effect.subject,
        self_character,
        target_character
    )

    try:
        attribute = require_attribute(
            character.attributes,
            effect.attribute
        )
    except KeyError as error:
        raise EvaluationError(str(error)) from error

    new_value = calculate_effect_value(attribute, effect)
    attribute.value = new_value

    return new_value


def execute_rule(rule, self_character, target_character=None):
    """Evaluate a rule and apply all its effects if conditions pass."""
    conditions_met = evaluate_conditions(
        rule.conditions,
        self_character,
        target_character
    )

    if not conditions_met:
        return RuleExecutionResult(
            rule_id=rule.id,
            rule_name=rule.name,
            activated=False,
            reason="One or more conditions were not satisfied."
        )

    # Calculate all changes before modifying any attributes.
    # This prevents partial changes if an effect fails.
    staged_changes = {}
    change_descriptions = []

    for effect in rule.effects:
        character = resolve_subject(
            effect.subject,
            self_character,
            target_character
        )

        try:
            attribute = require_attribute(
                character.attributes,
                effect.attribute
            )
        except KeyError as error:
            raise EvaluationError(str(error)) from error

        key = (id(character), effect.attribute)

        current_value = staged_changes.get(
            key,
            (character, attribute, attribute.value)
        )[2]

        new_value = calculate_effect_value(
            attribute,
            effect,
            current_value
        )

        staged_changes[key] = (
            character,
            attribute,
            new_value
        )

        change_descriptions.append(
            f"{character.name}.{effect.attribute}: "
            f"{current_value} -> {new_value}"
        )

    # Commit changes only after every effect is valid.
    for character, attribute, new_value in staged_changes.values():
        attribute.value = new_value

    return RuleExecutionResult(
        rule_id=rule.id,
        rule_name=rule.name,
        activated=True,
        changes=change_descriptions,
        reason="All conditions were satisfied."
    )
