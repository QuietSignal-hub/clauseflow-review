import { useId, useState, type FormEvent } from "react";
import { errorMessage } from "../../api/errors";
import type { DecisionIn, DeviationLevel } from "../../api/types";
import { Button } from "../../components/Button";
import { inputClass, invalidInputClass } from "../../components/Form";
import { ALL_LEVELS, LEVELS } from "../../lib/levels";
import { hasErrors, validateOverride, type FieldErrors, type OverrideForm } from "../../lib/validation";

interface Props {
  /** Counsel decides escalations, so the Escalate action is hidden for Counsel. */
  canEscalate: boolean;
  onDecide(input: DecisionIn): Promise<unknown>;
  disabled?: boolean;
}

type Mode = "idle" | "override" | "escalate";

/** Accept / Override (level + reason required) / Escalate for one finding. */
export function DecisionControls({ canEscalate, onDecide, disabled = false }: Props) {
  const ids = useId();
  const [mode, setMode] = useState<Mode>("idle");
  const [form, setForm] = useState<OverrideForm>({ override_level: "", reason: "" });
  const [escalateReason, setEscalateReason] = useState("");
  const [errors, setErrors] = useState<FieldErrors<keyof OverrideForm>>({});
  const [submitting, setSubmitting] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const busy = disabled || submitting;

  async function submit(input: DecisionIn) {
    setSubmitting(true);
    setApiError(null);
    try {
      await onDecide(input);
      setMode("idle");
      setForm({ override_level: "", reason: "" });
      setEscalateReason("");
      setErrors({});
    } catch (error) {
      setApiError(errorMessage(error));
    } finally {
      setSubmitting(false);
    }
  }

  function submitOverride(event: FormEvent) {
    event.preventDefault();
    const nextErrors = validateOverride(form);
    setErrors(nextErrors);
    if (hasErrors(nextErrors) || !form.override_level) return;
    void submit({ action: "override", override_level: form.override_level, reason: form.reason.trim() });
  }

  function submitEscalate(event: FormEvent) {
    event.preventDefault();
    void submit({ action: "escalate", reason: escalateReason.trim() || null });
  }

  function cancel() {
    setMode("idle");
    setErrors({});
    setApiError(null);
  }

  return (
    <div className="mt-4 border-t border-slate-100 pt-4">
      {mode === "idle" && (
        <div className="flex flex-wrap gap-2">
          <Button variant="success" size="sm" disabled={busy} onClick={() => void submit({ action: "accept" })}>
            {submitting ? "Saving…" : "Accept"}
          </Button>
          <Button variant="secondary" size="sm" disabled={busy} onClick={() => setMode("override")}>
            Override…
          </Button>
          {canEscalate && (
            <Button variant="secondary" size="sm" disabled={busy} onClick={() => setMode("escalate")}>
              Escalate…
            </Button>
          )}
        </div>
      )}

      {mode === "override" && (
        <form onSubmit={submitOverride} noValidate className="space-y-3">
          <div>
            <label htmlFor={`${ids}-level`} className="block text-sm font-medium text-slate-800">
              Corrected level
            </label>
            <select
              id={`${ids}-level`}
              value={form.override_level}
              onChange={(event) => {
                setForm((f) => ({ ...f, override_level: event.target.value as DeviationLevel | "" }));
                setErrors((e) => ({ ...e, override_level: undefined }));
              }}
              aria-invalid={Boolean(errors.override_level)}
              className={`${inputClass} mt-1 ${errors.override_level ? invalidInputClass : ""}`}
              disabled={busy}
            >
              <option value="">Choose…</option>
              {ALL_LEVELS.map((level) => (
                <option key={level} value={level}>
                  {level} · {LEVELS[level].label}
                </option>
              ))}
            </select>
            {errors.override_level && <p className="mt-1 text-sm text-red-700">{errors.override_level}</p>}
          </div>
          <div>
            <label htmlFor={`${ids}-reason`} className="block text-sm font-medium text-slate-800">
              Reason <span className="font-normal text-slate-500">(required, saved in the audit log)</span>
            </label>
            <textarea
              id={`${ids}-reason`}
              rows={3}
              value={form.reason}
              onChange={(event) => {
                setForm((f) => ({ ...f, reason: event.target.value }));
                setErrors((e) => ({ ...e, reason: undefined }));
              }}
              aria-invalid={Boolean(errors.reason)}
              className={`${inputClass} mt-1 ${errors.reason ? invalidInputClass : ""}`}
              disabled={busy}
            />
            {errors.reason && (
              <p role="alert" className="mt-1 text-sm text-red-700">
                {errors.reason}
              </p>
            )}
          </div>
          <div className="flex flex-wrap gap-2">
            <Button type="submit" size="sm" disabled={busy}>
              {submitting ? "Saving…" : "Save override"}
            </Button>
            <Button variant="ghost" size="sm" disabled={submitting} onClick={cancel}>
              Cancel
            </Button>
          </div>
        </form>
      )}

      {mode === "escalate" && (
        <form onSubmit={submitEscalate} className="space-y-3">
          <div>
            <label htmlFor={`${ids}-escalate`} className="block text-sm font-medium text-slate-800">
              Note for senior counsel <span className="font-normal text-slate-500">(optional)</span>
            </label>
            <textarea
              id={`${ids}-escalate`}
              rows={2}
              value={escalateReason}
              onChange={(event) => setEscalateReason(event.target.value)}
              className={`${inputClass} mt-1`}
              disabled={busy}
            />
            <p className="mt-1 text-xs text-slate-500">
              Escalating moves the whole contract to the senior counsel queue.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button type="submit" variant="danger" size="sm" disabled={busy}>
              {submitting ? "Escalating…" : "Escalate to senior counsel"}
            </Button>
            <Button variant="ghost" size="sm" disabled={submitting} onClick={cancel}>
              Cancel
            </Button>
          </div>
        </form>
      )}

      {apiError && (
        <p role="alert" className="mt-3 rounded-md bg-red-50 px-3 py-2 text-sm text-red-800 ring-1 ring-red-200">
          {apiError}
        </p>
      )}
    </div>
  );
}
