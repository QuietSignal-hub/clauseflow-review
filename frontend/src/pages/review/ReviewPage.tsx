import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../../api/client";
import { errorMessage } from "../../api/errors";
import { useCompleteReview, useDecision, useReview } from "../../api/hooks";
import type { FindingOut, ReviewOut, RiskTier } from "../../api/types";
import { useAuth } from "../../auth/context";
import { Badge, ContractStatusBadge, ReviewStatusBadge, TierBadge } from "../../components/Badge";
import { Button, LinkButton } from "../../components/Button";
import { Card, CardHeader, PageHeader } from "../../components/Card";
import { EmptyState, ErrorBlock, LoadingBlock, Spinner } from "../../components/States";
import { formatDateTime } from "../../lib/format";
import { groupFindings, LEVELS, SEVERITY_ORDER, TIERS } from "../../lib/levels";
import { canViewReviews, isCounsel } from "../../lib/permissions";
import { ComparePanel } from "./ComparePanel";
import { CompletePanel } from "./CompletePanel";
import { DocumentViewer, type Selection } from "./DocumentViewer";
import { FindingCard } from "./FindingCard";

type Tab = "findings" | "compare";

export function ReviewPage() {
  const { id = "" } = useParams();
  const { user } = useAuth();
  const review = useReview(id);

  if (!canViewReviews(user)) {
    return (
      <EmptyState title="Your role can't open clause reviews">
        Requesters see the outcome on the contract page. Switch to a contract manager or senior counsel persona to
        review flags.
      </EmptyState>
    );
  }
  if (review.isPending) return <LoadingBlock label="Loading review…" />;
  if (review.isError) {
    return <ErrorBlock title="Couldn't load this review" error={review.error} onRetry={() => void review.refetch()} />;
  }

  const r = review.data;
  if (r.status === "processing") {
    return (
      <Card className="mx-auto max-w-xl p-6 text-center">
        <Spinner className="mx-auto h-8 w-8" />
        <h1 className="mt-4 text-lg font-semibold text-slate-900">AI review in progress</h1>
        <p className="mt-1 text-slate-600">
          Reading {r.supplier_name}'s contract and comparing each clause to the playbook. This page updates by itself.
        </p>
        <LinkButton to={`/contracts/${r.contract_id}`} variant="secondary" className="mt-4">
          Back to contract
        </LinkButton>
      </Card>
    );
  }
  if (r.status === "failed") {
    return (
      <div className="mx-auto max-w-xl space-y-4">
        <ErrorBlock title="The AI review failed" error={new Error(r.error ?? "Unknown error")} />
        <LinkButton to={`/contracts/${r.contract_id}`} variant="secondary">
          Back to contract
        </LinkButton>
      </div>
    );
  }

  return <ReviewWorkspace review={r} />;
}

