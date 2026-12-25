// Labels and colors for every status-like value, in one place.
// Class strings are written out in full so Tailwind can find them.

import type {
  CompareChange,
  ContractStatus,
  DecisionState,
  DeviationLevel,
  FindingOut,
  Queue,
  ReviewStatus,
  RiskTier,
} from "../api/types";

interface Style {
  label: string;
  badge: string;
}

interface LevelStyle extends Style {
  /** Short description shown in tooltips and legends. */
  meaning: string;
  /** Solid color for bars and dots. */
  solid: string;
  /** Card accent (left border). */
  border: string;
}

export const LEVELS: Record<DeviationLevel, LevelStyle> = {
  D3: {
    label: "Red flag",
    meaning: "Matches a red-flag condition",
    badge: "bg-red-50 text-red-800 ring-red-600/25",
    solid: "bg-red-600",
    border: "border-l-red-600",
  },
  DM: {
    label: "Missing",
    meaning: "Expected clause not found",
    badge: "bg-slate-100 text-slate-700 ring-slate-500/30",
    solid: "bg-slate-500",
    border: "border-l-slate-500",
  },
  D2: {
    label: "Non-standard",
    meaning: "Outside the fallback range; needs reviewer judgment",
    badge: "bg-amber-50 text-amber-800 ring-amber-600/30",
    solid: "bg-amber-500",
    border: "border-l-amber-500",
  },
  D1: {
    label: "Fallback",
    meaning: "Within the acceptable fallback range",
    badge: "bg-teal-50 text-teal-800 ring-teal-600/25",
    solid: "bg-teal-600",
    border: "border-l-teal-600",
  },
  D0: {
    label: "Compliant",
    meaning: "Matches the preferred position",
    badge: "bg-green-50 text-green-800 ring-green-600/25",
    solid: "bg-green-600",
    border: "border-l-green-600",
  },
};

/** Most severe first: the order a reviewer reads the report in. */
export const SEVERITY_ORDER: DeviationLevel[] = ["D3", "DM", "D2", "D1", "D0"];
export const ALL_LEVELS: DeviationLevel[] = ["D0", "D1", "D2", "D3", "DM"];

export const TIERS: Record<RiskTier, Style & { solid: string }> = {
  High: { label: "High risk", badge: "bg-red-50 text-red-800 ring-red-600/25", solid: "bg-red-600" },
  Medium: { label: "Medium risk", badge: "bg-amber-50 text-amber-800 ring-amber-600/30", solid: "bg-amber-500" },
  Low: { label: "Low risk", badge: "bg-green-50 text-green-800 ring-green-600/25", solid: "bg-green-600" },
};

export const TIER_ORDER: RiskTier[] = ["Low", "Medium", "High"];

export const CONTRACT_STATUS: Record<ContractStatus, Style> = {
  processing: { label: "Processing", badge: "bg-indigo-50 text-indigo-800 ring-indigo-600/25" },
  failed: { label: "Failed", badge: "bg-red-50 text-red-800 ring-red-600/25" },
  in_review: { label: "In review", badge: "bg-sky-50 text-sky-800 ring-sky-600/25" },
  escalated: { label: "Escalated", badge: "bg-orange-50 text-orange-800 ring-orange-600/30" },
  approved: { label: "Approved", badge: "bg-green-50 text-green-800 ring-green-600/25" },
  negotiate: { label: "Negotiate", badge: "bg-violet-50 text-violet-800 ring-violet-600/25" },
};

export const CONTRACT_STATUS_ORDER: ContractStatus[] = [
  "processing",
  "in_review",
  "escalated",
  "approved",
  "negotiate",
  "failed",
];

export const REVIEW_STATUS: Record<ReviewStatus, Style> = {
  processing: { label: "AI review running", badge: "bg-indigo-50 text-indigo-800 ring-indigo-600/25" },
  ready: { label: "Ready for review", badge: "bg-sky-50 text-sky-800 ring-sky-600/25" },
  failed: { label: "Failed", badge: "bg-red-50 text-red-800 ring-red-600/25" },
  completed: { label: "Completed", badge: "bg-green-50 text-green-800 ring-green-600/25" },
};

export const QUEUES: Record<Queue, string> = {
  contract_manager: "Contract manager",
  senior_counsel: "Senior counsel",
};

export const DECISION_STATE: Record<DecisionState, Style> = {
  pending: { label: "Awaiting decision", badge: "bg-slate-100 text-slate-700 ring-slate-500/25" },
  accepted: { label: "Accepted", badge: "bg-green-50 text-green-800 ring-green-600/25" },
  overridden: { label: "Overridden", badge: "bg-violet-50 text-violet-800 ring-violet-600/25" },
  escalated: { label: "Escalated", badge: "bg-orange-50 text-orange-800 ring-orange-600/30" },
};

export const COMPARE_CHANGE: Record<CompareChange, Style> = {
  improved: { label: "Improved", badge: "bg-green-50 text-green-800 ring-green-600/25" },
  worsened: { label: "Worsened", badge: "bg-red-50 text-red-800 ring-red-600/25" },
  unchanged: { label: "Unchanged", badge: "bg-slate-100 text-slate-700 ring-slate-500/25" },
};

export function levelLabel(level: DeviationLevel): string {
  return LEVELS[level]?.label ?? level;
}

export function tierLabel(tier: RiskTier): string {
  return TIERS[tier]?.label ?? tier;
}

export interface FindingGroup {
  level: DeviationLevel;
  findings: FindingOut[];
}

/** Group findings by their effective level (after overrides), most severe group first. */
export function groupFindings(findings: FindingOut[]): FindingGroup[] {
  return SEVERITY_ORDER.map((level) => ({
    level,
    findings: findings.filter((f) => f.effective_level === level),
  })).filter((group) => group.findings.length > 0);
}

/** Count of findings that still need a decision (pending or escalated). */
export function openFindingCount(findings: FindingOut[]): number {
  return findings.filter((f) => f.decision_state === "pending" || f.decision_state === "escalated").length;
}
