"""Incremental CRM test-case recorder and partial-report finalizer.

Ensures structured report.md and findings.json are updated immediately after
each test case and finalized even if the AI agent hits max turns, rate limits,
or timeouts.
"""
import argparse
import json
from pathlib import Path

VALID_STATUSES = ("Pass", "Fail", "Blocked", "Untested")


def load_cases(results_dir: Path):
    p = results_dir / "cases.json"
    if p.is_file():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except ValueError:
            pass
    return []


def write_outputs(results_dir: Path, cases: list):
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "cases.json").write_text(json.dumps(cases, indent=2), encoding="utf-8")

    # Build report.md
    lines = ["# Nothing Media CRM QA — Incremental Test Report", ""]
    counts = {s: sum(1 for c in cases if c.get("status") == s) for s in VALID_STATUSES}
    lines.append(
        f"**Summary:** {counts['Pass']} Pass · {counts['Fail']} Fail · "
        f"{counts['Blocked']} Blocked · {counts['Untested']} Untested"
    )
    lines.extend(["", "| # | Test Case | Status | Severity | Screenshots |", "|---|---|---|---|---|"])
    for idx, c in enumerate(cases, 1):
        sc = ", ".join(c.get("screenshots") or []) or "—"
        sev = c.get("severity") or "—"
        lines.append(f"| {idx} | {c.get('test_case', 'Unnamed')} | **{c.get('status', 'Untested')}** | {sev} | {sc} |")

    issues = []
    for c in cases:
        if c.get("status") == "Fail" or c.get("confirmed_bug"):
            lines.extend([
                "",
                f"### {c.get('test_case', 'Issue')}",
                f"- **Status:** {c.get('status')}",
                f"- **Severity:** {c.get('severity') or 'minor'}",
                f"- **Confirmed Bug:** {'Yes' if c.get('confirmed_bug') else 'No (needs triage)'}",
                f"- **Screenshots:** {', '.join(c.get('screenshots') or []) or 'none'}",
                f"- **Expected:** {c.get('expected') or '—'}",
                f"- **Actual:** {c.get('actual') or '—'}",
                f"- **Recommended Fix:** {c.get('fix') or '—'}",
            ])
            issues.append({
                "title": f"{c.get('test_case')}: {c.get('actual') or 'Failed'}",
                "severity": c.get("severity") or "minor",
                "type": "confirmed_app_bug" if c.get("confirmed_bug") else "suspected_issue",
                "screenshots": c.get("screenshots") or [],
                "expected": c.get("expected") or "",
                "actual": c.get("actual") or "",
                "recommended_fix": c.get("fix") or "",
            })

    (results_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    total = max(1, len(cases))
    passed = counts["Pass"]
    score = max(1, min(10, round((passed / total) * 10))) if cases else 5
    findings = {"score": score, "issues": issues}
    (results_dir / "findings.json").write_text(json.dumps(findings, indent=2), encoding="utf-8")


def cmd_record(args):
    results_dir = Path(args.results_dir)
    cases = load_cases(results_dir)
    screenshots = [s.strip() for s in (args.screenshots or "").split(",") if s.strip()]
    entry = {
        "test_case": args.case,
        "status": args.status,
        "severity": args.severity or "",
        "screenshots": screenshots,
        "expected": args.expected or "",
        "actual": args.actual or "",
        "fix": args.fix or "",
        "confirmed_bug": bool(args.confirmed_bug),
    }
    for i, existing in enumerate(cases):
        if existing.get("test_case") == args.case:
            cases[i] = entry
            break
    else:
        cases.append(entry)
    write_outputs(results_dir, cases)
    print(f"crm_report: recorded '{args.case}' ({args.status})")


def cmd_finalize(args):
    results_dir = Path(args.results_dir)
    if (results_dir / "report.md").is_file() and (results_dir / "findings.json").is_file() and not (results_dir / "cases.json").is_file():
        # Agent already wrote full custom report.md + findings.json; preserve them.
        return
    cases = load_cases(results_dir)
    planned = [p.strip() for p in (args.planned or "").split("|") if p.strip()]
    recorded_names = {c.get("test_case") for c in cases}
    for name in planned:
        if name not in recorded_names:
            cases.append({
                "test_case": name,
                "status": "Untested",
                "severity": "",
                "screenshots": [],
                "expected": "",
                "actual": "Not reached before run ended",
                "fix": "",
                "confirmed_bug": False,
            })
    if cases or any(results_dir.glob("*.png")):
        write_outputs(results_dir, cases)
        print(f"crm_report: finalized {len(cases)} case(s) in {results_dir}")


def main():
    parser = argparse.ArgumentParser(description="Incremental CRM QA report helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    rec = sub.add_parser("record")
    rec.add_argument("results_dir")
    rec.add_argument("--case", required=True)
    rec.add_argument("--status", required=True, choices=VALID_STATUSES)
    rec.add_argument("--severity", default="")
    rec.add_argument("--screenshots", default="")
    rec.add_argument("--expected", default="")
    rec.add_argument("--actual", default="")
    rec.add_argument("--fix", default="")
    rec.add_argument("--confirmed-bug", action="store_true")

    fin = sub.add_parser("finalize")
    fin.add_argument("results_dir")
    fin.add_argument("--planned", default="")

    args = parser.parse_args()
    if args.cmd == "record":
        cmd_record(args)
    else:
        cmd_finalize(args)


if __name__ == "__main__":
    main()
