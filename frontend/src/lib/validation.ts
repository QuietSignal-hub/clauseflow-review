import type { DeviationLevel, PlaybookClauseIn } from "../api/types";

export const ACCEPTED_EXTENSIONS = [".pdf", ".docx", ".txt"] as const;
export const ACCEPT_ATTRIBUTE =
  ".pdf,.docx,.txt,application/pdf,text/plain,application/vnd.openxmlformats-officedocument.wordprocessingml.document";

export type FieldErrors<K extends string> = Partial<Record<K, string>>;

export function fileExtension(name: string): string {
  const dot = name.lastIndexOf(".");
  return dot >= 0 ? name.slice(dot).toLowerCase() : "";
}

/** Client-side file checks. The API repeats them; this just gives faster feedback. */
export function validateUploadFile(file: File | null | undefined, maxMb: number): string | null {
  if (!file) return "Choose a contract file to upload.";
  const ext = fileExtension(file.name);
  if (!(ACCEPTED_EXTENSIONS as readonly string[]).includes(ext)) {
    return `Unsupported file type${ext ? ` "${ext}"` : ""}. Upload a PDF, DOCX or TXT file.`;
  }
  if (file.size === 0) return "The file is empty.";
  if (file.size > maxMb * 1024 * 1024) return `The file is over the ${maxMb} MB limit.`;
  return null;
}

export interface ContractMetadataForm {
  supplier_name: string;
  contract_type: string;
  category: string;
  estimated_value: string;
}

export function validateContractMetadata(
  form: ContractMetadataForm,
): FieldErrors<keyof ContractMetadataForm> {
  const errors: FieldErrors<keyof ContractMetadataForm> = {};
  const supplier = form.supplier_name.trim();
  if (!supplier) errors.supplier_name = "Enter the supplier name.";
  else if (supplier.length > 200) errors.supplier_name = "Keep the supplier name under 200 characters.";
  if (!form.contract_type) errors.contract_type = "Choose a contract type.";
  if (!form.category) errors.category = "Choose a category.";
  const raw = form.estimated_value.trim();
  if (!raw) errors.estimated_value = "Enter the estimated contract value.";
  else {
    const value = Number(raw);
    if (!Number.isFinite(value)) errors.estimated_value = "Enter a number, for example 250000.";
    else if (value < 0) errors.estimated_value = "The value can't be negative.";
  }
  return errors;
}

export interface OverrideForm {
  override_level: DeviationLevel | "";
  reason: string;
}

/** Override needs a corrected level and a reason (FR-09). */
export function validateOverride(form: OverrideForm): FieldErrors<keyof OverrideForm> {
  const errors: FieldErrors<keyof OverrideForm> = {};
  if (!form.override_level) errors.override_level = "Choose the corrected level.";
  if (!form.reason.trim()) errors.reason = "Enter a reason to override";
  return errors;
}

export function hasErrors(errors: Record<string, string | undefined>): boolean {
  return Object.values(errors).some(Boolean);
}

export interface PublishForm {
  version_label: string;
  notes: string;
}

export function validatePublish(
  form: PublishForm,
  clauses: PlaybookClauseIn[],
  existingLabels: string[],
): { form: FieldErrors<keyof PublishForm>; clauses: string[] } {
  const formErrors: FieldErrors<keyof PublishForm> = {};
  const label = form.version_label.trim();
  if (!label) formErrors.version_label = "Enter a version label, for example 1.1.";
  else if (existingLabels.includes(label)) formErrors.version_label = `Version ${label} already exists.`;

  const clauseErrors: string[] = [];
  const codes = new Set<string>();
  for (const clause of clauses) {
    const name = `${clause.code || "Clause"}`;
    if (!clause.code.trim()) clauseErrors.push("Every clause needs a code.");
    else if (codes.has(clause.code)) clauseErrors.push(`Clause code ${clause.code} is used twice.`);
    codes.add(clause.code);
    if (!clause.name.trim()) clauseErrors.push(`${name}: enter a clause name.`);
    if (!Number.isInteger(clause.weight) || clause.weight < 1 || clause.weight > 5) {
      clauseErrors.push(`${name}: weight must be a whole number from 1 to 5.`);
    }
    if (!clause.preferred.trim() || !clause.fallback.trim() || !clause.red_flag.trim()) {
      clauseErrors.push(`${name}: preferred, fallback and red flag positions are all required.`);
    }
  }
  if (clauses.length === 0) clauseErrors.push("The playbook needs at least one clause.");
  return { form: formErrors, clauses: clauseErrors };
}

/** "a, b ,c" -> ["a", "b", "c"] */
export function splitList(value: string): string[] {
  return value
    .split(",")
    .map((part) => part.trim())
    .filter(Boolean);
}
