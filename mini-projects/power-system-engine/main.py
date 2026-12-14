
from data.example_world import WORLD_CHARACTERS, WORLD_RULES
from engine.evaluator import execute_rule, EvaluationError


def validate_world(characters, rules):
    """Check basic world-level identifiers."""
    errors = []

    character_ids = [character.id for character in characters]
    if len(character_ids) != len(set(character_ids)):
        errors.append("Duplicate character IDs detected.")

    ability_ids = [
        ability.id
        for character in characters
        for ability in character.abilities
    ]
    if len(ability_ids) != len(set(ability_ids)):
        errors.append("Duplicate ability IDs detected.")

    rule_ids = [rule.id for rule in rules]
    if len(rule_ids) != len(set(rule_ids)):
        errors.append("Duplicate rule IDs detected.")

    return errors


def display_world(characters, rules):
    """Display the fictional world's current data."""
    print("=" * 50)
    print("       FICTIONAL POWER SYSTEM ENGINE")
    print("=" * 50)

    for character in characters:
        print(f"\nCHARACTER: {character.name}")
        print("-" * 30)

        print("Attributes:")
        for attribute in character.attributes:
            unit = f" {attribute.unit}" if attribute.unit else ""
            print(f"  {attribute.name}: {attribute.value}{unit}")

        print("\nAbilities:")
        for ability in character.abilities:
            print(f"  - {ability.name}")
            for attribute in ability.attributes:
                unit = f" {attribute.unit}" if attribute.unit else ""
                print(f"      {attribute.name}: {attribute.value}{unit}")

        print("\nTransformations:")
        for transformation in character.transformations:
            print(f"  - {transformation.name}")
            print(f"      Energy cost: {transformation.energy_cost}")

    print("\n" + "=" * 50)
    print(f"TOTAL CHARACTERS: {len(characters)}")
    print(f"TOTAL RULES: {len(rules)}")

    errors = validate_world(characters, rules)

    print("\nWORLD VALIDATION:")
    if errors:
        for error in errors:
            print(f"  [ERROR] {error}")
    else:
        print("  [SUCCESS] No duplicate identifiers detected.")

    print("=" * 50)


def run_world_rules(characters, rules):
    """Execute every global rule against every character."""
    print("\nRULE EXECUTION")
    print("=" * 50)

    for rule in rules:
        print(f"\nRULE: {rule.name}")
        print(f"Description: {rule.description}")

        for character in characters:
            try:
                result = execute_rule(rule, character)

                if result.activated:
                    print(f"\n  [ACTIVATED] {character.name}")
                    for change in result.changes:
                        print(f"    {change}")
                else:
                    print(f"\n  [NOT ACTIVATED] {character.name}")
                    print(f"    {result.reason}")

            except EvaluationError as error:
                print(f"\n  [ERROR] {character.name}: {error}")

    print("\n" + "=" * 50)


if __name__ == "__main__":
    display_world(WORLD_CHARACTERS, WORLD_RULES)
    run_world_rules(WORLD_CHARACTERS, WORLD_RULES)
