
"""Load declarative fictional worlds from JSON files.

World files contain data only. They cannot import or execute Python code.
"""

from dataclasses import dataclass
import json
import math
from pathlib import Path

from models.attributes import Attribute, AttributeCategory
from models.ability import Ability
from models.character import Character
from models.rules import (
    Comparison,
    Condition,
    Effect,
    EffectOperation,
    ReversalStrategy,
    Rule,
    Transformation,
)
from models.facts import Fact, FactPattern, FactTemplate, TruthValue
from models.inference import InferenceRule
from models.constraints import WorldConstraint


@dataclass(frozen=True)
class LoadedWorld:
    name: str
    characters: tuple[Character, ...]
    rules: tuple[Rule, ...]
    facts: tuple[Fact, ...]
    inference_rules: tuple[InferenceRule, ...]
    constraints: tuple[WorldConstraint, ...]


def _object(value, path, required=(), optional=()):
    if not isinstance(value, dict):
        raise ValueError(f"{path} must be an object.")
    missing = set(required) - value.keys()
    unknown = value.keys() - set(required) - set(optional)
    if missing:
        raise ValueError(f"{path} is missing fields: {', '.join(sorted(missing))}.")
    if unknown:
        raise ValueError(f"{path} contains unknown fields: {', '.join(sorted(unknown))}.")
    return value


def _list(value, path):
    if not isinstance(value, list):
        raise ValueError(f"{path} must be an array.")
    return value


def _string(value, path, allow_empty=False):
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ValueError(f"{path} must be a {'string' if allow_empty else 'non-empty string'}.")
    return value


def _number(value, path):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise ValueError(f"{path} must be a finite number.")
    return value


def _description(value, path):
    return _string(value, path, allow_empty=True)


def _integer(value, path):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{path} must be an integer.")
    return value


def _enum(enum_type, value, path):
    try:
        return enum_type(value)
    except (TypeError, ValueError):
        allowed = ", ".join(item.value for item in enum_type)
        raise ValueError(f"{path} must be one of: {allowed}.") from None


def _attribute(data, path):
    data = _object(data, path, ("name", "value", "category"), ("unit",))
    return Attribute(
        name=_string(data["name"], f"{path}.name"),
        value=data["value"],
        category=_enum(AttributeCategory, data["category"], f"{path}.category"),
        unit=data.get("unit"),
    )


def _condition(data, path):
    data = _object(data, path, ("subject", "attribute", "operator", "value"), ("unit",))
    return Condition(
        subject=data["subject"],
        attribute=_string(data["attribute"], f"{path}.attribute"),
        operator=_enum(Comparison, data["operator"], f"{path}.operator"),
        value=_number(data["value"], f"{path}.value"),
        unit=data.get("unit"),
    )


def _effect(data, path):
    data = _object(data, path, ("subject", "attribute", "operation", "value"), ("unit",))
    return Effect(
        subject=data["subject"],
        attribute=_string(data["attribute"], f"{path}.attribute"),
        operation=_enum(EffectOperation, data["operation"], f"{path}.operation"),
        value=_number(data["value"], f"{path}.value"),
        unit=data.get("unit"),
    )


def _transformation(data, path):
    data = _object(
        data, path,
        ("id", "name"),
        ("activation_conditions", "effects", "energy_cost", "reversible", "energy_attribute"),
    )
    reversible = data.get("reversible", "snapshot")
    return Transformation(
        id=_string(data["id"], f"{path}.id"),
        name=_string(data["name"], f"{path}.name"),
        activation_conditions=[
            _condition(item, f"{path}.activation_conditions[{i}]")
            for i, item in enumerate(_list(data.get("activation_conditions", []), f"{path}.activation_conditions"))
        ],
        effects=[
            _effect(item, f"{path}.effects[{i}]")
            for i, item in enumerate(_list(data.get("effects", []), f"{path}.effects"))
        ],
        energy_cost=_number(data.get("energy_cost", 0), f"{path}.energy_cost"),
        reversible=(
            None if reversible is None
            else _enum(ReversalStrategy, reversible, f"{path}.reversible")
        ),
        energy_attribute=_string(data.get("energy_attribute", "energy"), f"{path}.energy_attribute"),
    )


def _ability(data, path):
    data = _object(data, path, ("id", "name", "description"), ("attributes",))
    return Ability(
        id=_string(data["id"], f"{path}.id"),
        name=_string(data["name"], f"{path}.name"),
        description=_description(data["description"], f"{path}.description"),
        attributes=[
            _attribute(item, f"{path}.attributes[{i}]")
            for i, item in enumerate(_list(data.get("attributes", []), f"{path}.attributes"))
        ],
    )


def _character(data, path):
    data = _object(data, path, ("id", "name"), ("attributes", "abilities", "transformations"))
    return Character(
        id=_string(data["id"], f"{path}.id"),
        name=_string(data["name"], f"{path}.name"),
        attributes=[
            _attribute(item, f"{path}.attributes[{i}]")
            for i, item in enumerate(_list(data.get("attributes", []), f"{path}.attributes"))
        ],
        abilities=[
            _ability(item, f"{path}.abilities[{i}]")
            for i, item in enumerate(_list(data.get("abilities", []), f"{path}.abilities"))
        ],
        transformations=[
            _transformation(item, f"{path}.transformations[{i}]")
            for i, item in enumerate(_list(data.get("transformations", []), f"{path}.transformations"))
        ],
    )


