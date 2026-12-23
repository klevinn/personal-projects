import unittest
from models.attributes import Attribute, AttributeCategory
from models.character import Character
from models.rules import Rule, Condition, Effect, Comparison, EffectOperation
from models.constraints import WorldConstraint
from models.scenario import ScenarioStep, ScenarioBranch, ScenarioPlan
from engine.scenario import ScenarioEngine


class ScenarioEngineTests(unittest.TestCase):
    def setUp(self):
        self.character = Character("c1", "Test", [
            Attribute("power", 50, AttributeCategory.COMBAT),
            Attribute("energy", 80, AttributeCategory.RESOURCE, "energy"),
            Attribute("capacity", 100, AttributeCategory.RESOURCE, "energy"),
        ])

        self.boost = Rule("boost", "Boost", [
            Condition("self", "energy", Comparison.GREATER_EQUAL, 10, "energy"),
            Condition("self", "power", Comparison.LESS, 90),
        ], [
            Effect("self", "power", EffectOperation.ADD, 10)
        ])

    def plan(self, branches):
        return ScenarioPlan("s", "Test scenario", tuple(branches))

    def test_branch_copies_steps_into_immutable_tuple(self):
        steps = [ScenarioStep("1", "c1", self.boost)]
        branch = ScenarioBranch("b", "Mutable input", steps)

        steps.clear()

        self.assertEqual(len(branch.steps), 1)
        self.assertIsInstance(branch.steps, tuple)

    def test_plan_copies_branches_into_immutable_tuple(self):
        branches = [ScenarioBranch("b", "Branch", ())]
        plan = ScenarioPlan("s", "Scenario", branches)

        branches.clear()

        self.assertEqual(len(plan.branches), 1)
        self.assertIsInstance(plan.branches, tuple)

    def test_branch_rejects_non_step_items(self):
        with self.assertRaises(TypeError):
            ScenarioBranch("b", "Invalid", ("not a step",))

    def test_plan_rejects_non_branch_items(self):
        with self.assertRaises(TypeError):
            ScenarioPlan("s", "Invalid", ("not a branch",))

    def test_step_rejects_non_string_identifier(self):
        with self.assertRaises(ValueError):
            ScenarioStep(1, "c1", self.boost)

    def test_multi_condition_rule_runs_only_when_all_conditions_hold(self):
        plan = self.plan([
            ScenarioBranch("b", "Both", (
                ScenarioStep("1", "c1", self.boost),
            ))
        ])
        result = ScenarioEngine().simulate(plan, [self.character])
        self.assertTrue(result.branches[0].valid)

        power = next(
            v for cid, name, v in result.branches[0].final_state
            if name == "power"
        )
        self.assertEqual(power, 60)

    def test_sequential_steps_use_updated_state(self):
        plan = self.plan([
            ScenarioBranch("b", "Chain", (
                ScenarioStep("1", "c1", self.boost),
                ScenarioStep("2", "c1", self.boost),
            ))
        ])
        result = ScenarioEngine().simulate(plan, [self.character])
        branch = result.branches[0]

        self.assertEqual([s.accepted for s in branch.steps], [True, True])

        power = next(
            v for cid, name, v in branch.final_state
            if name == "power"
        )
        self.assertEqual(power, 70)
        self.assertEqual(len(branch.snapshots), 2)

    def test_branches_are_independent(self):
        plan = self.plan([
            ScenarioBranch("a", "One", (
                ScenarioStep("1", "c1", self.boost),
            )),
            ScenarioBranch("b", "Two", (
                ScenarioStep("1", "c1", self.boost),
                ScenarioStep("2", "c1", self.boost),
            )),
        ])

        result = ScenarioEngine().simulate(plan, [self.character])

        values = [
            next(v for cid, name, v in branch.final_state if name == "power")
            for branch in result.branches
        ]

        self.assertEqual(values, [60, 70])
        self.assertEqual(self.character.attributes[0].value, 50)

    def test_constraint_violation_rolls_back_step(self):
        rule = Rule(
            "bad",
            "Over capacity",
            effects=[
                Effect("self", "energy", EffectOperation.ADD, 30, "energy")
            ],
        )

        constraint = WorldConstraint(
            "c1",
            "energy",
            Comparison.LESS_EQUAL,
            other_attribute="capacity",
        )

        plan = self.plan([
            ScenarioBranch("b", "Invalid", (
                ScenarioStep("1", "c1", rule),
            ))
        ])

        branch = ScenarioEngine().simulate(
            plan, [self.character], [constraint]
        ).branches[0]

        self.assertFalse(branch.valid)
        self.assertFalse(branch.steps[0].accepted)

        energy = next(
            v for cid, name, v in branch.final_state
            if name == "energy"
        )
        self.assertEqual(energy, 80)

    def test_unknown_character_is_rejected(self):
        plan = self.plan([
            ScenarioBranch("b", "Missing", (
                ScenarioStep("1", "missing", self.boost),
            ))
        ])

        branch = ScenarioEngine().simulate(
            plan, [self.character]
        ).branches[0]

        self.assertFalse(branch.valid)
        self.assertTrue(branch.stopped)

    def test_non_activated_rule_does_not_fail_branch(self):
        rule = Rule(
            "no",
            "No activation",
            [
                Condition("self", "energy", Comparison.LESS, 1, "energy")
            ],
            [],
        )

        plan = self.plan([
            ScenarioBranch("b", "No-op", (
                ScenarioStep("1", "c1", rule),
            ))
        ])

        branch = ScenarioEngine().simulate(
            plan, [self.character]
        ).branches[0]

        self.assertTrue(branch.valid)
        self.assertFalse(branch.steps[0].activated)

    def test_report_mentions_limitations(self):
        plan = self.plan([
            ScenarioBranch("b", "Empty", ())
        ])

        report = ScenarioEngine().simulate(plan, [self.character])
        self.assertIn("not a prediction", report.format_report())


if __name__ == "__main__":
    unittest.main()