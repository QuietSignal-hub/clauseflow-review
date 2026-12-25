import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { errorMessage } from "../api/errors";
import { useUploadContract } from "../api/hooks";
import { useAuth } from "../auth/context";
import { Button, LinkButton } from "../components/Button";
import { Card, PageHeader } from "../components/Card";
import { FileDrop } from "../components/FileDrop";
import { FormField, inputClass, invalidInputClass } from "../components/Form";
import { EmptyState, InlineError } from "../components/States";
import { canUpload } from "../lib/permissions";
import {
  hasErrors,
  validateContractMetadata,
  validateUploadFile,
  type ContractMetadataForm,
  type FieldErrors,
} from "../lib/validation";

const EMPTY: ContractMetadataForm = { supplier_name: "", contract_type: "", category: "", estimated_value: "" };

export function UploadPage() {
  const { config, user } = useAuth();
  const navigate = useNavigate();
  const upload = useUploadContract();
  const [file, setFile] = useState<File | null>(null);
  const [form, setForm] = useState<ContractMetadataForm>(EMPTY);
  const [fileError, setFileError] = useState<string | null>(null);
  const [errors, setErrors] = useState<FieldErrors<keyof ContractMetadataForm>>({});

  if (!canUpload(user)) {
    return (
      <>
        <PageHeader title="Upload contract" />
        <EmptyState title="Your role can't upload contracts">
          Uploads are for requesters, contract managers and admins. Switch persona to try it.
        </EmptyState>
      </>
    );
  }

  function update<K extends keyof ContractMetadataForm>(key: K, value: string) {
    setForm((current) => ({ ...current, [key]: value }));
    setErrors((current) => ({ ...current, [key]: undefined }));
  }

  function chooseFile(next: File | null) {
    setFile(next);
    setFileError(next ? validateUploadFile(next, config.max_upload_mb) : null);
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    const nextFileError = validateUploadFile(file, config.max_upload_mb);
    const nextErrors = validateContractMetadata(form);
    setFileError(nextFileError);
    setErrors(nextErrors);
    if (nextFileError || hasErrors(nextErrors) || !file) return;
    upload.mutate(
      { file, ...form },
      { onSuccess: (contract) => navigate(`/contracts/${contract.id}`) },
    );
  }

  const busy = upload.isPending;

  return (
    <>
      <PageHeader
        title="Upload contract"
        subtitle={`The AI reviews the contract against the clause playbook. Up to ${config.max_pages} pages; nothing is approved without a person.`}
      />
      <form onSubmit={submit} noValidate>
        <Card className="p-4 sm:p-6">
          <div className="grid gap-6 lg:grid-cols-2">
            <div>
              <h2 className="mb-3 text-sm font-semibold text-slate-900">Contract file</h2>
              <FileDrop file={file} onFile={chooseFile} maxMb={config.max_upload_mb} error={fileError} disabled={busy} />
            </div>
            <div className="space-y-4">
              <h2 className="text-sm font-semibold text-slate-900">Contract details</h2>
              <FormField id="supplier_name" label="Supplier name" required error={errors.supplier_name}>
                <input
                  id="supplier_name"
                  value={form.supplier_name}
                  onChange={(event) => update("supplier_name", event.target.value)}
                  maxLength={200}
                  autoComplete="organization"
                  aria-invalid={Boolean(errors.supplier_name)}
                  className={`${inputClass} ${errors.supplier_name ? invalidInputClass : ""}`}
                  disabled={busy}
                />
              </FormField>
              <div className="grid gap-4 sm:grid-cols-2">
                <FormField id="contract_type" label="Contract type" required error={errors.contract_type}>
                  <select
                    id="contract_type"
                    value={form.contract_type}
                    onChange={(event) => update("contract_type", event.target.value)}
                    aria-invalid={Boolean(errors.contract_type)}
                    className={`${inputClass} ${errors.contract_type ? invalidInputClass : ""}`}
                    disabled={busy}
                  >
                    <option value="">Choose…</option>
                    {config.contract_types.map((type) => (
                      <option key={type} value={type}>
                        {type}
                      </option>
                    ))}
                  </select>
                </FormField>
                <FormField id="category" label="Category" required error={errors.category}>
                  <select
                    id="category"
                    value={form.category}
                    onChange={(event) => update("category", event.target.value)}
                    aria-invalid={Boolean(errors.category)}
                    className={`${inputClass} ${errors.category ? invalidInputClass : ""}`}
                    disabled={busy}
                  >
                    <option value="">Choose…</option>
                    {config.categories.map((category) => (
                      <option key={category} value={category}>
                        {category}
                      </option>
                    ))}
                  </select>
                </FormField>
              </div>
              <FormField
                id="estimated_value"
                label="Estimated value (USD)"
                required
                hint="Total expected spend over the initial term."
                error={errors.estimated_value}
              >
                <div className="relative">
                  <span className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-slate-500">
                    $
                  </span>
                  <input
                    id="estimated_value"
                    type="number"
                    inputMode="decimal"
                    min={0}
                    step="any"
                    value={form.estimated_value}
                    onChange={(event) => update("estimated_value", event.target.value)}
                    aria-invalid={Boolean(errors.estimated_value)}
                    className={`${inputClass} pl-7 ${errors.estimated_value ? invalidInputClass : ""}`}
                    disabled={busy}
                  />
                </div>
              </FormField>
            </div>
          </div>

          <InlineError message={upload.isError ? errorMessage(upload.error) : null} />

          <div className="mt-6 flex flex-wrap justify-end gap-2 border-t border-slate-200 pt-4">
            <LinkButton to="/contracts" variant="secondary">
              Cancel
            </LinkButton>
            <Button type="submit" disabled={busy}>
              {busy ? "Uploading…" : "Upload and review"}
            </Button>
          </div>
        </Card>
      </form>
    </>
  );
}
