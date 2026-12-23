"""Data models for explicit, branch-based scenario simulations."""

from dataclasses import dataclass, field

from models.rules import Rule


def _require_non_empty_string(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string.")


@dataclass(frozen=True)
class ScenarioStep:
    id: str
    actor_id: str
    rule: Rule
    target_id: str | None = None
    description: str = ""

    def __post_init__(self):
        _require_non_empty_string(self.id, "Scenario step ID")
        _require_non_empty_string(self.actor_id, "Scenario actor ID")

        if self.target_id is not None:
            _require_non_empty_string(self.target_id, "Scenario target ID")

        if not isinstance(self.rule, Rule):
            raise TypeError("Scenario step rule must be a Rule.")

        if not isinstance(self.description, str):
            raise TypeError("Scenario step description must be a string.")


@dataclass(frozen=True)
class ScenarioBranch:
    id: str
    name: str
    steps: tuple[ScenarioStep, ...] = field(default_factory=tuple)

    def __post_init__(self):
        _require_non_empty_string(self.id, "Scenario branch ID")
        _require_non_empty_string(self.name, "Scenario branch name")

        steps = tuple(self.steps)

        if not all(isinstance(step, ScenarioStep) for step in steps):
            raise TypeError("Scenario branch steps must be ScenarioStep objects.")

        if len({step.id for step in steps}) != len(steps):
            raise ValueError("Scenario step IDs must be unique within a branch.")

        object.__setattr__(self, "steps", steps)


@dataclass(frozen=True)
class ScenarioPlan:
    id: str
    name: str
    branches: tuple[ScenarioBranch, ...]

    def __post_init__(self):
        _require_non_empty_string(self.id, "Scenario ID")
        _require_non_empty_string(self.name, "Scenario name")

        branches = tuple(self.branches)

        if not branches:
            raise ValueError("A scenario requires at least one branch.")

        if not all(
            isinstance(branch, ScenarioBranch) for branch in branches
        ):
            raise TypeError(
                "Scenario plan branches must be ScenarioBranch objects."
            )

        if len({branch.id for branch in branches}) != len(branches):
            raise ValueError("Scenario branch IDs must be unique.")

        object.__setattr__(self, "branches", branches)