def _rule(data, path):
    data = _object(data, path, ("id", "name"), ("conditions", "effects", "priority", "description"))
    return Rule(
        id=_string(data["id"], f"{path}.id"),
        name=_string(data["name"], f"{path}.name"),
        conditions=[
            _condition(item, f"{path}.conditions[{i}]")
            for i, item in enumerate(_list(data.get("conditions", []), f"{path}.conditions"))
        ],
        effects=[
            _effect(item, f"{path}.effects[{i}]")
            for i, item in enumerate(_list(data.get("effects", []), f"{path}.effects"))
        ],
        priority=_integer(data.get("priority", 100), f"{path}.priority"),
        description=_description(data.get("description", ""), f"{path}.description"),
    )


def _fact(data, path):
    data = _object(data, path, ("predicate", "arguments"), ("truth_value",))
    return Fact(
        predicate=data["predicate"],
        arguments=data["arguments"],
        truth_value=_enum(TruthValue, data.get("truth_value", "true"), f"{path}.truth_value"),
    )


def _pattern(data, path):
    data = _object(data, path, ("predicate", "arguments"))
    return FactPattern(predicate=data["predicate"], arguments=data["arguments"])


def _template(data, path):
    data = _object(data, path, ("predicate", "arguments"))
    return FactTemplate(predicate=data["predicate"], arguments=data["arguments"])


def _inference_rule(data, path):
    data = _object(data, path, ("id", "name", "premises", "conclusion"), ("description",))
    return InferenceRule(
        id=_string(data["id"], f"{path}.id"),
        name=_string(data["name"], f"{path}.name"),
        description=_description(data.get("description", ""), f"{path}.description"),
        premises=[
            _pattern(item, f"{path}.premises[{i}]")
            for i, item in enumerate(_list(data["premises"], f"{path}.premises"))
        ],
        conclusion=_template(data["conclusion"], f"{path}.conclusion"),
    )


def _constraint(data, path):
    data = _object(
        data, path,
        ("character_id", "attribute", "operator"),
        ("value", "other_attribute", "unit", "description"),
    )
    return WorldConstraint(
        character_id=data["character_id"],
        attribute=data["attribute"],
        operator=_enum(Comparison, data["operator"], f"{path}.operator"),
        value=(
            None if data.get("value") is None
            else _number(data["value"], f"{path}.value")
        ),
        other_attribute=data.get("other_attribute"),
        unit=data.get("unit"),
        description=_description(data.get("description", ""), f"{path}.description"),
    )


def load_world(path):
    """Read and validate a JSON world file, returning model instances."""
    world_path = Path(path)
    try:
        with world_path.open("r", encoding="utf-8") as file:
            raw = json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"World file not found: {world_path}") from None
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON in {world_path} at line {error.lineno}, column {error.colno}: {error.msg}"
        ) from None

    raw = _object(
        raw, "world",
        ("characters", "rules", "facts", "inference_rules", "constraints"),
        ("name",),
    )
    name = _string(raw.get("name", world_path.stem), "world.name")

    try:
        characters = tuple(
            _character(item, f"world.characters[{i}]")
            for i, item in enumerate(_list(raw["characters"], "world.characters"))
        )
        rules = tuple(
            _rule(item, f"world.rules[{i}]")
            for i, item in enumerate(_list(raw["rules"], "world.rules"))
        )
        facts = tuple(
            _fact(item, f"world.facts[{i}]")
            for i, item in enumerate(_list(raw["facts"], "world.facts"))
        )
        inference_rules = tuple(
            _inference_rule(item, f"world.inference_rules[{i}]")
            for i, item in enumerate(_list(raw["inference_rules"], "world.inference_rules"))
        )
        constraints = tuple(
            _constraint(item, f"world.constraints[{i}]")
            for i, item in enumerate(_list(raw["constraints"], "world.constraints"))
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Invalid world data: {error}") from error

    identifiers = {
        "character": [item.id for item in characters],
        "ability": [item.id for character in characters for item in character.abilities],
        "transformation": [item.id for character in characters for item in character.transformations],
        "world rule": [item.id for item in rules],
        "inference rule": [item.id for item in inference_rules],
    }
    for label, values in identifiers.items():
        if len(values) != len(set(values)):
            raise ValueError(f"Invalid world data: duplicate {label} IDs detected.")

    character_ids = {character.id for character in characters}
    for index, constraint in enumerate(constraints):
        if constraint.character_id not in character_ids:
            raise ValueError(
                f"Invalid world data: world.constraints[{index}] references "
                f"unknown character '{constraint.character_id}'."
            )

    return LoadedWorld(
        name=name,
        characters=characters,
        rules=rules,
        facts=facts,
        inference_rules=inference_rules,
        constraints=constraints,
    )
