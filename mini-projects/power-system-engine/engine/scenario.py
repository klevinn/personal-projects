"""Sequential, constraint-aware scenario simulation with independent branches."""
from copy import deepcopy
from dataclasses import dataclass
from models.scenario import ScenarioPlan
from models.constraints import WorldConstraint
from models.rules import Comparison
from engine.evaluator import execute_rule, EvaluationError


@dataclass(frozen=True)
class StateSnapshot:
    step_id: str
    values: tuple[tuple[str, str, float], ...]


@dataclass(frozen=True)
class ScenarioStepResult:
    step_id: str
    rule_name: str
    activated: bool
    accepted: bool
    reason: str
    changes: tuple[str, ...] = ()


@dataclass(frozen=True)
class ScenarioBranchResult:
    branch_id: str
    branch_name: str
    steps: tuple[ScenarioStepResult, ...]
    snapshots: tuple[StateSnapshot, ...]
    final_state: tuple[tuple[str, str, float], ...]
    valid: bool
    stopped: bool


@dataclass(frozen=True)
class ScenarioReport:
    scenario_id: str
    scenario_name: str
    branches: tuple[ScenarioBranchResult, ...]
    limitations: tuple[str, ...] = (
        "Branches are simulated independently from the same initial state.",
        "Rules execute sequentially; simultaneous effects are not modelled.",
        "Only explicitly declared rules and constraints affect the simulation.",
        "A branch is one possible authored path, not a prediction of inevitable events.",
    )

    def format_report(self):
        lines = [f"SCENARIO: {self.scenario_name}", "=" * 55]

        for branch in self.branches:
            status = "VALID" if branch.valid else "INVALID"
            lines.extend([
                f"\nBRANCH: {branch.branch_name} [{status}]",
                "-" * 40,
            ])

            for step in branch.steps:
                marker = "ACCEPTED" if step.accepted else "REJECTED"
                lines.append(f"{step.step_id}: {step.rule_name} [{marker}]")
                lines.append(f"  {step.reason}")
                lines.extend(f"  {change}" for change in step.changes)

            lines.append("Final state:")
            lines.extend(
                f"  {character}.{attribute} = {value}"
                for character, attribute, value in branch.final_state
            )

        lines.append("\nLIMITATIONS")
        lines.extend(f"- {item}" for item in self.limitations)
        return "\n".join(lines)


class ScenarioEngine:
    _COMPARE = {
        Comparison.EQUAL: lambda a, b: a == b,
        Comparison.NOT_EQUAL: lambda a, b: a != b,
        Comparison.GREATER: lambda a, b: a > b,
        Comparison.GREATER_EQUAL: lambda a, b: a >= b,
        Comparison.LESS: lambda a, b: a < b,
        Comparison.LESS_EQUAL: lambda a, b: a <= b,
    }

    @staticmethod
    def _state(characters):
        return tuple(sorted(
            (c.id, a.name, a.value)
            for c in characters
            for a in c.attributes
        ))

    @classmethod
    def _violations(cls, characters, constraints):
        by_id = {c.id: c for c in characters}
        errors = []

        for constraint in constraints:
            character = by_id.get(constraint.character_id)

            if character is None:
                errors.append(
                    f"Constraint references missing character '{constraint.character_id}'."
                )
                continue

            attrs = {a.name: a for a in character.attributes}
            attribute = attrs.get(constraint.attribute)

            if attribute is None:
                errors.append(
                    f"Constraint references missing attribute '{constraint.attribute}'."
                )
                continue

            if constraint.unit is not None and attribute.unit != constraint.unit:
                errors.append(f"Unit mismatch for {character.name}.{attribute.name}.")
                continue

            if constraint.other_attribute is not None:
                other = attrs.get(constraint.other_attribute)

                if other is None:
                    errors.append(
                        f"Constraint references missing attribute '{constraint.other_attribute}'."
                    )
                    continue

                if attribute.unit != other.unit or attribute.category != other.category:
                    errors.append(
                        f"Incompatible attributes in constraint for {character.name}."
                    )
                    continue

                expected = other.value
            else:
                expected = constraint.value

            if not cls._COMPARE[constraint.operator](attribute.value, expected):
                errors.append(
                    constraint.description
                    or f"Constraint violated: {character.name}.{attribute.name} "
                       f"{constraint.operator.value} {expected}."
                )

        return errors

    def simulate(self, plan: ScenarioPlan, characters, constraints=(), stop_on_failure=True):
        if not isinstance(plan, ScenarioPlan):
            raise TypeError("plan must be a ScenarioPlan.")

        if any(not isinstance(item, WorldConstraint) for item in constraints):
            raise TypeError("constraints must contain WorldConstraint objects.")

        initial = deepcopy(list(characters))
        known_ids = {c.id for c in initial}

        if len(known_ids) != len(initial):
            raise ValueError("Character IDs must be unique for scenario simulation.")

        reports = []

        for branch in plan.branches:
            state = deepcopy(initial)
            lookup = {c.id: c for c in state}
            step_results = []
            snapshots = []
            valid = True
            stopped = False

            for step in branch.steps:
                actor = lookup.get(step.actor_id)
                target = lookup.get(step.target_id) if step.target_id else None

                if actor is None or (step.target_id and target is None):
                    reason = "Step references an unknown actor or target."
                    step_results.append(ScenarioStepResult(
                        step.id, step.rule.name, False, False, reason
                    ))
                    valid = False

                    if stop_on_failure:
                        stopped = True
                        break

                    continue

                before = deepcopy(state)

                try:
                    execution = execute_rule(step.rule, actor, target)

                    if not execution.activated:
                        step_results.append(ScenarioStepResult(
                            step.id,
                            step.rule.name,
                            False,
                            True,
                            execution.reason,
                        ))
                        snapshots.append(StateSnapshot(step.id, self._state(state)))
                        continue

                    violations = self._violations(state, constraints)

                    if violations:
                        state = before
                        lookup = {c.id: c for c in state}
                        reason = (
                            "Constraint violation; step rolled back: "
                            + "; ".join(violations)
                        )
                        step_results.append(ScenarioStepResult(
                            step.id,
                            step.rule.name,
                            True,
                            False,
                            reason,
                            tuple(execution.changes),
                        ))
                        valid = False

                        if stop_on_failure:
                            stopped = True
                            break
                    else:
                        step_results.append(ScenarioStepResult(
                            step.id,
                            step.rule.name,
                            True,
                            True,
                            "Rule executed and constraints remained satisfied.",
                            tuple(execution.changes),
                        ))
                        snapshots.append(StateSnapshot(step.id, self._state(state)))

                except (EvaluationError, KeyError, ValueError) as error:
                    state = before
                    lookup = {c.id: c for c in state}
                    step_results.append(ScenarioStepResult(
                        step.id,
                        step.rule.name,
                        False,
                        False,
                        f"Execution error; state rolled back: {error}",
                    ))
                    valid = False

                    if stop_on_failure:
                        stopped = True
                        break

            reports.append(ScenarioBranchResult(
                branch.id,
                branch.name,
                tuple(step_results),
                tuple(snapshots),
                self._state(state),
                valid,
                stopped,
            ))

        return ScenarioReport(plan.id, plan.name, tuple(reports))