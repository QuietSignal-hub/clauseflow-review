import { useId, useState, type FormEvent } from "react";
import { errorMessage } from "../../api/errors";
import type { CompleteIn, ReviewOutcome, ReviewOut } from "../../api/types";
import { Button } from "../../components/Button";
import { Card, CardHeader } from "../../components/Card";
import { inputClass } from "../../components/Form";
import { formatDateTime } from "../../lib/format";
import { openFindingCount } from "../../lib/levels";

interface Props {
  review: ReviewOut;
  isCounsel: boolean;
  onComplete(input: CompleteIn): Promise<unknown>;
}

export function CompletePanel({ review, isCounsel, onComplete }: Props) {
  const ids = useId();
  const [outcome, setOutcome] = useState<ReviewOutcome | "">("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const total = review.findings.length;
  const open = openFindingCount(review.findings);

  if (review.status === "completed") {
    return (
      <Card>
        <CardHeader title="Review completed" />
        <div className="space-y-2 p-4 text-sm sm:p-5">
          <p className="text-base font-semibold text-slate-900">
            {review.outcome === "approve" ? "Approved" : "Negotiate with the supplier"}
          </p>
          {review.outcome_notes && <p className="whitespace-pre-wrap text-slate-700">{review.outcome_notes}</p>}
          <p className="text-slate-500">
            Decided by {review.decided_by?.display_name ?? "—"} · {formatDateTime(review.decided_at)}
          </p>
        </div>
      </Card>
    );
  }

  if (!review.permissions.can_decide) {
    const escalated = review.contract_status === "escalated" || review.risk_tier === "High";
    return (
      <Card className="p-4 text-sm text-slate-700 sm:p-5">
        <p className="font-medium text-slate-900">Read-only for your role</p>
        <p className="mt-1">
          {escalated && !isCounsel
            ? "High-risk and escalated contracts are decided by Senior Counsel."
            : "You can read this review, but decisions are made by contract managers and senior counsel."}
        </p>
      </Card>
    );
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!outcome) {
      setError("Choose Approve or Negotiate.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await onComplete({ outcome, notes: notes.trim() || null });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  const decided = total - open;

  return (
    <Card>
      <CardHeader
        title="Complete the review"
        description={`${decided} of ${total} findings decided.`}
      />
      <form onSubmit={submit} className="space-y-4 p-4 sm:p-5">
        <div className="h-2 w-full rounded-full bg-slate-100" aria-hidden="true">
          <div className="h-2 rounded-full bg-indigo-600" style={{ width: `${total ? (decided / total) * 100 : 0}%` }} />
        </div>
        {open > 0 && (
          <p className="text-sm text-slate-600">
            Decide every finding first ({open} left). Escalated findings need Senior Counsel.
          </p>
        )}
        <fieldset disabled={!review.permissions.can_complete || submitting}>
          <legend className="text-sm font-medium text-slate-800">Outcome</legend>
          <div className="mt-2 grid gap-2 sm:grid-cols-2">
            {(
              [
                ["approve", "Approve", "Terms are acceptable as reviewed."],
                ["negotiate", "Negotiate", "Send the negotiation points to procurement."],
              ] as const
            ).map(([value, label, help]) => (
              <label
                key={value}
                className={`flex cursor-pointer items-start gap-2 rounded-md p-3 ring-1 ${
                  outcome === value ? "bg-indigo-50 ring-indigo-500" : "ring-slate-200"
                } has-[:disabled]:cursor-not-allowed has-[:disabled]:opacity-60`}
              >
                <input
                  type="radio"
                  name={`${ids}-outcome`}
                  value={value}
                  checked={outcome === value}
                  onChange={() => {
                    setOutcome(value);
                    setError(null);
                  }}
                  className="mt-1 h-4 w-4 text-indigo-600 focus:ring-indigo-600"
                />
                <span>
                  <span className="block font-medium text-slate-900">{label}</span>
                  <span className="block text-sm text-slate-600">{help}</span>
                </span>
              </label>
            ))}
          </div>
          <label htmlFor={`${ids}-notes`} className="mt-4 block text-sm font-medium text-slate-800">
            Notes <span className="font-normal text-slate-500">(optional)</span>
          </label>
          <textarea
            id={`${ids}-notes`}
            rows={3}
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            className={`${inputClass} mt-1`}
          />
        </fieldset>
        {error && (
          <p role="alert" className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-800 ring-1 ring-red-200">
            {error}
          </p>
        )}
        <Button type="submit" disabled={!review.permissions.can_complete || submitting} className="w-full sm:w-auto">
          {submitting ? "Saving…" : "Complete review"}
        </Button>
      </form>
    </Card>
  );
}
