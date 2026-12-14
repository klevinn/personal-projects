
from dataclasses import dataclass, field
from models.attributes import Attribute
from models.ability import Ability
from models.rules import Transformation


@dataclass
class Character:
    id: str
    name: str
    attributes: list[Attribute] = field(default_factory=list)
    abilities: list[Ability] = field(default_factory=list)
    transformations: list[Transformation] = field(default_factory=list)

    def __post_init__(self):
        if not self.id.strip() or not self.name.strip():
            raise ValueError("Character ID and name cannot be empty.")

        names = [attribute.name for attribute in self.attributes]
        if len(names) != len(set(names)):
            raise ValueError(
                f"Duplicate attributes for character: {self.name}"
            )

        ability_ids = [ability.id for ability in self.abilities]
        if len(ability_ids) != len(set(ability_ids)):
            raise ValueError(
                f"Duplicate ability IDs for character: {self.name}"
            )
