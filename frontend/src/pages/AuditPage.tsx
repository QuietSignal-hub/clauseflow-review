import { useDeferredValue, useState } from "react";
import { useAudit } from "../api/hooks";
import { useAuth } from "../auth/context";
import { Card, PageHeader } from "../components/Card";
import { inputClass } from "../components/Form";
import { EmptyState, ErrorBlock, LoadingBlock } from "../components/States";
import { formatDateTime, shortId } from "../lib/format";
import { canViewAudit } from "../lib/permissions";

const ENTITY_TYPES = ["contract", "review", "finding", "playbook"];
const LIMITS = [50, 100, 200, 500];

export function AuditPage() {
  const { user } = useAuth();
  const allowed = canViewAudit(user);
  const [entityId, setEntityId] = useState("");
  const [entityType, setEntityType] = useState("");
  const [limit, setLimit] = useState(100);
  const deferredId = useDeferredValue(entityId.trim());
  const audit = useAudit({ entity_id: deferredId, entity_type: entityType, limit }, allowed);

  if (!allowed) {
    return (
      <>
        <PageHeader title="Audit log" />
        <EmptyState title="The audit log is for senior counsel and admins">
          Switch to Elena Torres (Counsel) or Alex Kim (Admin) to see it.
        </EmptyState>
      </>
    );
  }

  return (
    <>
      <PageHeader
        title="Audit log"
        subtitle="Every AI output and every human decision, newest first. Entries can't be edited or deleted."
      />
      <Card>
        <div className="flex flex-wrap items-end gap-3 border-b border-slate-200 p-4">
          <label className="min-w-[14rem] flex-1">
            <span className="block text-xs font-medium uppercase tracking-wide text-slate-500">Entity ID</span>
            <input
              value={entityId}
              onChange={(event) => setEntityId(event.target.value)}
              placeholder="Paste a contract, review, or finding ID"
              className={`${inputClass} mt-1 font-mono text-sm`}
            />
          </label>
          <label>
            <span className="block text-xs font-medium uppercase tracking-wide text-slate-500">Entity type</span>
            <select value={entityType} onChange={(event) => setEntityType(event.target.value)} className={`${inputClass} mt-1 w-36`}>
              <option value="">All</option>
              {ENTITY_TYPES.map((type) => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span className="block text-xs font-medium uppercase tracking-wide text-slate-500">Show</span>
            <select value={limit} onChange={(event) => setLimit(Number(event.target.value))} className={`${inputClass} mt-1 w-28`}>
              {LIMITS.map((n) => (
                <option key={n} value={n}>
                  {n} events
                </option>
              ))}
            </select>
          </label>
        </div>

        {audit.isPending ? (
          <LoadingBlock label="Loading audit log…" />
        ) : audit.isError ? (
          <div className="p-4">
            <ErrorBlock error={audit.error} onRetry={() => void audit.refetch()} />
          </div>
        ) : audit.data.length === 0 ? (
          <div className="p-4">
            <EmptyState title="No events match" />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
                <tr>
                  <th scope="col" className="px-4 py-3">Time</th>
                  <th scope="col" className="px-4 py-3">User</th>
                  <th scope="col" className="px-4 py-3">Event</th>
                  <th scope="col" className="px-4 py-3">Entity</th>
                  <th scope="col" className="px-4 py-3">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 align-top">
                {audit.data.map((event) => (
                  <tr key={event.id}>
                    <td className="whitespace-nowrap px-4 py-3 text-slate-700">{formatDateTime(event.occurred_at)}</td>
                    <td className="whitespace-nowrap px-4 py-3 text-slate-700">
                      {event.user ? event.user.display_name : <span className="italic text-slate-500">System</span>}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3">
                      <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-800">{event.event_type}</code>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-slate-700">
                      <button
                        type="button"
                        title={`Filter by ${event.entity_id}`}
                        onClick={() => setEntityId(event.entity_id)}
                        className="text-left hover:text-indigo-700"
                      >
                        {event.entity_type} <span className="font-mono text-xs text-slate-500">{shortId(event.entity_id)}</span>
                      </button>
                    </td>
                    <td className="px-4 py-3">
                      {Object.keys(event.payload ?? {}).length === 0 ? (
                        <span className="text-slate-400">—</span>
                      ) : (
                        <details>
                          <summary className="text-sm font-medium text-indigo-700 hover:text-indigo-900">View payload</summary>
                          <pre className="mt-2 max-w-xl overflow-x-auto rounded-md bg-slate-900 p-3 text-xs text-slate-100">
                            {JSON.stringify(event.payload, null, 2)}
                          </pre>
                        </details>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
