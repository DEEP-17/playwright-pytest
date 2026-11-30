import json
from pathlib import Path

from automationScripts.securityReport import (
    create_html_reports,
    render_bandit_report,
    render_pip_audit_report,
)


def testRenderBanditHtmlIncludesFindingDetailsAndEscapesCode() -> None:
    report = {
        "results": [
            {
                "issue_severity": "HIGH",
                "issue_confidence": "MEDIUM",
                "test_id": "B303",
                "filename": "src/example.py",
                "line_number": 12,
                "issue_text": "Potential unsafe call",
                "code": "value = '<script>alert(1)</script>'",
            }
        ]
    }

    rendered = render_bandit_report(report)

    assert "Bandit Python Security Report" in rendered
    assert "High severity" in rendered
    assert "Potential unsafe call" in rendered
    assert "src/example.py:12" in rendered
    assert "&lt;script&gt;" in rendered
    assert "<script>alert(1)</script>" not in rendered


def testRenderPipAuditHtmlIncludesAdvisoriesAndFixedVersions() -> None:
    report = {
        "dependencies": [
            {
                "name": "example-package",
                "version": "1.0.0",
                "vulns": [
                    {
                        "id": "PYSEC-2026-1",
                        "aliases": ["GHSA-1234"],
                        "fix_versions": ["1.0.1"],
                        "description": "A <script>unsafe</script> issue.",
                    }
                ],
            }
        ]
    }

    rendered = render_pip_audit_report(report)

    assert "pip-audit Dependency Report" in rendered
    assert "example-package" in rendered
    assert "PYSEC-2026-1" in rendered
    assert "GHSA-1234" in rendered
    assert "1.0.1" in rendered
    assert "&lt;script&gt;" in rendered
    assert "<script>unsafe</script>" not in rendered


def testCreateHtmlReportsWritesUnavailableReportsWithClearErrors(
    tmp_path: Path,
) -> None:
    bandit_json = tmp_path / "bandit.json"
    pip_audit_json = tmp_path / "pip-audit.json"
    output_dir = tmp_path / "reports"

    errors = create_html_reports(bandit_json, pip_audit_json, output_dir)

    assert len(errors) == 2
    assert "did not produce" in errors[0]
    assert "did not produce" in errors[1]
    assert "scanner did not produce" in (output_dir / "bandit-report.html").read_text(
        encoding="utf-8"
    ).lower()
    assert "scanner did not produce" in (
        output_dir / "pip-audit-report.html"
    ).read_text(encoding="utf-8").lower()


def testCreateHtmlReportsWritesBothReportsFromScannerJson(
    tmp_path: Path,
) -> None:
    bandit_json = tmp_path / "bandit.json"
    pip_audit_json = tmp_path / "pip-audit.json"
    output_dir = tmp_path / "reports"
    bandit_json.write_text(
        json.dumps({"results": [{"issue_text": "Bandit finding"}]}),
        encoding="utf-8",
    )
    pip_audit_json.write_text(
        json.dumps(
            {
                "dependencies": [
                    {
                        "name": "example",
                        "version": "1.0",
                        "vulns": [{"id": "PYSEC-2026-1"}],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    errors = create_html_reports(bandit_json, pip_audit_json, output_dir)

    assert errors == []
    assert "Bandit finding" in (
        output_dir / "bandit-report.html"
    ).read_text(encoding="utf-8")
    assert "PYSEC-2026-1" in (
        output_dir / "pip-audit-report.html"
    ).read_text(encoding="utf-8")
