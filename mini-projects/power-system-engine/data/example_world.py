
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
from models.facts import Fact
from models.inference import InferenceRule
from models.facts import FactPattern, FactTemplate
from models.constraints import WorldConstraint


# ==========================================
# CHARACTERS
# ==========================================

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


# ==========================================
# WORLD RULES
# ==========================================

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


# ==========================================
# INITIAL WORLD FACTS
# ==========================================

# These are explicitly supplied facts.
# They are not automatically extracted from ability descriptions.

WORLD_FACTS = [
    Fact(
        "can_generate",
        ("Ignis", "fire")
    ),
    Fact(
        "can_create",
        ("Glacia", "ordinary_ice")
    ),
    Fact(
        "melts",
        ("fire", "ordinary_ice")
    )
]


# ==========================================
# INFERENCE RULES
# ==========================================

WORLD_INFERENCE_RULES = [
    InferenceRule(
        id="inference_001",
        name="Fire Against Ice",
        description=(
            "A character who generates fire has a potential "
            "elemental interaction advantage against a character "
            "who creates ordinary ice, when fire melts that ice."
        ),
        premises=(
            FactPattern(
                "can_generate",
                ("?attacker", "fire")
            ),
            FactPattern(
                "can_create",
                ("?defender", "ordinary_ice")
            ),
            FactPattern(
                "melts",
                ("fire", "ordinary_ice")
            )
        ),
        conclusion=FactTemplate(
            "elemental_counter",
            ("?attacker", "?defender", "fire", "ordinary_ice")
        )
    ),

    InferenceRule(
        id="inference_002",
        name="Recognise Elemental Interaction",
        description=(
            "An established elemental counter relationship "
            "indicates a potential matchup interaction advantage."
        ),
        premises=(
            FactPattern(
                "elemental_counter",
                ("?attacker", "?defender", "?element", "?material")
            ),
        ),
        conclusion=FactTemplate(
            "potential_interaction_advantage",
            ("?attacker", "?defender", "?element", "?material")
        )
    )
]


# ==========================================
# DECLARED WORLD CONSTRAINTS
# ==========================================

# These relationships are explicit world rules, not assumptions made by
# the analyzer. A character's current energy cannot exceed its capacity.
WORLD_CONSTRAINTS = [
    WorldConstraint(
        character_id=character.id,
        attribute="energy",
        operator=Comparison.LESS_EQUAL,
        other_attribute="energy_capacity",
        description=f"{character.name}'s current energy cannot exceed energy capacity."
    )
    for character in WORLD_CHARACTERS
]
