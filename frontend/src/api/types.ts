// Mirrors docs/design/api-contract.md. Keep the two in sync.

export type Role = "Requester" | "Reviewer" | "Counsel" | "Admin";
export type AuthMode = "demo" | "entra";
export type ContractStatus = "processing" | "failed" | "in_review" | "escalated" | "approved" | "negotiate";
export type Queue = "contract_manager" | "senior_counsel";
export type ReviewStatus = "processing" | "ready" | "failed" | "completed";
export type RiskTier = "Low" | "Medium" | "High";
export type DeviationLevel = "D0" | "D1" | "D2" | "D3" | "DM";
export type DecisionAction = "accept" | "override" | "escalate";
export type DecisionState = "pending" | "accepted" | "overridden" | "escalated";
export type ReviewOutcome = "approve" | "negotiate";
export type CompareChange = "improved" | "worsened" | "unchanged";
export type ReviewEngine = "llm" | "baseline";

export interface UserOut {
  id: string;
  email: string;
  display_name: string;
  roles: Role[];
}

export interface EntraConfig {
  tenant_id: string;
  client_id: string;
  api_scope: string;
}

export interface ConfigOut {
  app_version: string;
  auth_mode: AuthMode;
  llm_provider: string;
  engine_label: string;
  entra: EntraConfig | null;
  max_upload_mb: number;
  max_pages: number;
  contract_types: string[];
  categories: string[];
}

export interface ContractSummary {
  id: string;
  supplier_name: string;
  contract_type: string;
  estimated_value: number | null;
  category: string;
  status: ContractStatus;
  queue: Queue | null;
  risk_tier: RiskTier | null;
  risk_score: number | null;
  latest_version_no: number;
  latest_review_id: string | null;
  outcome: ReviewOutcome | null;
  uploaded_by: UserOut;
  created_at: string;
  updated_at: string;
}

export interface VersionReviewSummary {
  id: string;
  status: ReviewStatus;
  risk_tier: RiskTier | null;
  risk_score: number | null;
  error: string | null;
}

export interface DocumentVersionOut {
  id: string;
  version_no: number;
  filename: string;
  page_count: number;
  size_bytes: number;
  sha256: string;
  uploaded_at: string;
  uploaded_by: UserOut;
  review: VersionReviewSummary | null;
}

export interface ContractDetail extends ContractSummary {
  outcome_notes: string | null;
  versions: DocumentVersionOut[];
}

export interface PlaybookRule {
  preferred: string;
  fallback: string;
  red_flag: string;
}

export interface DecisionOut {
  id: string;
  action: DecisionAction;
  reason: string | null;
  override_level: DeviationLevel | null;
  decided_by: UserOut;
  decided_at: string;
}

export interface FindingOut {
  id: string;
  clause_code: string;
  clause_name: string;
  weight: number;
  deviation_level: DeviationLevel;
  severity: number;
  rationale: string;
  negotiation_point: string;
  source_text: string | null;
  page_no: number | null;
  confidence: number | null;
  verified: boolean;
  needs_human_check: boolean;
  playbook_rule: PlaybookRule;
  decision_state: DecisionState;
  effective_level: DeviationLevel;
  decisions: DecisionOut[];
}

export interface ReviewPermissions {
  can_decide: boolean;
  can_complete: boolean;
  can_export: boolean;
}

export interface ReviewOut {
  id: string;
  contract_id: string;
  document_version_id: string;
  version_no: number;
  supplier_name: string;
  contract_type: string;
  contract_status: ContractStatus;
  status: ReviewStatus;
  error: string | null;
  risk_score: number | null;
  risk_tier: RiskTier | null;
  final_risk_score: number | null;
  final_risk_tier: RiskTier | null;
  engine: ReviewEngine | string;
  model_version: string;
  prompt_versions: string[];
  playbook_version: string;
  page_count: number;
  started_at: string;
  completed_at: string | null;
  first_opened_at: string | null;
  decided_at: string | null;
  outcome: ReviewOutcome | null;
  outcome_notes: string | null;
  decided_by: UserOut | null;
  has_previous_version: boolean;
  permissions: ReviewPermissions;
  findings: FindingOut[];
}

export interface PageText {
  page_no: number;
  text: string;
}

export interface PagesOut {
  pages: PageText[];
}

export interface CompareRow {
  clause_code: string;
  clause_name: string;
  previous_level: DeviationLevel;
  current_level: DeviationLevel;
  change: CompareChange;
}

export interface CompareOut {
  previous_review_id: string;
  previous_version_no: number;
  rows: CompareRow[];
}

export interface DecisionIn {
  action: DecisionAction;
  reason?: string | null;
  override_level?: DeviationLevel | null;
}

export interface CompleteIn {
  outcome: ReviewOutcome;
  notes?: string | null;
}

export interface PlaybookClauseIn {
  code: string;
  name: string;
  weight: number;
  definition: string;
  keywords: string[];
  cuad_categories: string[];
  preferred: string;
  fallback: string;
  red_flag: string;
  /** Not in the v1 contract; the backend playbook model has it. Sent back unchanged when present. */
  when_missing?: "flag" | "compliant";
}

export interface PlaybookClauseOut extends PlaybookClauseIn {
  id: string;
}

export interface PlaybookOut {
  id: string;
  version_label: string;
  notes: string | null;
  published_at: string;
  published_by: UserOut | null;
  is_current: boolean;
  clauses: PlaybookClauseOut[];
}

export interface PlaybookVersionSummary {
  id: string;
  version_label: string;
  notes: string | null;
  published_at: string;
  published_by: UserOut | null;
  is_current: boolean;
  clause_count: number;
  review_count: number;
}

export interface PublishPlaybookIn {
  version_label: string;
  notes: string;
  clauses: PlaybookClauseIn[];
}

export interface AuditEventOut {
  id: string;
  occurred_at: string;
  user: UserOut | null;
  entity_type: string;
  entity_id: string;
  event_type: string;
  payload: Record<string, unknown>;
}

export interface DashboardOut {
  totals: { contracts: number; awaiting_review: number; escalated: number; completed: number };
  by_tier: { tier: RiskTier; count: number }[];
  by_status: { status: ContractStatus; count: number }[];
  top_deviations: { clause_code: string; clause_name: string; count: number }[];
  avg_review_minutes: number | null;
  ai_agreement_rate: number | null;
  reviews_by_week: { week_start: string; count: number }[];
}

export interface ContractFilters {
  tier?: RiskTier | "";
  status?: ContractStatus | "";
  queue?: Queue | "";
  supplier?: string;
}

export interface AuditFilters {
  entity_type?: string;
  entity_id?: string;
  limit?: number;
}
