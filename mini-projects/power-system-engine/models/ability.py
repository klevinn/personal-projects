
from dataclasses import dataclass, field
from models.attributes import Attribute


@dataclass
class Ability:
    id: str
    name: str
    description: str
    attributes: list[Attribute] = field(default_factory=list)

    def __post_init__(self):
        if not self.id.strip() or not self.name.strip():
            raise ValueError("Ability ID and name cannot be empty.")

        names = [attribute.name for attribute in self.attributes]
        if len(names) != len(set(names)):
            raise ValueError(
                f"Duplicate attributes in ability: {self.name}"
            )
