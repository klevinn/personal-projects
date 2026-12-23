
from dataclasses import dataclass, field

from models.attributes import Attribute
from models.ability import Ability
from models.rules import Transformation


class _ValidatedList(list):
    """A list that validates proposed changes before committing them."""

    def __init__(self, values, validator):
        self._validator = validator
        initial_values = list(values)
        self._validator(initial_values)
        super().__init__(initial_values)

    def _commit(self, values):
        self._validator(values)
        super().clear()
        super().extend(values)

    def append(self, value):
        self._commit([*self, value])

    def extend(self, values):
        self._commit([*self, *values])

    def insert(self, index, value):
        updated = list(self)
        updated.insert(index, value)
        self._commit(updated)

    def __setitem__(self, index, value):
        updated = list(self)
        updated[index] = value
        self._commit(updated)

    def __delitem__(self, index):
        updated = list(self)
        del updated[index]
        self._commit(updated)

    def pop(self, index=-1):
        updated = list(self)
        value = updated.pop(index)
        self._commit(updated)
        return value

    def remove(self, value):
        updated = list(self)
        updated.remove(value)
        self._commit(updated)

    def clear(self):
        self._commit([])

    def __iadd__(self, values):
        self.extend(values)
        return self

    def __imul__(self, count):
        updated = list(self) * count
        self._commit(updated)
        return self


def _validate_attributes(attributes):
    if any(not isinstance(item, Attribute) for item in attributes):
        raise ValueError("Character attributes must be Attribute objects.")

    names = [attribute.name for attribute in attributes]

    if len(names) != len(set(names)):
        raise ValueError("Character attributes must have unique names.")


def _validate_abilities(abilities):
    if any(not isinstance(item, Ability) for item in abilities):
        raise ValueError("Character abilities must be Ability objects.")

    ability_ids = [ability.id for ability in abilities]

    if any(
        not isinstance(ability_id, str) or not ability_id.strip()
        for ability_id in ability_ids
    ):
        raise ValueError("Ability IDs cannot be empty.")

    if len(ability_ids) != len(set(ability_ids)):
        raise ValueError("Character ability IDs must be unique.")


def _validate_transformations(transformations):
    if any(
        not isinstance(item, Transformation)
        for item in transformations
    ):
        raise ValueError(
            "Character transformations must be Transformation objects."
        )


_COLLECTION_VALIDATORS = {
    "attributes": _validate_attributes,
    "abilities": _validate_abilities,
    "transformations": _validate_transformations,
}


@dataclass
class Character:
    id: str
    name: str
    attributes: list[Attribute] = field(default_factory=list)
    abilities: list[Ability] = field(default_factory=list)
    transformations: list[Transformation] = field(default_factory=list)

    def __setattr__(self, key, value):
        if key in {"id", "name"}:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    "Character ID and name cannot be empty."
                )

            object.__setattr__(self, key, value)
            return

        validator = _COLLECTION_VALIDATORS.get(key)

        if validator is not None:
            validated_list = _ValidatedList(value, validator)
            object.__setattr__(self, key, validated_list)
            return

        object.__setattr__(self, key, value)

    def __post_init__(self):
        # Revalidate the complete initial state.
        if not self.id.strip() or not self.name.strip():
            raise ValueError(
                "Character ID and name cannot be empty."
            )

        _validate_attributes(self.attributes)
        _validate_abilities(self.abilities)
        _validate_transformations(self.transformations)
