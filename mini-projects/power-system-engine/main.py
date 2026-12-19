from itertools import combinations

from data.example_world import (
    WORLD_CHARACTERS,
    WORLD_RULES,
    WORLD_FACTS,
    WORLD_INFERENCE_RULES,
    WORLD_CONSTRAINTS,
)

from engine.evaluator import execute_rule, EvaluationError
from engine.transformations import TransformationEngine
from engine.inference import InferenceEngine
from engine.reasoning import ReasoningTrace
from engine.analysis import ConsistencyAnalyzer
from engine.matchup import MatchupAnalyzer
from models.scenario import ScenarioStep, ScenarioBranch, ScenarioPlan
from engine.scenario import ScenarioEngine


# ==========================================
# WORLD VALIDATION
# ==========================================

def validate_world(characters, rules, inference_rules=()):
    """Check world-level identifiers."""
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
        errors.append("Duplicate world rule IDs detected.")

    inference_ids = [rule.id for rule in inference_rules]
    if len(inference_ids) != len(set(inference_ids)):
        errors.append("Duplicate inference rule IDs detected.")

    return errors


# ==========================================
# DISPLAY HELPERS
# ==========================================

def get_value(character, attribute_name):
    """Retrieve an attribute value for display."""
    for attribute in character.attributes:
        if attribute.name == attribute_name:
            return attribute.value
    return None


def format_fact(fact):
    """Format a fact for terminal output."""
    arguments = ", ".join(fact.arguments)
    return f"{fact.predicate}({arguments})"


def display_world(characters, rules, inference_rules, facts):
    """Display the fictional world's current data."""
    print("=" * 55)
    print("          FICTIONAL POWER SYSTEM ENGINE")
    print("=" * 55)

    for character in characters:
        print(f"\nCHARACTER: {character.name}")
        print("-" * 35)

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

    print("\n" + "=" * 55)
    print(f"TOTAL CHARACTERS: {len(characters)}")
    print(f"TOTAL WORLD RULES: {len(rules)}")
    print(f"TOTAL INFERENCE RULES: {len(inference_rules)}")
    print(f"TOTAL INITIAL FACTS: {len(facts)}")

    errors = validate_world(characters, rules, inference_rules)
    print("\nWORLD VALIDATION:")

    if errors:
        for error in errors:
            print(f"  [ERROR] {error}")
    else:
        print("  [SUCCESS] No duplicate identifiers detected.")

    print("=" * 55)
    return not errors


# ==========================================
# TRANSFORMATION SYSTEM
# ==========================================

def display_transformation_result(result):
    """Display a transformation execution result."""
    status = "SUCCESS" if result.success else "NOT ACTIVATED"
    print(f"\n[{status}] {result.transformation_name}")
    print(f"  {result.reason}")

    for change in result.changes:
        print(f"  {change}")


def run_transformation_demo(character):
    """Demonstrate transformation activation and reversal."""
    if not character.transformations:
        return

    engine = TransformationEngine()
    transformation = character.transformations[0]

    print("\nTRANSFORMATION DEMONSTRATION")
    print("=" * 55)
    print(f"\nCharacter: {character.name}")
    print("Initial state:")
    print(f"  Power: {get_value(character, 'power')}")
    print(f"  Speed: {get_value(character, 'speed')}")
    print(f"  Energy: {get_value(character, 'energy')}")

    try:
        activation = engine.activate(character, transformation)
        display_transformation_result(activation)

        if not activation.success:
            return

        print("\nTransformed state:")
        print(f"  Power: {get_value(character, 'power')}")
        print(f"  Speed: {get_value(character, 'speed')}")
        print(f"  Energy: {get_value(character, 'energy')}")

        reversal = engine.revert(character)
        display_transformation_result(reversal)

        print("\nReverted state:")
        print(f"  Power: {get_value(character, 'power')}")
        print(f"  Speed: {get_value(character, 'speed')}")
        print(f"  Energy: {get_value(character, 'energy')}")

    except EvaluationError as error:
        print(f"\n[ERROR] {error}")

    print("\n" + "=" * 55)


# ==========================================
# WORLD RULE EVALUATION
# ==========================================

def run_world_rules(characters, rules):
    """Execute every global rule against every character."""
    print("\nWORLD RULE EXECUTION")
    print("=" * 55)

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

    print("\n" + "=" * 55)


# ==========================================
# LOGICAL INFERENCE SYSTEM
# ==========================================

def run_inference_demo(facts, rules):
    """Run forward chaining and display reasoning reports."""
    print("\nLOGICAL INFERENCE")
    print("=" * 55)
    print("\nINITIAL KNOWLEDGE:")

    for fact in facts:
        print(f"  {format_fact(fact)}")

    print("\nExecuting inference rules...")

    try:
        result = InferenceEngine().run(facts, rules)
    except (TypeError, ValueError) as error:
        print(f"\n[INFERENCE ERROR] {error}")
        return None

    print("\nINFERENCE SUMMARY")
    print("-" * 35)
    print(f"Initial facts: {len(facts)}")
    print(f"Total known facts: {len(result.facts)}")
    print(f"Newly derived facts: {len(result.derived_facts)}")
    print(f"Derivations recorded: {len(result.derivations)}")
    print(f"Inference iterations: {result.iterations}")
    print("\nDERIVED CONCLUSIONS:")

    if not result.derived_facts:
        print("  No new conclusions were derived.")
        return result

    for fact in result.derived_facts:
        print(f"  [DERIVED] {format_fact(fact)}")

    used_as_premises = {
        premise
        for derivation in result.derivations
        for premise in derivation.premises
    }

    terminal_conclusions = [
        fact for fact in result.derived_facts
        if fact not in used_as_premises
    ]

    if not terminal_conclusions:
        terminal_conclusions = list(result.derived_facts)

    print("\nREASONING REPORTS")
    print("=" * 55)

    trace = ReasoningTrace(result)

    for conclusion in terminal_conclusions:
        print(trace.format_report(conclusion))

    print("\n" + "=" * 55)
    return result


