
from dataclasses import dataclass

from models.facts import FactPattern, FactTemplate


@dataclass(frozen=True)
class InferenceRule:
    """Defines how existing facts can produce a new fact."""
    id: str
    name: str
    premises: tuple[FactPattern, ...]
    conclusion: FactTemplate
    description: str = ""

    def __post_init__(self):
        object.__setattr__(self, "premises", tuple(self.premises))

        if not self.id.strip():
            raise ValueError("Inference rule ID cannot be empty")

        if not self.name.strip():
            raise ValueError("Inference rule name cannot be empty")

        if not self.premises:
            raise ValueError("Inference rule must have at least one premise")

        if not all(isinstance(p, FactPattern) for p in self.premises):
            raise ValueError("All premises must be FactPattern instances")

        if not isinstance(self.conclusion, FactTemplate):
            raise ValueError("Conclusion must be a FactTemplate")

        premise_variables = {
            argument[1:]
            for premise in self.premises
            for argument in premise.arguments
            if argument.startswith("?")
        }

        conclusion_variables = {
            argument[1:]
            for argument in self.conclusion.arguments
            if argument.startswith("?")
        }

        unbound_variables = conclusion_variables - premise_variables

        if unbound_variables:
            raise ValueError(
                f"Conclusion contains unbound variables: "
                f"{sorted(unbound_variables)}"
            )
