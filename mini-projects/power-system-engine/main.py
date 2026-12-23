
"""Terminal entry point for the fictional power system engine."""

from copy import deepcopy
from itertools import combinations

import argparse
from pathlib import Path

from data.world_loader import load_world
from engine.analysis import ConsistencyAnalyzer
from engine.evaluator import execute_rule, EvaluationError
from engine.inference import InferenceEngine
from engine.matchup import MatchupAnalyzer
from engine.reasoning import ReasoningTrace
from engine.reporting import SystemReportBuilder
from engine.scenario import ScenarioEngine
from engine.transformations import TransformationEngine
from models.scenario import ScenarioStep, ScenarioBranch, ScenarioPlan


def validate_world(characters, rules, inference_rules=()):
    """Check uniqueness of world-level identifiers."""
    errors = []
    character_ids = [item.id for item in characters]
    ability_ids = [
        ability.id for character in characters for ability in character.abilities
    ]
    rule_ids = [item.id for item in rules]
    inference_ids = [item.id for item in inference_rules]

    for label, values in (
        ("character", character_ids),
        ("ability", ability_ids),
        ("world rule", rule_ids),
        ("inference rule", inference_ids),
    ):
        if len(values) != len(set(values)):
            errors.append(f"Duplicate {label} IDs detected.")

    return errors


def display_world(characters, rules, inference_rules, facts):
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

        print("Abilities:")

        for ability in character.abilities:
            print(f"  - {ability.name}")

            for attribute in ability.attributes:
                unit = f" {attribute.unit}" if attribute.unit else ""
                print(f"      {attribute.name}: {attribute.value}{unit}")

        print("Transformations:")

        for transformation in character.transformations:
            print(
                f"  - {transformation.name} "
                f"(energy cost: {transformation.energy_cost})"
            )

    print("\nWORLD SUMMARY")
    print(f"Characters: {len(characters)}")
    print(f"World rules: {len(rules)}")
    print(f"Inference rules: {len(inference_rules)}")
    print(f"Initial facts: {len(facts)}")

    errors = validate_world(characters, rules, inference_rules)

    if errors:
        for error in errors:
            print(f"[ERROR] {error}")
    else:
        print("[SUCCESS] World identifiers are unique.")

    return not errors


def run_transformation_demo(character):
    if not character.transformations:
        return

    engine = TransformationEngine()
    transformation = character.transformations[0]

    print("\nTRANSFORMATION DEMONSTRATION")
    print("=" * 55)

    try:
        result = engine.activate(character, transformation)
        print(
            f"[{'SUCCESS' if result.success else 'NOT ACTIVATED'}] "
            f"{result.transformation_name}"
        )
        print(f"  {result.reason}")

        for change in result.changes:
            print(f"  {change}")

        if result.success:
            reverted = engine.revert(character)
            print(
                f"Reversal: {'SUCCESS' if reverted.success else 'FAILED'}"
            )
            print(f"  {reverted.reason}")

    except EvaluationError as error:
        print(f"[ERROR] {error}")


def run_world_rules(characters, rules):
    print("\nWORLD RULE EXECUTION")
    print("=" * 55)

    for rule in rules:
        print(f"\nRULE: {rule.name}")

        for character in characters:
            try:
                result = execute_rule(rule, character)
                status = "ACTIVATED" if result.activated else "NOT ACTIVATED"
                print(f"  [{status}] {character.name}: {result.reason}")

                for change in result.changes:
                    print(f"    {change}")

            except EvaluationError as error:
                print(f"  [ERROR] {character.name}: {error}")


