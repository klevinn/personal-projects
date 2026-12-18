"""Explicit constraints that define valid fictional-world states."""

from dataclasses import dataclass
import math

from models.rules import Comparison


@dataclass(frozen=True)
class WorldConstraint:
    """A declared constraint on one character's attributes.

    Set exactly one of ``value`` or ``other_attribute``. The latter compares
    the named attribute against another attribute on the same character.
    """
    character_id: str
    attribute: str
    operator: Comparison
    value: float | None = None
    other_attribute: str | None = None
    unit: str | None = None
    description: str = ""

    def __post_init__(self):
        if not self.character_id.strip() or not self.attribute.strip():
            raise ValueError("Constraint character and attribute are required.")
        if not isinstance(self.operator, Comparison):
            raise ValueError("Constraint requires a valid comparison operator.")
        if (self.value is None) == (self.other_attribute is None):
            raise ValueError("Specify exactly one of value or other_attribute.")
        if self.value is not None and not math.isfinite(self.value):
            raise ValueError("Constraint values must be finite.")
        if self.other_attribute is not None and not self.other_attribute.strip():
            raise ValueError("Related attribute cannot be empty.")
