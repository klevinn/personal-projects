"""Data models for explicit, branch-based scenario simulations."""
from dataclasses import dataclass, field
from models.rules import Rule


@dataclass(frozen=True)
class ScenarioStep:
    id: str
    actor_id: str
    rule: Rule
    target_id: str | None = None
    description: str = ""

    def __post_init__(self):
        if not self.id.strip() or not self.actor_id.strip():
            raise ValueError("Scenario step ID and actor ID are required.")
        if not isinstance(self.rule, Rule):
            raise TypeError("Scenario step rule must be a Rule.")


@dataclass(frozen=True)
class ScenarioBranch:
    id: str
    name: str
    steps: tuple[ScenarioStep, ...] = field(default_factory=tuple)

    def __post_init__(self):
        if not self.id.strip() or not self.name.strip():
            raise ValueError("Scenario branch ID and name are required.")
        if len({step.id for step in self.steps}) != len(self.steps):
            raise ValueError("Scenario step IDs must be unique within a branch.")


@dataclass(frozen=True)
class ScenarioPlan:
    id: str
    name: str
    branches: tuple[ScenarioBranch, ...]

    def __post_init__(self):
        if not self.id.strip() or not self.name.strip():
            raise ValueError("Scenario ID and name are required.")
        if not self.branches:
            raise ValueError("A scenario requires at least one branch.")
        if len({branch.id for branch in self.branches}) != len(self.branches):
            raise ValueError("Scenario branch IDs must be unique.")