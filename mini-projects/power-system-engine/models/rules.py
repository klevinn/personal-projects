
from dataclasses import dataclass, field
from enum import Enum


class Comparison(Enum):
    EQUAL = "=="
    NOT_EQUAL = "!="
    GREATER = ">"
    GREATER_EQUAL = ">="
    LESS = "<"
    LESS_EQUAL = "<="


class EffectOperation(Enum):
    SET = "set"
    ADD = "add"
    SUBTRACT = "subtract"
    MULTIPLY = "multiply"


class ReversalStrategy(Enum):
    SNAPSHOT = "snapshot"
    REVERSE_EFFECTS = "reverse_effects"


@dataclass
class Condition:
    subject: str
    attribute: str
    operator: Comparison
    value: float
    unit: str | None = None

    def __post_init__(self):
        if self.subject not in {"self", "target"}:
            raise ValueError("Subject must be 'self' or 'target'.")


@dataclass
class Effect:
    subject: str
    attribute: str
    operation: EffectOperation
    value: float
    unit: str | None = None

    def __post_init__(self):
        if self.subject not in {"self", "target"}:
            raise ValueError("Subject must be 'self' or 'target'.")


@dataclass
class Rule:
    id: str
    name: str
    conditions: list[Condition] = field(default_factory=list)
    effects: list[Effect] = field(default_factory=list)
    priority: int = 100
    description: str = ""

    def __post_init__(self):
        if not self.id.strip() or not self.name.strip():
            raise ValueError("Rule ID and name cannot be empty.")


@dataclass
class Transformation:
    id: str
    name: str
    activation_conditions: list[Condition] = field(default_factory=list)
    effects: list[Effect] = field(default_factory=list)
    energy_cost: float = 0
    reversible: ReversalStrategy | None = ReversalStrategy.SNAPSHOT
    energy_attribute: str = "energy"

    def __post_init__(self):
        if not self.id.strip() or not self.name.strip():
            raise ValueError("Transformation ID and name cannot be empty.")

        if self.energy_cost < 0:
            raise ValueError("Energy cost cannot be negative.")

        if not self.energy_attribute.strip():
            raise ValueError("Energy attribute cannot be empty.")
