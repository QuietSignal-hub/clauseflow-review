// Contract-shaped sample responses (docs/design/api-contract.md) for rendering tests.
import type {
  AuditEventOut,
  CompareOut,
  ConfigOut,
  ContractDetail,
  ContractSummary,
  DashboardOut,
  FindingOut,
  PagesOut,
  PlaybookOut,
  PlaybookVersionSummary,
  ReviewOut,
  UserOut,
} from "../api/types";

export const users: Record<string, UserOut> = {
  marcus: { id: "u-marcus", email: "marcus@northfield.example", display_name: "Marcus Reed", roles: ["Requester"] },
  priya: { id: "u-priya", email: "priya@northfield.example", display_name: "Priya Shah", roles: ["Reviewer"] },
  elena: { id: "u-elena", email: "elena@northfield.example", display_name: "Elena Torres", roles: ["Counsel"] },
  alex: { id: "u-alex", email: "alex@northfield.example", display_name: "Alex Kim", roles: ["Admin"] },
};

export const config: ConfigOut = {
  app_version: "1.0.0",
  auth_mode: "demo",
  llm_provider: "baseline",
  engine_label: "Rules baseline (no AI)",
  entra: null,
  max_upload_mb: 20,
  max_pages: 50,
  contract_types: ["MSA", "Supply Agreement", "SOW", "NDA", "Amendment", "Other"],
  categories: ["Direct materials", "Indirect materials", "Services", "Logistics", "IT & software", "Other"],
};

const NOW = "2026-11-21T15:04:00Z";

export const contractSummary: ContractSummary = {
  id: "c-1",
  supplier_name: "Apex Precision Castings",
  contract_type: "MSA",
  estimated_value: 250000,
  category: "Direct materials",
  status: "in_review",
  queue: "contract_manager",
  risk_tier: "Medium",
  risk_score: 38,
  latest_version_no: 2,
  latest_review_id: "r-2",
  outcome: null,
  uploaded_by: users.marcus,
  created_at: NOW,
  updated_at: NOW,
};

export const contractDetail: ContractDetail = {
  ...contractSummary,
  outcome_notes: null,
  versions: [
    {
      id: "v-2",
      version_no: 2,
      filename: "apex-msa-v2.pdf",
      page_count: 2,
      size_bytes: 48213,
      sha256: "abc",
      uploaded_at: NOW,
      uploaded_by: users.marcus,
      review: { id: "r-2", status: "ready", risk_tier: "Medium", risk_score: 38, error: null },
    },
    {
      id: "v-1",
      version_no: 1,
      filename: "apex-msa.pdf",
      page_count: 2,
      size_bytes: 47000,
      sha256: "def",
      uploaded_at: NOW,
      uploaded_by: users.marcus,
      review: { id: "r-1", status: "completed", risk_tier: "High", risk_score: 63, error: null },
    },
  ],
};

const QUOTE = "IN NO EVENT SHALL SUPPLIER'S AGGREGATE LIABILITY EXCEED THE FEES PAID IN THE THREE (3) MONTHS PRECEDING THE CLAIM.";

const rule = { preferred: "Mutual cap at 12 months' fees", fallback: "Cap at total contract value", red_flag: "Cap below 6 months' fees" };

export const findings: FindingOut[] = [
  {
    id: "f-1",
    clause_code: "C1",
    clause_name: "Limitation of liability",
    weight: 5,
    deviation_level: "D3",
    severity: 3,
    rationale: "Supplier's liability is capped at 3 months' fees, below the 6-month red-flag threshold.",
    negotiation_point: "Ask for a mutual cap equal to 12 months' fees.",
    source_text: QUOTE,
    page_no: 2,
    confidence: 0.92,
    verified: true,
    needs_human_check: false,
    playbook_rule: rule,
    decision_state: "pending",
    effective_level: "D3",
    decisions: [],
  },
  {
    id: "f-2",
    clause_code: "C8",
    clause_name: "Audit rights",
    weight: 3,
    deviation_level: "DM",
    severity: 2,
    rationale: "No audit clause was found.",
    negotiation_point: "Add an annual audit right on reasonable notice.",
    source_text: null,
    page_no: null,
    confidence: null,
    verified: false,
    needs_human_check: false,
    playbook_rule: rule,
    decision_state: "overridden",
    effective_level: "D1",
    decisions: [
      {
        id: "d-1",
        action: "override",
        reason: "Audit right is in the separate quality agreement.",
        override_level: "D1",
        decided_by: users.priya,
        decided_at: NOW,
      },
    ],
  },
  {
    id: "f-3",
    clause_code: "C4",
    clause_name: "Governing law",
    weight: 2,
    deviation_level: "D1",
    severity: 1,
    rationale: "Delaware law is a US state, inside the fallback.",
    negotiation_point: "",
    source_text: "This Agreement is governed by the laws of the State of Delaware.",
    page_no: 1,
    confidence: 0.4,
    verified: true,
    needs_human_check: true,
    playbook_rule: rule,
    decision_state: "accepted",
    effective_level: "D1",
    decisions: [],
  },
];

