import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { errorMessage } from "../api/errors";
import { useContract, useUploadVersion } from "../api/hooks";
import type { ContractDetail } from "../api/types";
import { useAuth } from "../auth/context";
import { ContractStatusBadge, ReviewStatusBadge, TierBadge } from "../components/Badge";
import { Button, LinkButton } from "../components/Button";
import { Card, CardHeader, Field, PageHeader } from "../components/Card";
import { FileDrop } from "../components/FileDrop";
import { ErrorBlock, InlineError, LoadingBlock, Spinner } from "../components/States";
import { formatBytes, formatCurrency, formatDateTime } from "../lib/format";
import { QUEUES } from "../lib/levels";
import { canUpload, canViewReviews } from "../lib/permissions";
import { validateUploadFile } from "../lib/validation";

export function ContractDetailPage() {
  const { id = "" } = useParams();
  const { user } = useAuth();
  const contract = useContract(id);

  if (contract.isPending) return <LoadingBlock label="Loading contract…" />;
  if (contract.isError) {
    return <ErrorBlock title="Couldn't load this contract" error={contract.error} onRetry={() => void contract.refetch()} />;
  }

  const c = contract.data;
  const latest = c.versions[0];
  const showReviewLinks = canViewReviews(user);

  return (
    <>
      <nav className="mb-2 text-sm">
        <Link to="/contracts" className="text-slate-500 hover:text-slate-800">
          ← Contracts
        </Link>
      </nav>
      <PageHeader
        title={c.supplier_name}
        subtitle={
          <span className="flex flex-wrap items-center gap-2">
            <span>
              {c.contract_type} · {c.category}
            </span>
            <ContractStatusBadge status={c.status} />
            {c.risk_tier && <TierBadge tier={c.risk_tier} score={c.risk_score} />}
          </span>
        }
        actions={
          showReviewLinks &&
          c.latest_review_id &&
          c.status !== "processing" && <LinkButton to={`/reviews/${c.latest_review_id}`}>Open review</LinkButton>
        }
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <StatusCard contract={c} />

          <Card>
            <CardHeader title="Versions" description="Each upload gets its own AI review." />
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
                  <tr>
                    <th scope="col" className="px-4 py-3">Version</th>
                    <th scope="col" className="px-4 py-3">File</th>
                    <th scope="col" className="px-4 py-3">Pages</th>
                    <th scope="col" className="px-4 py-3">Uploaded</th>
                    <th scope="col" className="px-4 py-3">Review</th>
                    {showReviewLinks && <th scope="col" className="px-4 py-3"><span className="sr-only">Open</span></th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {c.versions.map((version) => (
                    <tr key={version.id}>
                      <td className="whitespace-nowrap px-4 py-3 font-medium text-slate-900">v{version.version_no}</td>
                      <td className="px-4 py-3">
                        <div className="max-w-[16rem] truncate text-slate-800" title={version.filename}>
                          {version.filename}
                        </div>
                        <div className="text-xs text-slate-500">{formatBytes(version.size_bytes)}</div>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 tabular-nums text-slate-700">{version.page_count}</td>
                      <td className="whitespace-nowrap px-4 py-3 text-slate-700">
                        <div>{version.uploaded_by.display_name}</div>
                        <div className="text-xs text-slate-500">{formatDateTime(version.uploaded_at)}</div>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3">
                        {version.review ? (
                          <span className="flex flex-wrap items-center gap-1.5">
                            <ReviewStatusBadge status={version.review.status} />
                            {version.review.risk_tier && (
                              <TierBadge tier={version.review.risk_tier} score={version.review.risk_score} />
                            )}
                          </span>
                        ) : (
                          <span className="text-slate-400">—</span>
                        )}
                      </td>
                      {showReviewLinks && (
                        <td className="whitespace-nowrap px-4 py-3 text-right">
                          {version.review && version.review.status !== "processing" && (
                            <Link to={`/reviews/${version.review.id}`} className="font-medium text-indigo-700 hover:text-indigo-900">
                              Open
                            </Link>
                          )}
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>

        <div className="space-y-6">
          <Card className="p-4 sm:p-5">
            <dl className="grid grid-cols-2 gap-4">
              <Field label="Estimated value">{formatCurrency(c.estimated_value)}</Field>
              <Field label="Current version">v{c.latest_version_no}</Field>
              <Field label="Queue">{c.queue ? QUEUES[c.queue] : "—"}</Field>
              <Field label="Risk score">{c.risk_score ?? "—"}</Field>
              <Field label="Uploaded by">{c.uploaded_by.display_name}</Field>
              <Field label="Last updated">{formatDateTime(c.updated_at)}</Field>
            </dl>
            {latest?.review?.error && c.status === "failed" && (
              <p className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-800 ring-1 ring-red-200">{latest.review.error}</p>
            )}
          </Card>
          {canUpload(user) && <RevisedVersionCard contract={c} />}
        </div>
      </div>
    </>
  );
}

const STEPS = ["Uploaded", "AI review", "Human review", "Decision"] as const;

function StatusCard({ contract }: { contract: ContractDetail }) {
  const { status } = contract;
  // Index of the step currently in progress (STEPS.length = everything done).
  const current =
    status === "processing" || status === "failed"
      ? 1
      : status === "in_review" || status === "escalated"
        ? 2
        : 4;
  const humanLabel = status === "escalated" ? "Senior counsel review" : "Contract manager review";
  const decisionLabel = status === "approved" ? "Approved" : status === "negotiate" ? "Negotiate" : "Decision";

  return (
    <Card className="p-4 sm:p-5">
      <ol className="grid gap-3 sm:grid-cols-4">
        {STEPS.map((step, index) => {
          const label = index === 2 ? humanLabel : index === 3 ? decisionLabel : step;
          const done = index < current;
          const active = index === current;
          const failed = status === "failed" && index === 1;
          return (
            <li key={step} className="flex items-center gap-2 sm:flex-col sm:items-start">
              <span
                className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-semibold ${
                  failed
                    ? "bg-red-600 text-white"
                    : done
                      ? "bg-indigo-600 text-white"
                      : active
                        ? "bg-white text-indigo-700 ring-2 ring-indigo-600"
                        : "bg-slate-100 text-slate-500"
                }`}
              >
                {failed ? "!" : done ? "✓" : index + 1}
              </span>
              <span className={`text-sm ${active || done ? "font-medium text-slate-900" : "text-slate-500"}`}>
                {label}
              </span>
            </li>
          );
        })}
      </ol>

      {status === "processing" && (
        <div role="status" className="mt-4 flex items-center gap-3 rounded-md bg-indigo-50 p-3 text-sm text-indigo-900">
          <Spinner className="h-4 w-4" />
          The AI is reading the contract and comparing each clause to the playbook. This page updates by itself.
        </div>
      )}
      {status === "failed" && (
        <p className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-800 ring-1 ring-red-200">
          The review failed. Upload the file again, or check the server logs.
        </p>
      )}
      {(status === "approved" || status === "negotiate") && (
        <div className="mt-4 rounded-md bg-slate-50 p-3 text-sm ring-1 ring-slate-200">
          <p className="font-medium text-slate-900">
            Outcome: {status === "approved" ? "Approved" : "Negotiate with the supplier"}
          </p>
          {contract.outcome_notes && <p className="mt-1 whitespace-pre-wrap text-slate-700">{contract.outcome_notes}</p>}
        </div>
      )}
    </Card>
  );
}

function RevisedVersionCard({ contract }: { contract: ContractDetail }) {
  const { config } = useAuth();
  const upload = useUploadVersion(contract.id);
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const busy = upload.isPending || contract.status === "processing";

  function submit() {
    const problem = validateUploadFile(file, config.max_upload_mb);
    setError(problem);
    if (problem || !file) return;
    upload.mutate(file, { onSuccess: () => setFile(null) });
  }

  return (
    <Card>
      <CardHeader
        title="Upload revised version"
        description="After negotiation, upload the supplier's new draft. It gets a fresh review you can compare with this one."
      />
      <div className="space-y-3 p-4 sm:p-5">
        <FileDrop
          file={file}
          onFile={(next) => {
            setFile(next);
            setError(next ? validateUploadFile(next, config.max_upload_mb) : null);
          }}
          maxMb={config.max_upload_mb}
          error={error}
          disabled={busy}
        />
        <InlineError message={upload.isError ? errorMessage(upload.error) : null} />
        <Button onClick={submit} disabled={busy || !file} className="w-full">
          {upload.isPending ? "Uploading…" : `Upload as v${contract.latest_version_no + 1}`}
        </Button>
      </div>
    </Card>
  );
}
