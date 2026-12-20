import json
import unittest
from types import SimpleNamespace

from engine.reporting import SystemReportBuilder


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.issue = SimpleNamespace(
            severity=SimpleNamespace(value="warning"),
            title="Possible stacking",
            description="Two rules may stack.",
            evidence=("Rule A adds 5.", "Rule B adds 5."),
            recommendation="Check whether stacking is intended.",
        )

        self.consistency = SimpleNamespace(
            issues=(self.issue,),
            errors=(),
            warnings=(self.issue,),
            info=(),
            limitations=("Static analysis is not exhaustive.",),
        )

        self.inference = SimpleNamespace(
            facts=(1, 2, 3),
            derived_facts=(2, 3),
            derivations=(1, 2),
            iterations=2,
        )

        self.matchup = SimpleNamespace(
            character_a="A",
            character_b="B",
            interactions=(1,),
            unknowns=(
                SimpleNamespace(
                    topic="Range",
                    reason="Range is not modelled.",
                ),
            ),
            limitations=("No tactics are simulated.",),
        )

        self.scenario = SimpleNamespace(
            branches=(
                SimpleNamespace(
                    valid=True,
                    branch_name="Path A",
                    steps=(SimpleNamespace(accepted=True),),
                ),
                SimpleNamespace(
                    valid=False,
                    branch_name="Path B",
                    steps=(SimpleNamespace(accepted=False),),
                ),
            ),
            limitations=("Branches are independent.",),
        )

    def test_builds_consolidated_sections_and_metrics(self):
        report = SystemReportBuilder().build(
            characters=("A", "B"),
            rules=("r1",),
            inference_result=self.inference,
            consistency_report=self.consistency,
            matchup_reports=(self.matchup,),
            scenario_report=self.scenario,
        )

        self.assertEqual(report.status, "REVIEW RECOMMENDED")
        self.assertEqual(report.warning_count, 2)
        self.assertEqual(report.error_count, 0)
        self.assertEqual(len(report.sections), 4)
        self.assertIn("1 valid", report.sections[3][1])

    def test_preserves_evidence_and_recommendations(self):
        report = SystemReportBuilder().build(
            consistency_report=self.consistency
        )

        finding = report.findings[0]
        self.assertEqual(finding.evidence, self.issue.evidence)
        self.assertEqual(finding.recommendation, self.issue.recommendation)

    def test_matchup_unknowns_are_reported_as_information(self):
        report = SystemReportBuilder().build(
            matchup_reports=(self.matchup,)
        )

        self.assertEqual(report.findings[0].severity, "INFO")
        self.assertIn("Range", report.findings[0].title)

    def test_invalid_scenario_branch_creates_warning(self):
        report = SystemReportBuilder().build(
            scenario_report=self.scenario
        )

        self.assertEqual(report.warning_count, 1)
        self.assertIn("Path B", report.findings[0].section)

    def test_no_inputs_produce_clear_not_run_sections(self):
        report = SystemReportBuilder().build()

        self.assertEqual(report.status, "NO ERRORS OR WARNINGS")
        self.assertTrue(
            all("Not run" in summary for _, summary in report.sections)
        )

    def test_report_exports_json_serializable_data(self):
        report = SystemReportBuilder().build(
            consistency_report=self.consistency,
            inference_result=self.inference,
        )

        encoded = json.dumps(report.to_dict())
        self.assertIn("Possible stacking", encoded)

    def test_formatted_report_contains_status_and_limitations(self):
        report = SystemReportBuilder().build(
            consistency_report=self.consistency,
            matchup_reports=(self.matchup,),
            scenario_report=self.scenario,
        )

        output = report.format_report()
        self.assertIn(
            "OVERALL STATUS: REVIEW RECOMMENDED",
            output,
        )
        self.assertIn(
            "Static analysis is not exhaustive.",
            output,
        )
        self.assertIn("Recommendation:", output)


if __name__ == "__main__":
    unittest.main()