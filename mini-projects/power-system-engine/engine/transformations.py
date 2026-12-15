
from dataclasses import dataclass, field

from models.attributes import require_attribute, AttributeCategory
from models.rules import (
    Transformation,
    ReversalStrategy,
    Effect,
    EffectOperation
)
from engine.evaluator import (
    EvaluationError,
    evaluate_conditions,
    calculate_effect_value
)


@dataclass
class TransformationResult:
    success: bool
    transformation_name: str
    changes: list[str] = field(default_factory=list)
    reason: str = ""


@dataclass
class ActiveTransformation:
    character: object
    transformation: Transformation
    snapshots: dict[str, float] = field(default_factory=dict)
    effects: list[Effect] = field(default_factory=list)


class TransformationEngine:
    """Manage character transformation states and reversals."""

    def __init__(self):
        self.active_transformations = {}

    def is_transformed(self, character):
        """Check whether a character has an active transformation."""
        return character.id in self.active_transformations

    def get_active_transformation(self, character):
        """Retrieve the character's active transformation."""
        record = self.active_transformations.get(character.id)
        return record.transformation if record else None

    def _validate_transformation(self, character, transformation):
        """Validate transformation mechanics before activation."""
        if transformation.reversible == ReversalStrategy.REVERSE_EFFECTS:
            for effect in transformation.effects:
                if effect.operation not in {
                    EffectOperation.ADD,
                    EffectOperation.SUBTRACT
                }:
                    raise EvaluationError(
                        "Reverse-effects transformations only support "
                        "ADD and SUBTRACT operations."
                    )

        for effect in transformation.effects:
            if effect.subject != "self":
                raise EvaluationError(
                    "Transformation effects can only target self."
                )

            if effect.attribute == transformation.energy_attribute:
                raise EvaluationError(
                    "Transformation effects cannot directly modify "
                    "the energy attribute. Use energy_cost instead."
                )

            try:
                require_attribute(
                    character.attributes,
                    effect.attribute
                )
            except KeyError as error:
                raise EvaluationError(str(error)) from error

    def activate(self, character, transformation):
        """Activate a transformation and apply its effects."""
        if self.is_transformed(character):
            raise EvaluationError(
                f"{character.name} already has an active transformation."
            )

        self._validate_transformation(character, transformation)

        conditions_met = evaluate_conditions(
            transformation.activation_conditions,
            character
        )

        if not conditions_met:
            return TransformationResult(
                success=False,
                transformation_name=transformation.name,
                reason="Transformation conditions were not satisfied."
            )

        staged_values = {
            attribute.name: attribute.value
            for attribute in character.attributes
        }

        snapshots = {}
        changes = []

        # Deduct transformation energy cost.
        if transformation.energy_cost > 0:
            try:
                energy = require_attribute(
                    character.attributes,
                    transformation.energy_attribute
                )
            except KeyError as error:
                raise EvaluationError(str(error)) from error

            if energy.category != AttributeCategory.RESOURCE:
                raise EvaluationError(
                    "Energy attribute must be a resource attribute."
                )

            if energy.unit != "energy":
                raise EvaluationError(
                    "Energy attribute must use the 'energy' unit."
                )

            if staged_values[energy.name] < transformation.energy_cost:
                return TransformationResult(
                    success=False,
                    transformation_name=transformation.name,
                    reason="Insufficient energy."
                )

            new_energy = calculate_effect_value(
                energy,
                Effect(
                    "self",
                    energy.name,
                    EffectOperation.SUBTRACT,
                    transformation.energy_cost,
                    energy.unit
                ),
                staged_values[energy.name]
            )

            staged_values[energy.name] = new_energy

            changes.append(
                f"{energy.name}: {energy.value} -> {new_energy}"
            )

        # Calculate transformation effects.
        for effect in transformation.effects:
            attribute = require_attribute(
                character.attributes,
                effect.attribute
            )

            snapshots.setdefault(
                attribute.name,
                attribute.value
            )

            previous_value = staged_values[attribute.name]

            new_value = calculate_effect_value(
                attribute,
                effect,
                previous_value
            )

            staged_values[attribute.name] = new_value

            changes.append(
                f"{attribute.name}: {previous_value} -> {new_value}"
            )

        # Commit only after every operation has passed validation.
        for attribute in character.attributes:
            attribute.value = staged_values[attribute.name]

        self.active_transformations[character.id] = ActiveTransformation(
            character=character,
            transformation=transformation,
            snapshots=snapshots,
            effects=list(transformation.effects)
        )

        return TransformationResult(
            success=True,
            transformation_name=transformation.name,
            changes=changes,
            reason="Transformation activated successfully."
        )

    def revert(self, character):
        """Revert an active transformation using its configured strategy."""
        record = self.active_transformations.get(character.id)

        if record is None:
            raise EvaluationError(
                f"{character.name} has no active transformation."
            )

        if record.character is not character:
            raise EvaluationError(
                "Character instance does not match the active transformation."
            )

        transformation = record.transformation
        strategy = transformation.reversible

        if strategy is None:
            raise EvaluationError(
                f"{transformation.name} cannot be reverted."
            )

        staged_values = {
            attribute.name: attribute.value
            for attribute in character.attributes
        }

        changes = []

        if strategy == ReversalStrategy.SNAPSHOT:
            for attribute_name, original_value in record.snapshots.items():
                attribute = require_attribute(
                    character.attributes,
                    attribute_name
                )

                current_value = staged_values[attribute_name]
                staged_values[attribute_name] = original_value

                changes.append(
                    f"{attribute_name}: {current_value} -> {original_value}"
                )

        elif strategy == ReversalStrategy.REVERSE_EFFECTS:
            inverse_operations = {
                EffectOperation.ADD: EffectOperation.SUBTRACT,
                EffectOperation.SUBTRACT: EffectOperation.ADD
            }

            # Reverse effects in the opposite order of execution.
            for effect in reversed(record.effects):
                attribute = require_attribute(
                    character.attributes,
                    effect.attribute
                )

                inverse_effect = Effect(
                    subject="self",
                    attribute=effect.attribute,
                    operation=inverse_operations[effect.operation],
                    value=effect.value,
                    unit=effect.unit
                )

                previous_value = staged_values[effect.attribute]

                new_value = calculate_effect_value(
                    attribute,
                    inverse_effect,
                    previous_value
                )

                staged_values[effect.attribute] = new_value

                changes.append(
                    f"{effect.attribute}: {previous_value} -> {new_value}"
                )

        else:
            raise EvaluationError(
                f"Unsupported reversal strategy: {strategy}"
            )

        # Commit the reversal only after all operations succeed.
        for attribute in character.attributes:
            attribute.value = staged_values[attribute.name]

        del self.active_transformations[character.id]

        return TransformationResult(
            success=True,
            transformation_name=transformation.name,
            changes=changes,
            reason="Transformation reverted successfully."
        )
