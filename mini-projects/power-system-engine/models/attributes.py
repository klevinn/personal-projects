
from dataclasses import dataclass
from enum import Enum
import math


class AttributeCategory(Enum):
    COMBAT = "combat"
    PHYSICAL = "physical"
    RESOURCE = "resource"


@dataclass
class Attribute:
    name: str
    value: float
    category: AttributeCategory
    unit: str | None = None

    def __setattr__(self, key, new_value):
        fields = {"name", "value", "category", "unit"}

        if key not in fields:
            object.__setattr__(self, key, new_value)
            return

        # Validate only after all fields have been assigned
        # to this instance, not merely exposed as class defaults.
        if all(
            field == key or field in self.__dict__
            for field in fields
        ):
            state = {
                field: (
                    new_value if field == key else self.__dict__[field]
                )
                for field in fields
            }

            self._validate_state(**state)

        object.__setattr__(self, key, new_value)

    @staticmethod
    def _validate_state(name, value, category, unit):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Attribute name cannot be empty.")

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
        ):
            raise ValueError(
                f"{name} must have a finite numerical value."
            )

        if not isinstance(category, AttributeCategory):
            raise ValueError("Invalid attribute category.")

        if category == AttributeCategory.COMBAT:
            if not 0 <= value <= 100:
                raise ValueError(
                    f"{name} must be between 0 and 100."
                )

            if unit is not None:
                raise ValueError(
                    "Combat attributes cannot have custom units."
                )
        elif not isinstance(unit, str) or not unit.strip():
            raise ValueError(f"{name} requires a unit.")

    def __post_init__(self):
        self._validate_state(
            self.name,
            self.value,
            self.category,
            self.unit
        )


def get_attribute(attributes, name):
    """Find an attribute by name."""
    for attribute in attributes:
        if attribute.name == name:
            return attribute
    return None


def require_attribute(attributes, name):
    """Find an attribute or raise an error if it does not exist."""
    attribute = get_attribute(attributes, name)

    if attribute is None:
        raise KeyError(f"Attribute not found: {name}")

    return attribute
