import { Fragment, useEffect, useMemo, useState, type FormEvent } from "react";
import { errorMessage } from "../api/errors";
import { usePlaybook, usePlaybookVersion, usePlaybookVersions, usePublishPlaybook } from "../api/hooks";
import type { PlaybookClauseIn, PlaybookClauseOut, PlaybookOut, PlaybookVersionSummary } from "../api/types";
import { useAuth } from "../auth/context";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Card, CardHeader, PageHeader } from "../components/Card";
import { FormField, inputClass, invalidInputClass } from "../components/Form";
import { ErrorBlock, LoadingBlock } from "../components/States";
import { formatDateTime } from "../lib/format";
import { canPublishPlaybook } from "../lib/permissions";
import { splitList, validatePublish, type FieldErrors, type PublishForm } from "../lib/validation";

export function PlaybookPage() {
  const { user } = useAuth();
  const current = usePlaybook();
  const versions = usePlaybookVersions();
  const [viewId, setViewId] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const viewingOther = Boolean(viewId && current.data && viewId !== current.data.id);
  const viewed = usePlaybookVersion(viewingOther ? viewId : null);

  if (current.isPending) return <LoadingBlock label="Loading playbook…" />;
  if (current.isError) {
    return <ErrorBlock title="Couldn't load the playbook" error={current.error} onRetry={() => void current.refetch()} />;
  }

  const playbook = viewingOther ? viewed.data : current.data;
  const mayPublish = canPublishPlaybook(user);

  return (
    <>
      <PageHeader
        title="Clause playbook"
        subtitle="Northfield's preferred, fallback and red-flag positions. Every review records the version it used."
        actions={
          mayPublish &&
          !editing && (
            <Button
              onClick={() => {
                setViewId(null);
                setEditing(true);
              }}
            >
              Edit and publish new version
            </Button>
          )
        }
      />

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
        <div className="min-w-0">
          {editing ? (
            <PlaybookEditor
              base={current.data}
              existingLabels={(versions.data ?? []).map((v) => v.version_label)}
              onDone={() => setEditing(false)}
            />
          ) : viewingOther && viewed.isPending ? (
            <LoadingBlock label="Loading version…" />
          ) : viewingOther && viewed.isError ? (
            <ErrorBlock title="Couldn't load this version" error={viewed.error} />
          ) : playbook ? (
            <ClauseTable playbook={playbook} />
          ) : null}
        </div>

        <VersionList
          versions={versions.data}
          loading={versions.isPending}
          error={versions.isError ? versions.error : null}
          selectedId={viewingOther ? viewId : current.data.id}
          onSelect={(id) => {
            setEditing(false);
            setViewId(id === current.data.id ? null : id);
          }}
        />
      </div>
    </>
  );
}

