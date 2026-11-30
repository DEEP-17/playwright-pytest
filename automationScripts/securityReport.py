from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any


def _text(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _page(
    title: str,
    description: str,
    metrics: list[tuple[str, str]],
    headers: tuple[str, ...],
    rows: list[str],
    empty_message: str,
    report_error: str | None,
) -> str:
    metric_cards = "".join(
        f'<article><span>{_text(label)}</span><strong>{_text(value)}</strong></article>'
        for label, value in metrics
    )
    table_header = "".join(f"<th>{_text(header)}</th>" for header in headers)
    if report_error:
        content = (
            f'<p class="warning">{_text(report_error)}</p>'
            f"<p>{_text(empty_message)}</p>"
        )
    elif rows:
        content = (
            f"<table><thead><tr>{table_header}</tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>"
        )
    else:
        content = f'<p class="empty">{_text(empty_message)}</p>'
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{_text(title)}</title>
  <style>
    :root {{ color-scheme: light; font-family: system-ui, sans-serif; color: #172033; background: #f4f6fa; }}
    body {{ margin: 0; padding: 2rem; }}
    main {{ max-width: 1200px; margin: auto; }}
    h1 {{ margin-bottom: .35rem; }}
    .description {{ color: #526078; margin-top: 0; }}
    .metrics {{ display: flex; flex-wrap: wrap; gap: .75rem; margin: 1.5rem 0; }}
    article {{ background: white; border: 1px solid #dfe4ec; border-radius: .5rem; padding: 1rem; min-width: 9rem; }}
    article span {{ display: block; color: #526078; font-size: .85rem; }}
    article strong {{ display: block; font-size: 1.4rem; margin-top: .25rem; }}
    table {{ width: 100%; border-collapse: collapse; background: white; }}
    th, td {{ text-align: left; vertical-align: top; padding: .75rem; border: 1px solid #dfe4ec; }}
    th {{ background: #e9edf4; }}
    td {{ overflow-wrap: anywhere; }}
    pre {{ white-space: pre-wrap; overflow-wrap: anywhere; background: #f4f6fa; padding: .75rem; }}
    details {{ margin-top: .5rem; }}
    .warning {{ background: #fff3cd; border: 1px solid #e8c85b; padding: 1rem; }}
    .empty {{ background: #e7f6ec; padding: 1rem; }}
    @media (max-width: 700px) {{ body {{ padding: 1rem; }} table {{ font-size: .85rem; }} }}
  </style>
</head>
<body>
  <main>
    <h1>{_text(title)}</h1>
    <p class="description">{_text(description)}</p>
    <section class="metrics" aria-label="Scan totals">{metric_cards}</section>
    {content}
  </main>
</body>
</html>
"""


def render_bandit_report(
    report: dict[str, Any] | None, report_error: str | None = None
) -> str:
    results = report.get("results", []) if report else []
    if not isinstance(results, list):
        results = []
        report_error = "Bandit JSON report does not contain a valid results list."
    severities = {
        level: sum(
            isinstance(item, dict)
            and str(item.get("issue_severity", "")).upper() == level
            for item in results
        )
        for level in ("HIGH", "MEDIUM", "LOW")
    }
    rows = []
    for item in results:
        if not isinstance(item, dict):
            continue
        code = item.get("code", "")
        source = (
            f"<details><summary>Source context</summary><pre>{_text(code)}</pre></details>"
            if code
            else ""
        )
        location = (
            f"{_text(item.get('filename', ''))}:"
            f"{_text(item.get('line_number', ''))}"
        )
        rows.append(
            "<tr>"
            f"<td>{_text(item.get('issue_severity', ''))}</td>"
            f"<td>{_text(item.get('issue_confidence', ''))}</td>"
            f"<td>{_text(item.get('test_id', ''))}</td>"
            f"<td>{location}</td>"
            f"<td>{_text(item.get('issue_text', ''))}{source}</td>"
            "</tr>"
        )
    return _page(
        title="Bandit Python Security Report",
        description="Static analysis findings from the Bandit Python security scanner.",
        metrics=[
            ("Findings", str(len(results))),
            ("High severity", str(severities["HIGH"])),
            ("Medium severity", str(severities["MEDIUM"])),
            ("Low severity", str(severities["LOW"])),
        ],
        headers=("Severity", "Confidence", "Rule", "Location", "Finding"),
        rows=rows,
        empty_message="Bandit reported no findings.",
        report_error=report_error,
    )


def render_pip_audit_report(
    report: dict[str, Any] | None, report_error: str | None = None
) -> str:
    dependencies = report.get("dependencies", []) if report else []
    if not isinstance(dependencies, list):
        dependencies = []
        report_error = "pip-audit JSON report does not contain a valid dependencies list."
    rows = []
    vulnerable_packages = set()
    vulnerability_count = 0
    for dependency in dependencies:
        if not isinstance(dependency, dict):
            continue
        vulnerabilities = dependency.get("vulns", [])
        if not isinstance(vulnerabilities, list):
            continue
        for vulnerability in vulnerabilities:
            if not isinstance(vulnerability, dict):
                continue
            vulnerability_count += 1
            package = str(dependency.get("name", ""))
            vulnerable_packages.add(package)
            aliases = vulnerability.get("aliases", [])
            fixes = vulnerability.get("fix_versions", [])
            description = vulnerability.get("description", "")
            rows.append(
                "<tr>"
                f"<td>{_text(package)}</td>"
                f"<td>{_text(dependency.get('version', ''))}</td>"
                f"<td>{_text(vulnerability.get('id', ''))}</td>"
                f"<td>{_text(', '.join(map(str, aliases)))}</td>"
                f"<td>{_text(', '.join(map(str, fixes)))}</td>"
                f"<td>{_text(description)}</td>"
                "</tr>"
            )
    return _page(
        title="pip-audit Dependency Report",
        description="Known vulnerability findings for dependencies in requirements.txt.",
        metrics=[
            ("Dependencies scanned", str(len(dependencies))),
            ("Vulnerable packages", str(len(vulnerable_packages))),
            ("Vulnerability findings", str(vulnerability_count)),
        ],
        headers=(
            "Package",
            "Installed version",
            "Advisory",
            "Aliases",
            "Fixed versions",
            "Description",
        ),
        rows=rows,
        empty_message="pip-audit reported no vulnerable dependencies.",
        report_error=report_error,
    )


def _load_report(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, f"Scanner did not produce {path.name}."
    except json.JSONDecodeError as error:
        return None, (
            f"{path.name} is not valid JSON "
            f"(line {error.lineno}, column {error.colno})."
        )
    if not isinstance(report, dict):
        return None, f"{path.name} must contain a JSON object."
    return report, None


def create_html_reports(
    bandit_json: Path,
    pip_audit_json: Path,
    output_dir: Path,
) -> list[str]:
    bandit_report, bandit_error = _load_report(bandit_json)
    pip_audit_report, pip_audit_error = _load_report(pip_audit_json)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "bandit-report.html").write_text(
        render_bandit_report(bandit_report, bandit_error), encoding="utf-8"
    )
    (output_dir / "pip-audit-report.html").write_text(
        render_pip_audit_report(pip_audit_report, pip_audit_error),
        encoding="utf-8",
    )
    return [
        error
        for error in (bandit_error, pip_audit_error)
        if error is not None
    ]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create HTML reports from Bandit and pip-audit JSON results."
    )
    parser.add_argument("--bandit-json", type=Path, required=True)
    parser.add_argument("--pip-audit-json", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    errors = create_html_reports(
        args.bandit_json, args.pip_audit_json, args.output_dir
    )
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Created Bandit and pip-audit HTML reports.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
