import { useDeferredValue, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useContracts } from "../api/hooks";
import type { ContractFilters, ContractStatus, RiskTier } from "../api/types";
import { useAuth } from "../auth/context";
import { ContractStatusBadge, TierBadge } from "../components/Badge";
import { LinkButton } from "../components/Button";
import { Card, PageHeader } from "../components/Card";
import { inputClass } from "../components/Form";
import { EmptyState, ErrorBlock, LoadingBlock } from "../components/States";
import { formatCurrency, formatDate } from "../lib/format";
import { CONTRACT_STATUS, CONTRACT_STATUS_ORDER, QUEUES, TIER_ORDER, TIERS } from "../lib/levels";
import { canUpload, myQueue } from "../lib/permissions";

export function ContractsPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const queue = myQueue(user);
  const [tier, setTier] = useState<RiskTier | "">("");
  const [status, setStatus] = useState<ContractStatus | "">("");
  const [supplier, setSupplier] = useState("");
  const [onlyMyQueue, setOnlyMyQueue] = useState(false);
  const deferredSupplier = useDeferredValue(supplier.trim());

  const filters: ContractFilters = {
    tier,
    status,
    supplier: deferredSupplier,
    queue: onlyMyQueue && queue ? queue : "",
  };
  const contracts = useContracts(filters);
  const filtered = Boolean(tier || status || deferredSupplier || onlyMyQueue);

  return (
    <>
      <PageHeader
        title="Contracts"
        subtitle="Supplier agreements submitted for first-pass review."
        actions={canUpload(user) && <LinkButton to="/contracts/new">Upload contract</LinkButton>}
      />

      <Card>
        <div className="flex flex-wrap items-end gap-3 border-b border-slate-200 p-4">
          <label className="min-w-[12rem] flex-1">
            <span className="block text-xs font-medium uppercase tracking-wide text-slate-500">Supplier</span>
            <input
              type="search"
              value={supplier}
              onChange={(event) => setSupplier(event.target.value)}
              placeholder="Search by supplier name"
              className={`${inputClass} mt-1`}
            />
          </label>
          <label>
            <span className="block text-xs font-medium uppercase tracking-wide text-slate-500">Risk tier</span>
            <select
              value={tier}
              onChange={(event) => setTier(event.target.value as RiskTier | "")}
              className={`${inputClass} mt-1 w-40`}
            >
              <option value="">All tiers</option>
              {[...TIER_ORDER].reverse().map((t) => (
                <option key={t} value={t}>
                  {TIERS[t].label}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span className="block text-xs font-medium uppercase tracking-wide text-slate-500">Status</span>
            <select
              value={status}
              onChange={(event) => setStatus(event.target.value as ContractStatus | "")}
              className={`${inputClass} mt-1 w-40`}
            >
              <option value="">All statuses</option>
              {CONTRACT_STATUS_ORDER.map((s) => (
                <option key={s} value={s}>
                  {CONTRACT_STATUS[s].label}
                </option>
              ))}
            </select>
          </label>
          {queue && (
            <label className="flex items-center gap-2 pb-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={onlyMyQueue}
                onChange={(event) => setOnlyMyQueue(event.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-600"
              />
              My queue ({QUEUES[queue]})
            </label>
          )}
        </div>

        {contracts.isPending ? (
          <LoadingBlock label="Loading contracts…" />
        ) : contracts.isError ? (
          <div className="p-4">
            <ErrorBlock error={contracts.error} onRetry={() => void contracts.refetch()} />
          </div>
        ) : contracts.data.length === 0 ? (
          <div className="p-4">
            <EmptyState title={filtered ? "No contracts match these filters" : "No contracts yet"}>
              {filtered
                ? "Try clearing a filter."
                : canUpload(user)
                  ? "Upload a supplier contract to run the first AI-assisted review."
                  : "Contracts appear here once procurement uploads them."}
            </EmptyState>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
                <tr>
                  <th scope="col" className="px-4 py-3">Supplier</th>
                  <th scope="col" className="px-4 py-3">Type</th>
                  <th scope="col" className="px-4 py-3 text-right">Value</th>
                  <th scope="col" className="px-4 py-3">Status</th>
                  <th scope="col" className="px-4 py-3">Risk</th>
                  <th scope="col" className="px-4 py-3">Queue</th>
                  <th scope="col" className="px-4 py-3">Uploaded</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {contracts.data.map((contract) => (
                  <tr
                    key={contract.id}
                    onClick={() => navigate(`/contracts/${contract.id}`)}
                    className="cursor-pointer hover:bg-slate-50"
                  >
                    <td className="px-4 py-3">
                      <Link
                        to={`/contracts/${contract.id}`}
                        onClick={(event) => event.stopPropagation()}
                        className="font-medium text-slate-900 hover:text-indigo-700"
                      >
                        {contract.supplier_name}
                      </Link>
                      <div className="text-xs text-slate-500">
                        {contract.category} · v{contract.latest_version_no}
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-slate-700">{contract.contract_type}</td>
                    <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums text-slate-700">
                      {formatCurrency(contract.estimated_value)}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3">
                      <ContractStatusBadge status={contract.status} />
                    </td>
                    <td className="whitespace-nowrap px-4 py-3">
                      <TierBadge tier={contract.risk_tier} score={contract.risk_score} />
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-slate-700">
                      {contract.queue ? QUEUES[contract.queue] : "—"}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-slate-700">
                      <div>{contract.uploaded_by.display_name}</div>
                      <div className="text-xs text-slate-500">{formatDate(contract.created_at)}</div>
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
