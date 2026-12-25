"""Generate docs/05-clause-playbook.md from playbook/playbook_v1.yaml (the single source of truth).

Usage: .venv/bin/python scripts/render_playbook_doc.py
"""

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "backend"))

from app.playbook import load_playbook_file  # noqa: E402

OUT = REPO / "docs" / "05-clause-playbook.md"


def render() -> str:
    playbook = load_playbook_file(REPO / "playbook" / "playbook_v1.yaml")
    total_weight = sum(c.weight for c in playbook.clauses)
    lines = [
        f"# 05. Clause Playbook v{playbook.version}",
        "",
        "> Generated from `playbook/playbook_v1.yaml` by `scripts/render_playbook_doc.py`. Edit the YAML, then re-run the script.",
        "> In the running app, Senior Counsel publishes new versions from the Playbook screen; every review records the version it used.",
        "",
        "Northfield Components (fictional) buy-side positions for supplier agreements. Each clause has a **preferred**",
        "position, an acceptable **fallback**, and a **red flag** that always needs Senior Counsel. The **weight** (1-5)",
        f"reflects business impact and drives the risk score (total weight: {total_weight}).",
        "",
        "## Summary",
        "",
        "| Code | Clause | Weight | Preferred | Fallback | Red flag | If missing |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in playbook.clauses:
        missing = "Compliant (absence is the preferred position)" if c.when_missing == "compliant" else "Flag as DM"
        lines.append(f"| {c.code} | {c.name} | {c.weight} | {c.preferred.strip()} | {c.fallback.strip()} | "
                     f"{c.red_flag.strip()} | {missing} |")
    lines += [
        "",
        "## Deviation levels",
        "",
        "| Level | Meaning | Severity points |",
        "|---|---|---|",
        "| D0 Compliant | Matches the preferred position | 0 |",
        "| D1 Fallback | Within the acceptable fallback range | 1 |",
        "| D2 Non-standard | Outside the fallback, not a red flag; needs reviewer judgment | 2 |",
        "| D3 Red flag | Matches a red-flag condition | 3 |",
        "| DM Missing | Expected clause not found | 3 if weight >= 4, otherwise 2 |",
        "",
        "## Risk score and tier",
        "",
        "```",
        "risk_score = 100 x sum(severity_i x weight_i) / sum(3 x weight_i)     (over all playbook clauses)",
        "```",
        "",
        "| Tier | Rule | Routing |",
        "|---|---|---|",
        "| Low | Score under 25 and no D3 | Contract manager queue |",
        "| Medium | Score 25-49, or a D3 on a clause with weight 3 or less | Contract manager queue |",
        "| High | Score 50 or more, or any D3 on a clause with weight 4 or more | Escalated to Senior Counsel |",
        "",
        "## Clause details",
        "",
    ]
    for c in playbook.clauses:
        lines += [
            f"### {c.code}. {c.name} (weight {c.weight})",
            "",
            f"**What it is:** {' '.join(c.definition.split())}",
            "",
            f"- **Preferred:** {c.preferred.strip()}",
            f"- **Fallback:** {c.fallback.strip()}",
            f"- **Red flag:** {c.red_flag.strip()}",
            f"- **If missing:** {'treated as compliant, because absence is the preferred position' if c.when_missing == 'compliant' else 'flagged as DM (Missing)'}",
            f"- **CUAD categories (for evaluation):** {', '.join(c.cuad_categories) or 'none'}",
            f"- **Locate keywords:** {', '.join(f'`{k}`' for k in c.keywords)}",
            "",
        ]
    return "\n".join(lines)


if __name__ == "__main__":
    OUT.write_text(render())
    print(f"Wrote {OUT.relative_to(REPO)}")