function ClauseTable({ playbook }: { playbook: PlaybookOut }) {
  const [open, setOpen] = useState<Set<string>>(new Set());

  function toggle(id: string) {
    setOpen((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  return (
    <Card>
      <CardHeader
        title={
          <span className="flex flex-wrap items-center gap-2">
            Version {playbook.version_label}
            {playbook.is_current && <Badge className="bg-green-50 text-green-800 ring-green-600/25">Current</Badge>}
          </span>
        }
        description={`Published ${formatDateTime(playbook.published_at)} by ${playbook.published_by?.display_name ?? "system (seed)"}${
          playbook.notes ? ` · ${playbook.notes}` : ""
        }`}
      />
      <div className="overflow-x-auto">
        <table className="min-w-[56rem] divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
            <tr>
              <th scope="col" className="w-52 px-4 py-3">Clause</th>
              <th scope="col" className="px-3 py-3 text-center">Weight</th>
              <th scope="col" className="px-4 py-3 text-green-700">Preferred</th>
              <th scope="col" className="px-4 py-3 text-teal-700">Fallback</th>
              <th scope="col" className="px-4 py-3 text-red-700">Red flag</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 align-top">
            {playbook.clauses.map((clause) => (
              <Fragment key={clause.id}>
                <tr>
                  <td className="px-4 py-3">
                    <span className="font-mono text-xs text-slate-500">{clause.code}</span>
                    <div className="font-medium text-slate-900">{clause.name}</div>
                    <button
                      type="button"
                      aria-expanded={open.has(clause.id)}
                      onClick={() => toggle(clause.id)}
                      className="mt-1 text-xs font-medium text-indigo-700 hover:text-indigo-900"
                    >
                      {open.has(clause.id) ? "Hide details" : "Details"}
                    </button>
                  </td>
                  <td className="px-3 py-3 text-center tabular-nums text-slate-800">{clause.weight}</td>
                  <td className="px-4 py-3 text-slate-700">{clause.preferred}</td>
                  <td className="px-4 py-3 text-slate-700">{clause.fallback}</td>
                  <td className="px-4 py-3 text-slate-700">{clause.red_flag}</td>
                </tr>
                {open.has(clause.id) && (
                  <tr className="bg-slate-50/60">
                    <td colSpan={5} className="px-4 py-3">
                      <ClauseDetails clause={clause} />
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

function ClauseDetails({ clause }: { clause: PlaybookClauseOut }) {
  return (
    <dl className="grid gap-3 text-sm md:grid-cols-3">
      <div className="md:col-span-3">
        <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">Definition (what the AI looks for)</dt>
        <dd className="mt-0.5 text-slate-700">{clause.definition}</dd>
      </div>
      <div>
        <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">Keywords</dt>
        <dd className="mt-1 flex flex-wrap gap-1">
          {clause.keywords.map((keyword) => (
            <Badge key={keyword}>{keyword}</Badge>
          ))}
        </dd>
      </div>
      <div>
        <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">CUAD categories</dt>
        <dd className="mt-1 flex flex-wrap gap-1">
          {clause.cuad_categories.length ? (
            clause.cuad_categories.map((category) => (
              <Badge key={category} className="bg-indigo-50 text-indigo-800 ring-indigo-600/20">
                {category}
              </Badge>
            ))
          ) : (
            <span className="text-slate-400">—</span>
          )}
        </dd>
      </div>
      {clause.when_missing && (
        <div>
          <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">If the clause is missing</dt>
          <dd className="mt-0.5 text-slate-700">
            {clause.when_missing === "compliant" ? "Treated as compliant (absence is preferred)" : "Flagged as missing"}
          </dd>
        </div>
      )}
    </dl>
  );
}

function VersionList({ versions, loading, error, selectedId, onSelect }: {
  versions: PlaybookVersionSummary[] | undefined;
  loading: boolean;
  error: unknown;
  selectedId: string | null;
  onSelect(id: string): void;
}) {
  return (
    <Card>
      <CardHeader title="Versions" />
      {loading ? (
        <LoadingBlock />
      ) : error ? (
        <div className="p-3">
          <ErrorBlock error={error} />
        </div>
      ) : (
        <ul className="divide-y divide-slate-100">
          {(versions ?? []).map((version) => (
            <li key={version.id}>
              <button
                type="button"
                onClick={() => onSelect(version.id)}
                aria-current={selectedId === version.id}
                className={`w-full px-4 py-3 text-left hover:bg-slate-50 ${selectedId === version.id ? "bg-indigo-50/60" : ""}`}
              >
                <span className="flex items-center justify-between gap-2">
                  <span className="font-medium text-slate-900">v{version.version_label}</span>
                  {version.is_current && <Badge className="bg-green-50 text-green-800 ring-green-600/25">Current</Badge>}
                </span>
                <span className="mt-0.5 block text-xs text-slate-500">
                  {formatDateTime(version.published_at)} · {version.published_by?.display_name ?? "seed"}
                </span>
                <span className="mt-0.5 block text-xs text-slate-500">
                  {version.clause_count} clauses · used by {version.review_count} review{version.review_count === 1 ? "" : "s"}
                </span>
                {version.notes && <span className="mt-1 block text-xs text-slate-600">{version.notes}</span>}
              </button>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

interface ClauseDraft {
  clause: PlaybookClauseIn;
  keywordsText: string;
  categoriesText: string;
}

function toDraft(clause: PlaybookClauseOut): ClauseDraft {
  // Keep any fields the API returns beyond the contract, so they round-trip on publish.
  const { id: _id, ...rest } = clause;
  return { clause: rest, keywordsText: clause.keywords.join(", "), categoriesText: clause.cuad_categories.join(", ") };
}

function fromDraft(draft: ClauseDraft): PlaybookClauseIn {
  return {
    ...draft.clause,
    name: draft.clause.name.trim(),
    definition: draft.clause.definition.trim(),
    preferred: draft.clause.preferred.trim(),
    fallback: draft.clause.fallback.trim(),
    red_flag: draft.clause.red_flag.trim(),
    keywords: splitList(draft.keywordsText),
    cuad_categories: splitList(draft.categoriesText),
  };
}

function nextVersionLabel(label: string): string {
  const match = /^(\d+)\.(\d+)$/.exec(label.trim());
  return match ? `${match[1]}.${Number(match[2]) + 1}` : "";
}

function PlaybookEditor({ base, existingLabels, onDone }: {
  base: PlaybookOut;
  existingLabels: string[];
  onDone(): void;
}) {
  const [drafts, setDrafts] = useState<ClauseDraft[]>(() => base.clauses.map(toDraft));
  const [publishing, setPublishing] = useState(false);
  // Both sides go through the same toDraft/fromDraft path, so key order matches and string comparison is safe.
  const original = useMemo(() => base.clauses.map((c) => JSON.stringify(fromDraft(toDraft(c)))), [base]);
  const clauses = drafts.map(fromDraft);
  const changed = clauses.filter((clause, index) => JSON.stringify(clause) !== original[index]).length;

  function update(index: number, patch: Partial<PlaybookClauseIn>) {
    setDrafts((current) =>
      current.map((draft, i) => (i === index ? { ...draft, clause: { ...draft.clause, ...patch } } : draft)),
    );
  }

  function updateText(index: number, key: "keywordsText" | "categoriesText", value: string) {
    setDrafts((current) => current.map((draft, i) => (i === index ? { ...draft, [key]: value } : draft)));
  }

  return (
    <div className="space-y-4">
      <Card className="flex flex-wrap items-center justify-between gap-3 p-4">
        <div>
          <p className="font-medium text-slate-900">Editing a new version based on v{base.version_label}</p>
          <p className="text-sm text-slate-600">
            {changed === 0 ? "No changes yet." : `${changed} clause${changed === 1 ? "" : "s"} changed.`} Earlier reviews keep
            the version they used.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={onDone}>
            Cancel
          </Button>
          <Button onClick={() => setPublishing(true)} disabled={changed === 0}>
            Publish…
          </Button>
        </div>
      </Card>

      {drafts.map((draft, index) => {
        const c = draft.clause;
        const id = `clause-${c.code}`;
        return (
          <Card key={c.code} className="p-4 sm:p-5">
            <div className="grid gap-4 sm:grid-cols-[1fr_8rem]">
              <FormField id={`${id}-name`} label={`${c.code} · Clause name`} required>
                <input
                  id={`${id}-name`}
                  value={c.name}
                  onChange={(event) => update(index, { name: event.target.value })}
                  className={inputClass}
                />
              </FormField>
              <FormField id={`${id}-weight`} label="Weight (1-5)" required>
                <select
                  id={`${id}-weight`}
                  value={c.weight}
                  onChange={(event) => update(index, { weight: Number(event.target.value) })}
                  className={inputClass}
                >
                  {[1, 2, 3, 4, 5].map((w) => (
                    <option key={w} value={w}>
                      {w}
                    </option>
                  ))}
                </select>
              </FormField>
            </div>
            <div className="mt-4 grid gap-4 md:grid-cols-3">
              <FormField id={`${id}-preferred`} label="Preferred" required>
                <textarea
                  id={`${id}-preferred`}
                  rows={3}
                  value={c.preferred}
                  onChange={(event) => update(index, { preferred: event.target.value })}
                  className={inputClass}
                />
              </FormField>
              <FormField id={`${id}-fallback`} label="Acceptable fallback" required>
                <textarea
                  id={`${id}-fallback`}
                  rows={3}
                  value={c.fallback}
                  onChange={(event) => update(index, { fallback: event.target.value })}
                  className={inputClass}
                />
              </FormField>
              <FormField id={`${id}-red`} label="Red flag" required>
                <textarea
                  id={`${id}-red`}
                  rows={3}
                  value={c.red_flag}
                  onChange={(event) => update(index, { red_flag: event.target.value })}
                  className={inputClass}
                />
              </FormField>
            </div>
            <details className="group mt-4">
              <summary className="text-sm font-medium text-indigo-700 hover:text-indigo-900">
                <span className="mr-1 inline-block transition-transform group-open:rotate-90" aria-hidden="true">▸</span>
                Definition, keywords and CUAD categories
              </summary>
              <div className="mt-3 grid gap-4">
                <FormField id={`${id}-definition`} label="Definition (what the AI looks for)">
                  <textarea
                    id={`${id}-definition`}
                    rows={3}
                    value={c.definition}
                    onChange={(event) => update(index, { definition: event.target.value })}
                    className={inputClass}
                  />
                </FormField>
                <div className="grid gap-4 md:grid-cols-2">
                  <FormField id={`${id}-keywords`} label="Keywords" hint="Comma-separated. Used to find candidate passages.">
                    <input
                      id={`${id}-keywords`}
                      value={draft.keywordsText}
                      onChange={(event) => updateText(index, "keywordsText", event.target.value)}
                      className={inputClass}
                    />
                  </FormField>
                  <FormField id={`${id}-cuad`} label="CUAD categories" hint="Comma-separated. Used by the accuracy evaluation.">
                    <input
                      id={`${id}-cuad`}
                      value={draft.categoriesText}
                      onChange={(event) => updateText(index, "categoriesText", event.target.value)}
                      className={inputClass}
                    />
                  </FormField>
                </div>
                {c.when_missing !== undefined && (
                  <FormField id={`${id}-missing`} label="If the clause is missing">
                    <select
                      id={`${id}-missing`}
                      value={c.when_missing}
                      onChange={(event) => update(index, { when_missing: event.target.value as "flag" | "compliant" })}
                      className={`${inputClass} md:w-80`}
                    >
                      <option value="flag">Flag as missing (DM)</option>
                      <option value="compliant">Treat as compliant (absence is preferred)</option>
                    </select>
                  </FormField>
                )}
              </div>
            </details>
          </Card>
        );
      })}

      {publishing && (
        <PublishDialog
          clauses={clauses}
          baseLabel={base.version_label}
          existingLabels={existingLabels}
          onClose={() => setPublishing(false)}
          onPublished={onDone}
        />
      )}
    </div>
  );
}

function PublishDialog({ clauses, baseLabel, existingLabels, onClose, onPublished }: {
  clauses: PlaybookClauseIn[];
  baseLabel: string;
  existingLabels: string[];
  onClose(): void;
  onPublished(): void;
}) {
  const publish = usePublishPlaybook();
  const [form, setForm] = useState<PublishForm>({ version_label: nextVersionLabel(baseLabel), notes: "" });
  const [errors, setErrors] = useState<FieldErrors<keyof PublishForm>>({});
  const [clauseErrors, setClauseErrors] = useState<string[]>([]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape" && !publish.isPending) onClose();
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose, publish.isPending]);

  function submit(event: FormEvent) {
    event.preventDefault();
    const result = validatePublish(form, clauses, existingLabels);
    setErrors(result.form);
    setClauseErrors(result.clauses);
    if (Object.values(result.form).some(Boolean) || result.clauses.length > 0) return;
    publish.mutate(
      { version_label: form.version_label.trim(), notes: form.notes.trim(), clauses },
      { onSuccess: onPublished },
    );
  }

  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/40 p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="publish-title"
        className="w-full max-w-md rounded-lg bg-white p-5 shadow-xl ring-1 ring-slate-200"
      >
        <h2 id="publish-title" className="text-lg font-semibold text-slate-900">
          Publish playbook version
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          New reviews use this version from now on. Existing reviews keep the version they were run with.
        </p>
        <form onSubmit={submit} noValidate className="mt-4 space-y-4">
          <FormField id="version_label" label="Version label" required error={errors.version_label}>
            <input
              id="version_label"
              autoFocus
              value={form.version_label}
              onChange={(event) => {
                setForm((f) => ({ ...f, version_label: event.target.value }));
                setErrors((e) => ({ ...e, version_label: undefined }));
              }}
              aria-invalid={Boolean(errors.version_label)}
              className={`${inputClass} ${errors.version_label ? invalidInputClass : ""}`}
            />
          </FormField>
          <FormField id="version_notes" label="What changed" hint="Shown in the version history and the audit log.">
            <textarea
              id="version_notes"
              rows={3}
              value={form.notes}
              onChange={(event) => setForm((f) => ({ ...f, notes: event.target.value }))}
              className={inputClass}
            />
          </FormField>
          {clauseErrors.length > 0 && (
            <ul role="alert" className="list-disc space-y-1 rounded-md bg-red-50 py-2 pl-8 pr-3 text-sm text-red-800 ring-1 ring-red-200">
              {clauseErrors.map((message) => (
                <li key={message}>{message}</li>
              ))}
            </ul>
          )}
          {publish.isError && (
            <p role="alert" className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-800 ring-1 ring-red-200">
              {errorMessage(publish.error)}
            </p>
          )}
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={onClose} disabled={publish.isPending}>
              Cancel
            </Button>
            <Button type="submit" disabled={publish.isPending}>
              {publish.isPending ? "Publishing…" : "Publish"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