# ==========================================
# CONSISTENCY AND EXPLOIT ANALYSIS
# ==========================================

def run_consistency_analysis(
    characters, rules, facts, inference_rules, inference_result, constraints
):
    """Analyze the completed world and print evidence-backed findings."""
    print("\nCONSISTENCY AND EXPLOIT ANALYSIS")
    print("=" * 55)

    report = ConsistencyAnalyzer().analyze(
        characters=characters,
        rules=rules,
        facts=facts,
        inference_rules=inference_rules,
        inference_result=inference_result,
        constraints=constraints,
    )

    print("\nANALYSIS SUMMARY")
    print("-" * 35)
    print(f"Characters checked: {report.characters_checked}")
    print(f"Rules checked: {report.rules_checked}")
    print(f"Facts checked: {report.facts_checked}")
    print(f"Declared constraints checked: {report.constraints_checked}")
    print(f"Errors: {len(report.errors)}")
    print(f"Warnings: {len(report.warnings)}")
    print(f"Informational findings: {len(report.info)}")

    if not report.issues:
        print("\n[NO FINDINGS] No issues were detected by the current analysis checks.")
    else:
        print("\nANALYSIS FINDINGS")
        for issue in report.issues:
            severity = issue.severity.value.upper()
            print(f"\n[{severity}] {issue.title} ({issue.code})")
            print(f"  {issue.description}")

            for evidence in issue.evidence:
                print(f"  Evidence: {evidence}")

            if issue.recommendation:
                print(f"  Recommendation: {issue.recommendation}")

    if report.limitations:
        print("\nANALYSIS LIMITATIONS")
        for limitation in report.limitations:
            print(f"  - {limitation}")

    if report.is_consistent:
        print("\n[RESULT] No definite consistency errors were found.")
        if report.warnings:
            print("         Warnings still require human review.")
    else:
        print("\n[RESULT] Definite consistency errors were found.")

    print("\n" + "=" * 55)
    return report


# ==========================================
# MATCHUP ANALYSIS
# ==========================================

def run_matchup_analysis(characters, facts=(), inference_result=None):
    """Analyze every unique character pairing in the current world."""
    print("\nMATCHUP ANALYSIS")
    print("=" * 55)

    if len(characters) < 2:
        print("At least two characters are required for matchup analysis.")
        return []

    analyzer = MatchupAnalyzer()
    reports = []

    for character_a, character_b in combinations(characters, 2):
        report = analyzer.analyze(
            character_a,
            character_b,
            facts=facts,
            inference_result=inference_result,
        )

        print("\n" + report.format_report())
        reports.append(report)

    return reports


# ==========================================
# ADVANCED SCENARIO REASONING
# ==========================================

def run_scenario_demo(characters, rules, constraints):
    """Demonstrate sequential state changes and alternative branches."""
    print("\nADVANCED SCENARIO REASONING")
    print("=" * 55)

    if not characters or not rules:
        print("Scenario demonstration skipped: characters or rules are missing.")
        return None

    actor = characters[0]
    rule = rules[0]

    plan = ScenarioPlan(
        id="demo_scenario",
        name="Sequential Amplification Paths",
        branches=(
            ScenarioBranch(
                id="single",
                name="Single activation",
                steps=(
                    ScenarioStep("single_1", actor.id, rule),
                ),
            ),
            ScenarioBranch(
                id="chain",
                name="Repeated sequential activation",
                steps=(
                    ScenarioStep("chain_1", actor.id, rule),
                    ScenarioStep("chain_2", actor.id, rule),
                ),
            ),
        ),
    )

    report = ScenarioEngine().simulate(plan, characters, constraints)
    print(report.format_report())
    return report


# ==========================================
# MAIN EXECUTION
# ==========================================

def main():
    """Run the complete fictional power system demonstration."""
    valid_world = display_world(
        WORLD_CHARACTERS,
        WORLD_RULES,
        WORLD_INFERENCE_RULES,
        WORLD_FACTS,
    )

    if not valid_world:
        print("\nExecution stopped because world validation failed.")
        return

    # 1. Demonstrate transformations.
    run_transformation_demo(WORLD_CHARACTERS[0])

    # 2. Execute numerical world rules.
    run_world_rules(WORLD_CHARACTERS, WORLD_RULES)

    # 3. Execute logical inference.
    inference_result = run_inference_demo(
        WORLD_FACTS,
        WORLD_INFERENCE_RULES
    )

    # 4. Analyze consistency after inference.
    analysis_report = None

    if inference_result is not None:
        analysis_report = run_consistency_analysis(
            WORLD_CHARACTERS,
            WORLD_RULES,
            WORLD_FACTS,
            WORLD_INFERENCE_RULES,
            inference_result,
            WORLD_CONSTRAINTS,
        )

        # 5. Compare every pair using the completed inference result.
        run_matchup_analysis(
            WORLD_CHARACTERS,
            facts=WORLD_FACTS,
            inference_result=inference_result,
        )

        # 6. Explore sequential state changes and alternative paths.
        run_scenario_demo(
            WORLD_CHARACTERS,
            WORLD_RULES,
            WORLD_CONSTRAINTS,
        )

    print("\n" + "=" * 55)

    if inference_result is not None and analysis_report is not None:
        print("EXECUTION COMPLETE")
    else:
        print("EXECUTION COMPLETED WITH INFERENCE ERRORS")

    print("=" * 55)


if __name__ == "__main__":
    main()