import type { ReactNode } from "react";
import type { ContractStatus, DecisionState, DeviationLevel, ReviewStatus, RiskTier } from "../api/types";
import { CONTRACT_STATUS, DECISION_STATE, LEVELS, REVIEW_STATUS, TIERS } from "../lib/levels";

interface BadgeProps {
  className?: string;
  title?: string;
  children: ReactNode;
}

export function Badge({ className = "bg-slate-100 text-slate-700 ring-slate-500/20", title, children }: BadgeProps) {
  return (
    <span
      title={title}
      className={`inline-flex items-center whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${className}`}
    >
      {children}
    </span>
  );
}

export function LevelBadge({ level, prefix }: { level: DeviationLevel; prefix?: string }) {
  const style = LEVELS[level];
  return (
    <Badge className={style.badge} title={`${level}: ${style.meaning}`}>
      {prefix ? `${prefix} ` : ""}
      {style.label}
      <span className="ml-1 opacity-60">{level}</span>
    </Badge>
  );
}

export function TierBadge({ tier, score }: { tier: RiskTier | null; score?: number | null }) {
  if (!tier) return <span className="text-sm text-slate-400">—</span>;
  const style = TIERS[tier];
  return (
    <Badge className={style.badge}>
      {style.label}
      {score !== null && score !== undefined && <span className="ml-1 opacity-70">· {score}</span>}
    </Badge>
  );
}

export function ContractStatusBadge({ status }: { status: ContractStatus }) {
  const style = CONTRACT_STATUS[status] ?? { label: status, badge: "" };
  return <Badge className={style.badge}>{style.label}</Badge>;
}

export function ReviewStatusBadge({ status }: { status: ReviewStatus }) {
  const style = REVIEW_STATUS[status] ?? { label: status, badge: "" };
  return <Badge className={style.badge}>{style.label}</Badge>;
}

export function DecisionStateBadge({ state }: { state: DecisionState }) {
  const style = DECISION_STATE[state] ?? { label: state, badge: "" };
  return <Badge className={style.badge}>{style.label}</Badge>;
}