function ReviewWorkspace({ review }: { review: ReviewOut }) {
  const { user } = useAuth();
  const counsel = isCounsel(user);
  const decision = useDecision(review.id);
  const complete = useCompleteReview(review.id);
  const [selection, setSelection] = useState<Selection | null>(null);
  const [tab, setTab] = useState<Tab>("findings");
  const [exporting, setExporting] = useState<"md" | "pdf" | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);

  const groups = groupFindings(review.findings);
  const canDecide = review.permissions.can_decide && review.status === "ready";

  async function exportAs(format: "md" | "pdf") {
    setExporting(format);
    setExportError(null);
    try {
      const safe = review.supplier_name.replace(/[^a-z0-9]+/gi, "-").toLowerCase();
      await api.download(`/api/reviews/${review.id}/export`, { format }, `clauseflow-review-${safe}-v${review.version_no}.${format}`);
    } catch (error) {
      setExportError(errorMessage(error));
    } finally {
      setExporting(null);
    }
  }

  function show(finding: FindingOut) {
    setSelection({
      findingId: finding.id,
      pageNo: finding.page_no,
      quote: finding.source_text,
      nonce: Date.now(),
    });
  }

  return (
    <>
      <nav className="mb-2 text-sm">
        <Link to={`/contracts/${review.contract_id}`} className="text-slate-500 hover:text-slate-800">
          ← {review.supplier_name}
        </Link>
      </nav>
      <PageHeader
        title={`${review.supplier_name}: clause review`}
        subtitle={
          <span className="flex flex-wrap items-center gap-2">
            <span>
              {review.contract_type} · Version {review.version_no} · {review.page_count} page{review.page_count === 1 ? "" : "s"}
            </span>
            <ContractStatusBadge status={review.contract_status} />
            <ReviewStatusBadge status={review.status} />
          </span>
        }
        actions={
          review.permissions.can_export && (
            <>
              <Button variant="secondary" size="sm" disabled={exporting !== null} onClick={() => void exportAs("md")}>
                {exporting === "md" ? "Exporting…" : "Export Markdown"}
              </Button>
              <Button variant="secondary" size="sm" disabled={exporting !== null} onClick={() => void exportAs("pdf")}>
                {exporting === "pdf" ? "Exporting…" : "Export PDF"}
              </Button>
            </>
          )
        }
      />
      {exportError && (
        <p role="alert" className="-mt-3 mb-4 rounded-md bg-red-50 px-3 py-2 text-sm text-red-800 ring-1 ring-red-200">
          Export failed: {exportError}
        </p>
      )}

      <ScoreSummary review={review} />

      {review.has_previous_version && (
        <div role="tablist" aria-label="Review views" className="mt-6 flex gap-1 border-b border-slate-200">
          {(
            [
              ["findings", "Findings"],
              ["compare", "Compare with previous version"],
            ] as const
          ).map(([value, label]) => (
            <button
              key={value}
              type="button"
              role="tab"
              aria-selected={tab === value}
              onClick={() => setTab(value)}
              className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium ${
                tab === value ? "border-indigo-600 text-indigo-700" : "border-transparent text-slate-600 hover:text-slate-900"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      )}

      {tab === "compare" && review.has_previous_version ? (
        <div className="mt-6">
          <ComparePanel reviewId={review.id} versionNo={review.version_no} />
        </div>
      ) : (
        <div className="mt-6 grid items-start gap-6 lg:grid-cols-2">
          <div className="min-w-0 space-y-6">
            {groups.map((group) => (
              <section key={group.level} aria-labelledby={`group-${group.level}`}>
                <h2 id={`group-${group.level}`} className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">
                  <span className={`h-2.5 w-2.5 rounded-full ${LEVELS[group.level].solid}`} aria-hidden="true" />
                  {LEVELS[group.level].label}
                  <span className="font-normal text-slate-500">({group.findings.length})</span>
                </h2>
                <div className="space-y-4">
                  {group.findings.map((finding) => (
                    <FindingCard
                      key={finding.id}
                      finding={finding}
                      canDecide={canDecide}
                      canEscalate={!counsel}
                      selected={selection?.findingId === finding.id}
                      onShowInDocument={() => show(finding)}
                      onDecide={(input) => decision.mutateAsync({ findingId: finding.id, input })}
                    />
                  ))}
                </div>
              </section>
            ))}
            {review.findings.length === 0 && <EmptyState title="This review has no findings" />}
            <CompletePanel review={review} isCounsel={counsel} onComplete={(input) => complete.mutateAsync(input)} />
          </div>

          <div className="min-w-0 lg:sticky lg:top-4">
            <Card>
              <CardHeader title="Contract text" description="Extracted text the AI read. Highlights show the cited clause." />
              <div className="p-3 sm:p-4 lg:max-h-[calc(100vh-9rem)] lg:overflow-y-auto">
                <DocumentViewer reviewId={review.id} selection={selection} />
              </div>
            </Card>
          </div>
        </div>
      )}
    </>
  );
}

function ScoreSummary({ review }: { review: ReviewOut }) {
  const finalDiffers =
    review.final_risk_score !== null &&
    (review.final_risk_score !== review.risk_score || review.final_risk_tier !== review.risk_tier);
  const counts = SEVERITY_ORDER.map((level) => ({
    level,
    count: review.findings.filter((f) => f.effective_level === level).length,
  }));

  return (
    <Card className="p-4 sm:p-5">
      <div className="grid gap-6 md:grid-cols-[auto_auto_1fr] md:items-center">
        <ScoreBlock label="AI risk score" score={review.risk_score} tier={review.risk_tier} />
        {finalDiffers && (
          <ScoreBlock label="Final (after reviewer decisions)" score={review.final_risk_score} tier={review.final_risk_tier} />
        )}
        <div className={`flex flex-wrap gap-2 ${finalDiffers ? "" : "md:col-span-2"}`}>
          {counts.map(({ level, count }) => (
            <Badge key={level} className={LEVELS[level].badge}>
              {LEVELS[level].label}: {count}
            </Badge>
          ))}
        </div>
      </div>
      <p className="mt-4 border-t border-slate-100 pt-3 text-xs text-slate-500">
        Engine: {review.engine === "baseline" ? "Rules baseline (no AI)" : "AI (LLM)"} · Model {review.model_version} ·
        Playbook v{review.playbook_version}
        {review.prompt_versions.length > 0 && ` · Prompts ${review.prompt_versions.join(", ")}`} · AI finished{" "}
        {formatDateTime(review.completed_at)}
      </p>
    </Card>
  );
}

function ScoreBlock({ label, score, tier }: { label: string; score: number | null; tier: RiskTier | null }) {
  const value = score ?? 0;
  return (
    <div className="min-w-[12rem]">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <div className="mt-1 flex items-center gap-3">
        <span className="text-3xl font-semibold tabular-nums text-slate-900">{score ?? "—"}</span>
        <TierBadge tier={tier} />
      </div>
      <div className="relative mt-2 h-2 w-48 max-w-full rounded-full bg-slate-100" aria-hidden="true">
        <div className={`h-2 rounded-full ${tier ? TIERS[tier].solid : "bg-slate-300"}`} style={{ width: `${Math.min(100, value)}%` }} />
        {/* Tier thresholds: Medium from 25, High from 50. */}
        <span className="absolute top-0 h-2 w-px bg-white" style={{ left: "25%" }} />
        <span className="absolute top-0 h-2 w-px bg-white" style={{ left: "50%" }} />
      </div>
    </div>
  );
}