def run_inference(facts, rules):
    print("\nLOGICAL INFERENCE")
    print("=" * 55)

    try:
        result = InferenceEngine().run(facts, rules)
    except (TypeError, ValueError) as error:
        print(f"[INFERENCE ERROR] {error}")
        return None

    print(f"Initial facts: {len(facts)}")
    print(f"Known facts: {len(result.facts)}")
    print(f"Derived facts: {len(result.derived_facts)}")
    print(f"Derivations: {len(result.derivations)}")
    print(f"Iterations: {result.iterations}")

    if result.derived_facts:
        trace = ReasoningTrace(result)
        used_as_premises = {
            premise
            for derivation in result.derivations
            for premise in derivation.premises
        }

        conclusions = [
            fact for fact in result.derived_facts
            if fact not in used_as_premises
        ] or list(result.derived_facts)

        for fact in conclusions:
            print(trace.format_report(fact))
    else:
        print("No new conclusions were derived.")

    return result


def run_consistency_analysis(
    characters,
    rules,
    facts,
    inference_rules,
    inference_result,
    constraints,
):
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

    print(f"Errors: {len(report.errors)}")
    print(f"Warnings: {len(report.warnings)}")
    print(f"Informational findings: {len(report.info)}")

    for issue in report.issues:
        print(f"\n[{issue.severity.value.upper()}] {issue.title} ({issue.code})")
        print(f"  {issue.description}")

        for evidence in issue.evidence:
            print(f"  Evidence: {evidence}")

        if issue.recommendation:
            print(f"  Recommendation: {issue.recommendation}")

    return report


def run_matchup_analysis(characters, facts=(), inference_result=None):
    print("\nMATCHUP ANALYSIS")
    print("=" * 55)

    analyzer = MatchupAnalyzer()
    reports = []

    for first, second in combinations(characters, 2):
        report = analyzer.analyze(
            first,
            second,
            facts=facts,
            inference_result=inference_result,
        )
        print(report.format_report())
        reports.append(report)

    return tuple(reports)


def run_scenario_demo(characters, rules, constraints):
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


def run_consolidated_report(
    characters,
    rules,
    inference_result=None,
    consistency_report=None,
    matchup_reports=(),
    scenario_report=None,
):
    report = SystemReportBuilder().build(
        characters=characters,
        rules=rules,
        inference_result=inference_result,
        consistency_report=consistency_report,
        matchup_reports=matchup_reports,
        scenario_report=scenario_report,
    )

    print("\n" + report.format_report())
    return report


def main(world_path=None):
    """Run every subsystem using an isolated, JSON-loaded world."""

    if world_path is None:
        world_path = Path(__file__).parent / "data" / "example_world.json"

    world = load_world(world_path)
    characters = deepcopy(world.characters)
    rules = world.rules
    facts = world.facts
    inference_rules = world.inference_rules
    constraints = world.constraints

    print(f"Loaded world: {world.name}")

    if not display_world(
        characters,
        rules,
        inference_rules,
        facts,
    ):
        print("Execution stopped because world validation failed.")
        return None

    # Transformation demonstration operates on a disposable character.
    if characters:
        transformation_character = deepcopy(characters[0])
        run_transformation_demo(transformation_character)

    # World rules intentionally modify the working world.
    run_world_rules(characters, rules)

    inference_result = run_inference(
        facts,
        inference_rules,
    )

    consistency_report = None
    matchup_reports = ()
    scenario_report = None

    if inference_result is not None:
        consistency_report = run_consistency_analysis(
            characters,
            rules,
            facts,
            inference_rules,
            inference_result,
            constraints,
        )

        matchup_reports = run_matchup_analysis(
            characters,
            facts,
            inference_result,
        )

        # ScenarioEngine independently copies the starting state
        # for every branch.
        scenario_report = run_scenario_demo(
            characters,
            rules,
            constraints,
        )

    system_report = run_consolidated_report(
        characters,
        rules,
        inference_result,
        consistency_report,
        matchup_reports,
        scenario_report,
    )

    print("\nEXECUTION COMPLETE")
    return system_report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run the fictional power system engine with a JSON world."
    )
    parser.add_argument(
        "--world",
        default=str(Path(__file__).parent / "data" / "example_world.json"),
        help="Path to a JSON world file (defaults to data/example_world.json).",
    )
    arguments = parser.parse_args()

    try:
        main(arguments.world)
    except (FileNotFoundError, ValueError) as error:
        parser.error(str(error))
