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
        if (
            not isinstance(self.character_id, str)
            or not self.character_id.strip()
            or not isinstance(self.attribute, str)
            or not self.attribute.strip()
        ):
            raise ValueError(
                "Constraint character ID and attribute must be non-empty strings."
            )

        if not isinstance(self.operator, Comparison):
            raise ValueError("Constraint requires a valid comparison operator.")

        if (self.value is None) == (self.other_attribute is None):
            raise ValueError(
                "Specify exactly one of value or other_attribute."
            )

        if self.value is not None:
            if (
                isinstance(self.value, bool)
                or not isinstance(self.value, (int, float))
                or not math.isfinite(self.value)
            ):
                raise ValueError("Constraint values must be finite numbers.")

        if self.other_attribute is not None:
            if (
                not isinstance(self.other_attribute, str)
                or not self.other_attribute.strip()
            ):
                raise ValueError("Related attribute must be a non-empty string.")

        if self.unit is not None and (
            not isinstance(self.unit, str) or not self.unit.strip()
        ):
            raise ValueError("Constraint unit must be a non-empty string.")

        if not isinstance(self.description, str):
            raise TypeError("Constraint description must be a string.")