export const review: ReviewOut = {
  id: "r-2",
  contract_id: "c-1",
  document_version_id: "v-2",
  version_no: 2,
  supplier_name: "Apex Precision Castings",
  contract_type: "MSA",
  contract_status: "in_review",
  status: "ready",
  error: null,
  risk_score: 38,
  risk_tier: "Medium",
  final_risk_score: 30,
  final_risk_tier: "Medium",
  engine: "baseline",
  model_version: "rules-baseline-v1",
  prompt_versions: [],
  playbook_version: "1.0",
  page_count: 2,
  started_at: NOW,
  completed_at: NOW,
  first_opened_at: NOW,
  decided_at: null,
  outcome: null,
  outcome_notes: null,
  decided_by: null,
  has_previous_version: true,
  permissions: { can_decide: true, can_complete: false, can_export: true },
  findings,
};

export const pages: PagesOut = {
  pages: [
    { page_no: 1, text: "MASTER SUPPLY AGREEMENT\n6.1 This Agreement is governed by the laws of the State of Delaware." },
    {
      page_no: 2,
      text: "9. LIMITATION OF LIABILITY\n9.1 IN NO EVENT SHALL SUPPLIER'S AGGREGATE LIABILITY EXCEED THE FEES PAID\nIN THE THREE (3) MONTHS PRECEDING THE CLAIM.",
    },
  ],
};

export const compare: CompareOut = {
  previous_review_id: "r-1",
  previous_version_no: 1,
  rows: [
    { clause_code: "C1", clause_name: "Limitation of liability", previous_level: "D3", current_level: "D3", change: "unchanged" },
    { clause_code: "C3", clause_name: "Auto-renewal", previous_level: "D3", current_level: "D1", change: "improved" },
  ],
};

export const playbook: PlaybookOut = {
  id: "p-1",
  version_label: "1.0",
  notes: "Initial playbook, seeded from playbook_v1.yaml.",
  published_at: NOW,
  published_by: null,
  is_current: true,
  clauses: [
    {
      id: "pc-1",
      code: "C1",
      name: "Limitation of liability",
      weight: 5,
      definition: "A clause that caps liability.",
      keywords: ["limitation of liability", "in no event"],
      cuad_categories: ["Cap On Liability"],
      preferred: rule.preferred,
      fallback: rule.fallback,
      red_flag: rule.red_flag,
      when_missing: "flag",
    },
  ],
};

export const playbookVersions: PlaybookVersionSummary[] = [
  {
    id: "p-1",
    version_label: "1.0",
    notes: playbook.notes,
    published_at: NOW,
    published_by: null,
    is_current: true,
    clause_count: 10,
    review_count: 2,
  },
];

export const audit: AuditEventOut[] = [
  {
    id: "a-1",
    occurred_at: NOW,
    user: users.priya,
    entity_type: "finding",
    entity_id: "f-2",
    event_type: "finding.decision",
    payload: { action: "override", override_level: "D1" },
  },
  {
    id: "a-2",
    occurred_at: NOW,
    user: null,
    entity_type: "review",
    entity_id: "r-2",
    event_type: "review.ready",
    payload: {},
  },
];

export const dashboard: DashboardOut = {
  totals: { contracts: 3, awaiting_review: 1, escalated: 1, completed: 1 },
  by_tier: [
    { tier: "Low", count: 1 },
    { tier: "Medium", count: 1 },
    { tier: "High", count: 1 },
  ],
  by_status: [{ status: "in_review", count: 1 }],
  top_deviations: [{ clause_code: "C3", clause_name: "Auto-renewal", count: 2 }],
  avg_review_minutes: null,
  ai_agreement_rate: 0.82,
  reviews_by_week: [{ week_start: "2026-11-16", count: 3 }],
};

/** Route table for the fetch mock: path (without query) -> body. */
export function fixtureRoutes(): Record<string, unknown> {
  return {
    "/api/config": config,
    "/api/demo-users": Object.values(users),
    "/api/contracts": [contractSummary],
    "/api/contracts/c-1": contractDetail,
    "/api/reviews/r-2": review,
    "/api/reviews/r-2/pages": pages,
    "/api/reviews/r-2/compare": compare,
    "/api/playbook": playbook,
    "/api/playbook/versions": playbookVersions,
    "/api/audit": audit,
    "/api/dashboard": dashboard,
  };
}
