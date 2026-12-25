import { describe, expect, it } from "vitest";
import type { DecisionState, DeviationLevel, FindingOut } from "../api/types";
import { groupFindings, LEVELS, levelLabel, openFindingCount, SEVERITY_ORDER, TIERS, tierLabel } from "./levels";

function finding(id: string, effective: DeviationLevel, state: DecisionState = "pending"): FindingOut {
  return {
    id,
    clause_code: id,
    clause_name: id,
    weight: 3,
    deviation_level: effective,
    severity: 0,
    rationale: "",
    negotiation_point: "",
    source_text: null,
    page_no: null,
    confidence: null,
    verified: false,
    needs_human_check: false,
    playbook_rule: { preferred: "", fallback: "", red_flag: "" },
    decision_state: state,
    effective_level: effective,
    decisions: [],
  };
}

describe("levels and tiers", () => {
  it("labels every deviation level", () => {
    expect(levelLabel("D0")).toBe("Compliant");
    expect(levelLabel("D1")).toBe("Fallback");
    expect(levelLabel("D2")).toBe("Non-standard");
    expect(levelLabel("D3")).toBe("Red flag");
    expect(levelLabel("DM")).toBe("Missing");
  });

  it("uses the agreed colors", () => {
    expect(LEVELS.D0.badge).toContain("green");
    expect(LEVELS.D1.badge).toContain("teal");
    expect(LEVELS.D2.badge).toContain("amber");
    expect(LEVELS.D3.badge).toContain("red");
    expect(LEVELS.DM.badge).toContain("slate");
    expect(TIERS.High.badge).toContain("red");
    expect(TIERS.Medium.badge).toContain("amber");
    expect(TIERS.Low.badge).toContain("green");
    expect(tierLabel("High")).toBe("High risk");
  });

  it("orders severity groups most severe first", () => {
    expect(SEVERITY_ORDER).toEqual(["D3", "DM", "D2", "D1", "D0"]);
  });

  it("groups findings by effective level and drops empty groups", () => {
    const groups = groupFindings([finding("a", "D0"), finding("b", "D3"), finding("c", "D0"), finding("d", "DM")]);
    expect(groups.map((g) => g.level)).toEqual(["D3", "DM", "D0"]);
    expect(groups[2].findings.map((f) => f.id)).toEqual(["a", "c"]);
  });

  it("counts pending and escalated findings as still open", () => {
    const list = [
      finding("a", "D3", "pending"),
      finding("b", "D2", "escalated"),
      finding("c", "D1", "accepted"),
      finding("d", "D0", "overridden"),
    ];
    expect(openFindingCount(list)).toBe(2);
  });
});
