import { useDashboard } from "../api/hooks";
import { ColumnChart, HorizontalBars } from "../components/BarChart";
import { Card, CardHeader, PageHeader } from "../components/Card";
import { EmptyState, ErrorBlock, LoadingBlock } from "../components/States";
import { formatDate, formatMinutes, formatPercent } from "../lib/format";
import { CONTRACT_STATUS, TIER_ORDER, TIERS } from "../lib/levels";

export function DashboardPage() {
  const dashboard = useDashboard();

  if (dashboard.isPending) return <LoadingBlock label="Loading dashboard…" />;
  if (dashboard.isError) {
    return <ErrorBlock title="Couldn't load the dashboard" error={dashboard.error} onRetry={() => void dashboard.refetch()} />;
  }

  const d = dashboard.data;
  const tiers = TIER_ORDER.map((tier) => ({
    label: TIERS[tier].label,
    value: d.by_tier.find((row) => row.tier === tier)?.count ?? 0,
    color: TIERS[tier].solid,
  }));

  return (
    <>
      <PageHeader title="Dashboard" subtitle="Review volume, risk, and how often reviewers agree with the AI." />

      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
        <Kpi label="Contracts" value={String(d.totals.contracts)} />
        <Kpi label="Awaiting review" value={String(d.totals.awaiting_review)} />
        <Kpi label="Escalated" value={String(d.totals.escalated)} />
        <Kpi label="Completed" value={String(d.totals.completed)} />
        <Kpi
          label="Avg review time"
          value={d.avg_review_minutes === null ? "—" : formatMinutes(d.avg_review_minutes)}
          note={d.avg_review_minutes === null ? "No completed reviews yet" : "First open to decision"}
        />
        <Kpi
          label="AI agreement"
          value={d.ai_agreement_rate === null ? "—" : formatPercent(d.ai_agreement_rate)}
          note={d.ai_agreement_rate === null ? "No decisions yet" : "Flags accepted as-is"}
        />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Contracts by risk tier" description="Latest AI review of each contract." />
          <div className="p-4 sm:p-5">
            {tiers.every((t) => t.value === 0) ? (
              <EmptyState title="No reviewed contracts yet" />
            ) : (
              <HorizontalBars bars={tiers} ariaLabel="Contracts by risk tier" />
            )}
          </div>
        </Card>

        <Card>
          <CardHeader
            title="Most frequent deviations"
            description="Clauses most often non-standard, red-flagged, or missing (after reviewer decisions)."
          />
          <div className="p-4 sm:p-5">
            {d.top_deviations.length === 0 ? (
              <EmptyState title="No deviations recorded yet" />
            ) : (
              <HorizontalBars
                ariaLabel="Most frequent deviations by clause"
                bars={d.top_deviations.map((row) => ({
                  label: `${row.clause_code} · ${row.clause_name}`,
                  value: row.count,
                  color: "bg-indigo-500",
                }))}
              />
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Reviews per week" />
          <div className="p-4 sm:p-5">
            {d.reviews_by_week.length === 0 ? (
              <EmptyState title="No reviews yet" />
            ) : (
              <ColumnChart
                ariaLabel="Reviews per week"
                points={d.reviews_by_week.map((row) => ({ label: formatDate(row.week_start).replace(/, \d{4}$/, ""), value: row.count }))}
              />
            )}
          </div>
        </Card>

        <Card>
          <CardHeader title="Contracts by status" />
          <div className="p-4 sm:p-5">
            {d.by_status.length === 0 ? (
              <EmptyState title="No contracts yet" />
            ) : (
              <HorizontalBars
                ariaLabel="Contracts by status"
                bars={d.by_status.map((row) => ({
                  label: CONTRACT_STATUS[row.status]?.label ?? row.status,
                  value: row.count,
                  color: "bg-sky-500",
                }))}
              />
            )}
          </div>
        </Card>
      </div>
    </>
  );
}

function Kpi({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <Card className="p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-2 text-2xl font-semibold tabular-nums text-slate-900">{value}</p>
      {note && <p className="mt-1 text-xs text-slate-500">{note}</p>}
    </Card>
  );
}
