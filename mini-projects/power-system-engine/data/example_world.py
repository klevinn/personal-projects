
from models.attributes import Attribute, AttributeCategory
from models.ability import Ability
from models.character import Character
from models.rules import (
    Rule,
    Condition,
    Effect,
    Comparison,
    EffectOperation,
    Transformation,
    ReversalStrategy
)


ignis = Character(
    id="char_001",
    name="Ignis",
    attributes=[
        Attribute("power", 70, AttributeCategory.COMBAT),
        Attribute("speed", 60, AttributeCategory.COMBAT),
        Attribute("energy", 100, AttributeCategory.RESOURCE, "energy"),
        Attribute("energy_capacity", 100, AttributeCategory.RESOURCE, "energy")
    ],
    abilities=[
        Ability(
            id="ability_flame",
            name="Flame Manipulation",
            description="Manipulates and generates flames.",
            attributes=[
                Attribute("range", 20, AttributeCategory.PHYSICAL, "metres"),
                Attribute("energy_cost", 15, AttributeCategory.RESOURCE, "energy")
            ]
        ),
        Ability(
            id="ability_heat_resistance",
            name="Heat Resistance",
            description="Provides resistance against extreme temperatures."
        )
    ],
    transformations=[
        Transformation(
            id="transform_001",
            name="Awakened Form",
            activation_conditions=[
                Condition(
                    "self", "energy",
                    Comparison.GREATER_EQUAL, 25, "energy"
                )
            ],
            effects=[
                Effect(
                    "self", "power",
                    EffectOperation.ADD, 30
                ),
                Effect(
                    "self", "speed",
                    EffectOperation.ADD, 20
                )
            ],
            energy_cost=25,
            reversible=ReversalStrategy.SNAPSHOT
        )
    ]
)


glacia = Character(
    id="char_002",
    name="Glacia",
    attributes=[
        Attribute("power", 65, AttributeCategory.COMBAT),
        Attribute("durability", 85, AttributeCategory.COMBAT),
        Attribute("energy", 90, AttributeCategory.RESOURCE, "energy"),
        Attribute("energy_capacity", 90, AttributeCategory.RESOURCE, "energy")
    ],
    abilities=[
        Ability(
            id="ability_ice",
            name="Ice Manipulation",
            description="Creates and manipulates ice.",
            attributes=[
                Attribute("range", 15, AttributeCategory.PHYSICAL, "metres"),
                Attribute("energy_cost", 12, AttributeCategory.RESOURCE, "energy")
            ]
        ),
        Ability(
            id="ability_ice_armour",
            name="Ice Armour",
            description="Creates defensive ice armour.",
            attributes=[
                Attribute("durability", 85, AttributeCategory.COMBAT)
            ]
        )
    ]
)


volt = Character(
    id="char_003",
    name="Volt",
    attributes=[
        Attribute("power", 75, AttributeCategory.COMBAT),
        Attribute("speed", 90, AttributeCategory.COMBAT),
        Attribute("energy", 80, AttributeCategory.RESOURCE, "energy"),
        Attribute("energy_capacity", 80, AttributeCategory.RESOURCE, "energy")
    ],
    abilities=[
        Ability(
            id="ability_lightning",
            name="Lightning Manipulation",
            description="Generates and controls electrical energy.",
            attributes=[
                Attribute("range", 25, AttributeCategory.PHYSICAL, "metres"),
                Attribute("energy_cost", 18, AttributeCategory.RESOURCE, "energy")
            ]
        ),
        Ability(
            id="ability_speed",
            name="Speed Enhancement",
            description="Enhances movement speed."
        )
    ]
)


WORLD_CHARACTERS = [ignis, glacia, volt]


WORLD_RULES = [
    Rule(
        id="rule_001",
        name="High Energy Amplification",
        description="Characters with at least 50 energy gain 5 power.",
        conditions=[
            Condition(
                "self", "energy",
                Comparison.GREATER_EQUAL, 50, "energy"
            )
        ],
        effects=[
            Effect(
                "self", "power",
                EffectOperation.ADD, 5
            )
        ]
    )
]
