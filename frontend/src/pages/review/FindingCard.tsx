import { useState } from "react";
import type { DecisionIn, DecisionOut, FindingOut } from "../../api/types";
import { Badge, DecisionStateBadge, LevelBadge } from "../../components/Badge";
import { formatDateTime, formatPercent } from "../../lib/format";
import { LEVELS, levelLabel } from "../../lib/levels";
import { DecisionControls } from "./DecisionControls";

interface Props {
  finding: FindingOut;
  canDecide: boolean;
  canEscalate: boolean;
  selected: boolean;
  onShowInDocument(): void;
  onDecide(input: DecisionIn): Promise<unknown>;
}

export function FindingCard({ finding, canDecide, canEscalate, selected, onShowInDocument, onDecide }: Props) {
  const [changing, setChanging] = useState(false);
  const overridden = finding.decision_state === "overridden" && finding.effective_level !== finding.deviation_level;
  const decided = finding.decision_state === "accepted" || finding.decision_state === "overridden";
  const showControls = canDecide && (!decided || changing);

  return (
    <article
      id={`finding-${finding.id}`}
      className={`rounded-lg border-l-4 bg-white p-4 shadow-sm ring-1 ${LEVELS[finding.effective_level].border} ${
        selected ? "ring-2 ring-indigo-500" : "ring-slate-200"
      }`}
    >
      <header className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h3 className="font-semibold text-slate-900">
            <span className="mr-1.5 font-mono text-sm text-slate-500">{finding.clause_code}</span>
            {finding.clause_name}
          </h3>
          <p className="text-xs text-slate-500">Weight {finding.weight} of 5</p>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <LevelBadge level={finding.deviation_level} prefix={overridden ? "AI:" : undefined} />
          {overridden && (
            <>
              <span aria-hidden="true" className="text-slate-400">→</span>
              <LevelBadge level={finding.effective_level} prefix="Reviewer:" />
            </>
          )}
          <DecisionStateBadge state={finding.decision_state} />
        </div>
      </header>

      <p className="mt-3 text-slate-800">{finding.rationale}</p>

      {finding.negotiation_point && (
        <div className="mt-3 rounded-md bg-indigo-50 px-3 py-2 text-sm text-indigo-950">
          <span className="font-medium">Ask the supplier: </span>
          {finding.negotiation_point}
        </div>
      )}

      {finding.source_text ? (
        <figure className="mt-3">
          <blockquote className="border-l-2 border-slate-300 pl-3 text-sm italic text-slate-700">
            “{finding.source_text}”
          </blockquote>
          <figcaption className="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-500">
            {finding.page_no !== null ? (
              <button
                type="button"
                onClick={onShowInDocument}
                className="rounded font-medium text-indigo-700 underline underline-offset-2 hover:text-indigo-900"
              >
                Page {finding.page_no}
              </button>
            ) : (
              <span>Page unknown</span>
            )}
            {finding.confidence !== null && <span>· Confidence {formatPercent(finding.confidence)}</span>}
            {finding.verified ? (
              <Badge className="bg-green-50 text-green-800 ring-green-600/20" title="Found word for word in the contract">
                Verified quote
              </Badge>
            ) : null}
            {finding.needs_human_check && (
              <Badge
                className="bg-amber-50 text-amber-900 ring-amber-600/30"
                title="The quote couldn't be verified word for word, or the AI's confidence is low. Check the contract text."
              >
                Needs human check
              </Badge>
            )}
          </figcaption>
        </figure>
      ) : (
        <p className="mt-3 text-sm text-slate-500">
          No clause text found in the contract.
          {finding.needs_human_check && (
            <Badge className="ml-2 bg-amber-50 text-amber-900 ring-amber-600/30">Needs human check</Badge>
          )}
        </p>
      )}

      <details className="group mt-3 rounded-md bg-slate-50 px-3 py-2 text-sm">
        <summary className="flex items-center gap-1 font-medium text-slate-700">
          <span className="transition-transform group-open:rotate-90" aria-hidden="true">▸</span>
          Playbook rule
        </summary>
        <dl className="mt-2 space-y-2">
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-green-700">Preferred</dt>
            <dd className="text-slate-700">{finding.playbook_rule.preferred}</dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-teal-700">Acceptable fallback</dt>
            <dd className="text-slate-700">{finding.playbook_rule.fallback}</dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-red-700">Red flag</dt>
            <dd className="text-slate-700">{finding.playbook_rule.red_flag}</dd>
          </div>
        </dl>
      </details>

      {finding.decisions.length > 0 && (
        <div className="mt-3">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Decision history</h4>
          <ol className="mt-1 space-y-1.5 text-sm">
            {finding.decisions.map((decision) => (
              <DecisionEntry key={decision.id} decision={decision} />
            ))}
          </ol>
        </div>
      )}

      {canDecide && decided && !changing && (
        <button
          type="button"
          onClick={() => setChanging(true)}
          className="mt-3 text-sm font-medium text-indigo-700 hover:text-indigo-900"
        >
          Change decision
        </button>
      )}
      {showControls && (
        <DecisionControls
          canEscalate={canEscalate}
          onDecide={async (input) => {
            await onDecide(input);
            setChanging(false);
          }}
        />
      )}
    </article>
  );
}

function DecisionEntry({ decision }: { decision: DecisionOut }) {
  const label =
    decision.action === "accept"
      ? "Accepted"
      : decision.action === "override"
        ? `Overrode to ${decision.override_level ? `${levelLabel(decision.override_level)} (${decision.override_level})` : "another level"}`
        : "Escalated to senior counsel";
  return (
    <li className="text-slate-700">
      <span className="font-medium text-slate-900">{label}</span> by {decision.decided_by.display_name}
      <span className="text-slate-500"> · {formatDateTime(decision.decided_at)}</span>
      {decision.reason && <p className="mt-0.5 whitespace-pre-wrap text-slate-600">“{decision.reason}”</p>}
    </li>
  );
}
