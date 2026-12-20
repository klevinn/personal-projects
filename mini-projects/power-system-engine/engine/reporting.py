"""Consolidated, evidence-aware reporting for complete world analyses."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ReportMetric:
    name: str
    value: int | str | bool


@dataclass(frozen=True)
class ReportFinding:
    section: str
    severity: str
    title: str
    description: str
    evidence: tuple[str, ...] = ()
    recommendation: str = ""


@dataclass(frozen=True)
class SystemReport:
    """Immutable summary joining the engine's existing analysis results."""
    title: str
    metrics: tuple[ReportMetric, ...]
    findings: tuple[ReportFinding, ...]
    sections: tuple[tuple[str, str], ...]
    limitations: tuple[str, ...]

    @property
    def error_count(self):
        return sum(item.severity == "ERROR" for item in self.findings)

    @property
    def warning_count(self):
        return sum(item.severity == "WARNING" for item in self.findings)

    @property
    def status(self):
        if self.error_count:
            return "ISSUES FOUND"
        if self.warning_count:
            return "REVIEW RECOMMENDED"
        return "NO ERRORS OR WARNINGS"

    def to_dict(self):
        """Return JSON-serializable report data without losing evidence."""
        return {
            "title": self.title,
            "status": self.status,
            "metrics": [
                {"name": item.name, "value": item.value}
                for item in self.metrics
            ],
            "findings": [
                {
                    "section": item.section,
                    "severity": item.severity,
                    "title": item.title,
                    "description": item.description,
                    "evidence": list(item.evidence),
                    "recommendation": item.recommendation,
                }
                for item in self.findings
            ],
            "sections": [
                {"name": name, "summary": summary}
                for name, summary in self.sections
            ],
            "limitations": list(self.limitations),
        }

    def format_report(self):
        """Render a readable, deterministic terminal report."""
        lines = [
            self.title,
            "=" * 65,
            f"OVERALL STATUS: {self.status}",
            "",
            "SUMMARY",
            "-" * 35,
        ]
        lines.extend(f"{item.name}: {item.value}" for item in self.metrics)
        lines.extend(["", "ANALYSIS SECTIONS", "-" * 35])
        lines.extend(f"{name}: {summary}" for name, summary in self.sections)
        lines.extend(["", "FINDINGS", "-" * 35])

        if not self.findings:
            lines.append("No findings were produced by the completed analysis.")
        else:
            for finding in self.findings:
                lines.append(
                    f"[{finding.severity}] {finding.section}: {finding.title}"
                )
                lines.append(f"  {finding.description}")
                lines.extend(f"  Evidence: {item}" for item in finding.evidence)
                if finding.recommendation:
                    lines.append(f"  Recommendation: {finding.recommendation}")

        lines.extend(["", "LIMITATIONS", "-" * 35])
        lines.extend(f"- {item}" for item in self.limitations)
        lines.extend(["", "=" * 65])
        return "\n".join(lines)


class SystemReportBuilder:
    """Combine existing results; does not invent or infer new findings."""

    def build(
        self,
        *,
        characters=(),
        rules=(),
        inference_result=None,
        consistency_report=None,
        matchup_reports=(),
        scenario_report=None,
        title="FICTIONAL POWER SYSTEM — CONSOLIDATED REPORT",
    ):
        characters = tuple(characters)
        rules = tuple(rules)
        matchup_reports = tuple(matchup_reports)
        findings = []
        sections = []
        limitations = []

        if consistency_report is not None:
            for issue in consistency_report.issues:
                findings.append(ReportFinding(
                    section="Consistency",
                    severity=issue.severity.value.upper(),
                    title=issue.title,
                    description=issue.description,
                    evidence=tuple(issue.evidence),
                    recommendation=issue.recommendation,
                ))

            sections.append((
                "Consistency",
                f"{len(consistency_report.errors)} errors, "
                f"{len(consistency_report.warnings)} warnings, "
                f"{len(consistency_report.info)} informational findings.",
            ))
            limitations.extend(consistency_report.limitations)
        else:
            sections.append(("Consistency", "Not run."))

        if inference_result is not None:
            sections.append((
                "Inference",
                f"{len(inference_result.facts)} known facts; "
                f"{len(inference_result.derived_facts)} derived facts; "
                f"{len(inference_result.derivations)} derivations across "
                f"{inference_result.iterations} iteration(s).",
            ))
        else:
            sections.append(("Inference", "Not run."))

        interaction_count = 0
        unknown_count = 0

        for report in matchup_reports:
            interaction_count += len(report.interactions)
            unknown_count += len(report.unknowns)

            for unknown in report.unknowns:
                findings.append(ReportFinding(
                    section=f"Matchup: {report.character_a} vs {report.character_b}",
                    severity="INFO",
                    title=f"Unresolved: {unknown.topic}",
                    description=unknown.reason,
                ))

            limitations.extend(report.limitations)

        if matchup_reports:
            sections.append((
                "Matchups",
                f"{len(matchup_reports)} pair(s) analysed; "
                f"{interaction_count} explicit interaction(s); "
                f"{unknown_count} unresolved item(s).",
            ))
        else:
            sections.append(("Matchups", "Not run."))

        if scenario_report is not None:
            valid_branches = sum(
                branch.valid for branch in scenario_report.branches
            )
            rejected_steps = sum(
                not step.accepted
                for branch in scenario_report.branches
                for step in branch.steps
            )

            sections.append((
                "Scenarios",
                f"{len(scenario_report.branches)} branch(es); "
                f"{valid_branches} valid; {rejected_steps} rejected step(s).",
            ))

            for branch in scenario_report.branches:
                if not branch.valid:
                    findings.append(ReportFinding(
                        section=f"Scenario: {branch.branch_name}",
                        severity="WARNING",
                        title="Scenario branch contains a rejected step",
                        description=(
                            "The branch did not complete as a fully valid path. "
                            "Review its step results for the rejection reason."
                        ),
                    ))

            limitations.extend(scenario_report.limitations)
        else:
            sections.append(("Scenarios", "Not run."))

        limitations = tuple(dict.fromkeys(limitations))

        metrics = (
            ReportMetric("Characters", len(characters)),
            ReportMetric("World rules", len(rules)),
            ReportMetric(
                "Known facts",
                len(inference_result.facts) if inference_result else 0,
            ),
            ReportMetric(
                "Derived facts",
                len(inference_result.derived_facts)
                if inference_result else 0,
            ),
            ReportMetric("Matchup pairs", len(matchup_reports)),
            ReportMetric(
                "Scenario branches",
                len(scenario_report.branches) if scenario_report else 0,
            ),
            ReportMetric(
                "Errors",
                sum(item.severity == "ERROR" for item in findings),
            ),
            ReportMetric(
                "Warnings",
                sum(item.severity == "WARNING" for item in findings),
            ),
            ReportMetric(
                "Informational findings",
                sum(item.severity == "INFO" for item in findings),
            ),
        )

        return SystemReport(
            title=title,
            metrics=metrics,
            findings=tuple(findings),
            sections=tuple(sections),
            limitations=limitations,
        )