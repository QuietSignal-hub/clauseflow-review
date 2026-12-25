import { Link } from "react-router-dom";
import { useCompare } from "../../api/hooks";
import { Badge, LevelBadge } from "../../components/Badge";
import { Card, CardHeader } from "../../components/Card";
import { EmptyState, ErrorBlock, LoadingBlock } from "../../components/States";
import { COMPARE_CHANGE } from "../../lib/levels";

/** FR-15: how each clause moved between the previous version's review and this one. */
export function ComparePanel({ reviewId, versionNo }: { reviewId: string; versionNo: number }) {
  const compare = useCompare(reviewId, true);

  if (compare.isPending) return <LoadingBlock label="Comparing versions…" />;
  if (compare.isError) return <ErrorBlock title="Couldn't compare versions" error={compare.error} />;

  const { rows } = compare.data;
  const improved = rows.filter((r) => r.change === "improved").length;
  const worsened = rows.filter((r) => r.change === "worsened").length;

  return (
    <Card>
      <CardHeader
        title={`Version ${compare.data.previous_version_no} → version ${versionNo}`}
        description={`${improved} improved · ${worsened} worsened · ${rows.length - improved - worsened} unchanged`}
        actions={
          <Link to={`/reviews/${compare.data.previous_review_id}`} className="text-sm font-medium text-indigo-700 hover:text-indigo-900">
            Open previous review
          </Link>
        }
      />
      {rows.length === 0 ? (
        <div className="p-4">
          <EmptyState title="Nothing to compare" />
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
              <tr>
                <th scope="col" className="px-4 py-3">Clause</th>
                <th scope="col" className="px-4 py-3">Previous</th>
                <th scope="col" className="px-4 py-3">Current</th>
                <th scope="col" className="px-4 py-3">Change</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((row) => (
                <tr key={row.clause_code}>
                  <td className="px-4 py-3">
                    <span className="mr-1.5 font-mono text-xs text-slate-500">{row.clause_code}</span>
                    <span className="text-slate-900">{row.clause_name}</span>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3">
                    <LevelBadge level={row.previous_level} />
                  </td>
                  <td className="whitespace-nowrap px-4 py-3">
                    <LevelBadge level={row.current_level} />
                  </td>
                  <td className="whitespace-nowrap px-4 py-3">
                    <Badge className={COMPARE_CHANGE[row.change].badge}>{COMPARE_CHANGE[row.change].label}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
