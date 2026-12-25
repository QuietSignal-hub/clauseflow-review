"""Review report export as Markdown or PDF (FR-12), including negotiation points."""

import re
from datetime import datetime, timezone

from fpdf import FPDF

from .. import policy
from ..orm import Review
from ..presenters import sorted_findings

LEVEL_NAMES = {"D0": "Compliant", "D1": "Fallback", "D2": "Non-standard", "D3": "Red flag", "DM": "Missing"}
LEVEL_COLORS = {"D0": (22, 163, 74), "D1": (13, 148, 136), "D2": (217, 119, 6), "D3": (220, 38, 38), "DM": (100, 116, 139)}


def level_label(level: str) -> str:
    return f"{level} {LEVEL_NAMES.get(level, '')}".strip()


def export_filename(review: Review, ext: str) -> str:
    supplier = re.sub(r"[^A-Za-z0-9]+", "-", review.document_version.contract.supplier_name).strip("-").lower()
    return f"clauseflow-review-{supplier or 'contract'}-v{review.document_version.version_no}.{ext}"


def _facts(review: Review) -> list[tuple[str, str]]:
    contract = review.document_version.contract
    final_score, final_tier = policy.final_risk(review)
    value = f"${float(contract.estimated_value):,.0f}" if contract.estimated_value is not None else "Not given"
    facts = [
        ("Supplier", contract.supplier_name),
        ("Contract type", contract.contract_type),
        ("Category", contract.category),
        ("Estimated value", value),
        ("Version", str(review.document_version.version_no)),
        ("AI risk", f"{review.risk_score}/100 ({review.risk_tier})"),
    ]
    if final_score is not None and (final_score, final_tier) != (review.risk_score, review.risk_tier):
        facts.append(("Final risk after reviewer decisions", f"{final_score}/100 ({final_tier})"))
    facts += [
        ("Contract status", contract.status),
        ("Outcome", f"{review.outcome or 'Not decided'}" + (f" by {review.decider.display_name}" if review.decider else "")),
        ("Review engine", review.model_version),
        ("Playbook version", review.playbook_version.version_label),
        ("Prompt versions", review.prompt_versions or "n/a"),
        ("Generated", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")),
    ]
    return facts


def negotiation_points(review: Review) -> list[tuple[str, str]]:
    points = []
    for f in sorted_findings(review):
        if policy.effective_level(f) != "D0" and f.negotiation_point:
            points.append((f"{f.clause_code} {f.clause_name}", f.negotiation_point))
    return points


def _decision_summary(finding) -> str:
    d = policy.latest_decision(finding)
    if d is None:
        return "Pending reviewer decision"
    if d.action == "override":
        return f"Overridden to {level_label(d.override_level or '')} by {d.decider.display_name}: {d.reason}"
    if d.action == "escalate":
        return f"Escalated by {d.decider.display_name}" + (f": {d.reason}" if d.reason else "")
    return f"Accepted by {d.decider.display_name}"


def to_markdown(review: Review) -> str:
    contract = review.document_version.contract
    lines = [
        f"# Contract review: {contract.supplier_name} ({contract.contract_type}, version {review.document_version.version_no})",
        "",
        "| Field | Value |",
        "|---|---|",
        *[f"| {k} | {v} |" for k, v in _facts(review)],
        "",
        "> AI-assisted first-pass review. Every flag cites the contract text; a person makes every final decision.",
        "",
    ]
    if review.outcome_notes:
        lines += ["## Reviewer notes", "", review.outcome_notes, ""]
    points = negotiation_points(review)
    lines += ["## Negotiation points", ""]
    lines += [f"{i}. **{name}**: {text}" for i, (name, text) in enumerate(points, 1)] or ["None: every clause matches the playbook."]
    lines += ["", "## Findings", ""]
    for f in sorted_findings(review):
        rule = f.playbook_clause
        lines += [
            f"### {f.clause_code} {f.clause_name} (weight {f.weight}): {level_label(policy.effective_level(f))}",
            "",
            f"- AI level: {level_label(f.deviation_level)}" + (f"; confidence {f.confidence:.0%}" if f.confidence is not None else ""),
            f"- Decision: {_decision_summary(f)}",
            f"- Evidence: {'quote verified on page ' + str(f.page_no) if f.verified else 'no verified quote'}"
            + ("; needs human check" if f.needs_human_check else ""),
            f"- Rationale: {f.rationale}",
            f"- Playbook: preferred: {rule.preferred_position} Fallback: {rule.fallback_position} Red flag: {rule.red_flag}",
        ]
        if f.source_text:
            lines += ["", *[f"> {line}" for line in f.source_text.strip().splitlines()]]
        lines.append("")
    return "\n".join(lines)


_ASCII = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-",
                        "…": "...", "•": "-", " ": " ", "≥": ">=", "≤": "<="})


def _pdf_text(text: str) -> str:
    return text.translate(_ASCII).encode("latin-1", "replace").decode("latin-1")


def to_pdf(review: Review) -> bytes:
    contract = review.document_version.contract
    pdf = FPDF(format="Letter")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.set_title(_pdf_text(f"ClauseFlow review - {contract.supplier_name}"))
    pdf.add_page()

    def heading(text: str, size: int = 13) -> None:
        pdf.set_font("Helvetica", "B", size)
        pdf.multi_cell(0, 7, _pdf_text(text), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    def body(text: str, style: str = "", size: int = 10) -> None:
        pdf.set_font("Helvetica", style, size)
        pdf.multi_cell(0, 5, _pdf_text(text), new_x="LMARGIN", new_y="NEXT")

    heading(f"Contract review: {contract.supplier_name}", 16)
    body(f"{contract.contract_type}, version {review.document_version.version_no}", "I")
    pdf.ln(2)
    for key, value in _facts(review):
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(55, 5, _pdf_text(key))
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 5, _pdf_text(value), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    body("AI-assisted first-pass review. Every flag cites the contract text; a person makes every final decision.", "I", 9)
    pdf.ln(3)

    if review.outcome_notes:
        heading("Reviewer notes")
        body(review.outcome_notes)
        pdf.ln(2)

    heading("Negotiation points")
    points = negotiation_points(review)
    for i, (name, text) in enumerate(points, 1):
        body(f"{i}. {name}: {text}")
    if not points:
        body("None: every clause matches the playbook.")
    pdf.ln(3)

    heading("Findings")
    for f in sorted_findings(review):
        level = policy.effective_level(f)
        r, g, b = LEVEL_COLORS.get(level, (100, 116, 139))
        pdf.set_fill_color(r, g, b)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(28, 6, _pdf_text(level_label(level)), fill=True, align="C")
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 6, _pdf_text(f"  {f.clause_code} {f.clause_name} (weight {f.weight})"), new_x="LMARGIN", new_y="NEXT")
        body(f"AI level: {level_label(f.deviation_level)}. Decision: {_decision_summary(f)}", size=9)
        body(f"Rationale: {f.rationale}", size=9)
        if f.source_text:
            pdf.set_text_color(71, 85, 105)
            body(f'"{f.source_text.strip()}" (page {f.page_no or "?"})', "I", 9)
            pdf.set_text_color(0, 0, 0)
        pdf.ln(3)
    return bytes(pdf.output())
