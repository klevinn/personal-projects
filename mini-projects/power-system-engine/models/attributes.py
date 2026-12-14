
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

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("Attribute name cannot be empty.")

        if not math.isfinite(self.value):
            raise ValueError(f"{self.name} must have a finite value.")

        if self.category == AttributeCategory.COMBAT:
            if not 0 <= self.value <= 100:
                raise ValueError(
                    f"{self.name} must be between 0 and 100."
                )
            if self.unit is not None:
                raise ValueError(
                    "Combat attributes cannot have custom units."
                )
        elif not self.unit:
            raise ValueError(f"{self.name} requires a unit.")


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
