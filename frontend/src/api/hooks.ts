import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./client";
import type {
  AuditEventOut,
  AuditFilters,
  CompareOut,
  CompleteIn,
  ContractDetail,
  ContractFilters,
  ContractSummary,
  DashboardOut,
  DecisionIn,
  FindingOut,
  PagesOut,
  PlaybookOut,
  PlaybookVersionSummary,
  PublishPlaybookIn,
  ReviewOut,
} from "./types";

const POLL_MS = 2000;

export const queryKeys = {
  contracts: (filters: ContractFilters) => ["contracts", filters] as const,
  contract: (id: string) => ["contract", id] as const,
  review: (id: string) => ["review", id] as const,
  reviewPages: (id: string) => ["review", id, "pages"] as const,
  compare: (id: string) => ["review", id, "compare"] as const,
  playbook: () => ["playbook", "current"] as const,
  playbookVersions: () => ["playbook", "versions"] as const,
  playbookVersion: (id: string) => ["playbook", "version", id] as const,
  audit: (filters: AuditFilters) => ["audit", filters] as const,
  dashboard: () => ["dashboard"] as const,
};

export function useContracts(filters: ContractFilters) {
  return useQuery({
    queryKey: queryKeys.contracts(filters),
    queryFn: ({ signal }) =>
      api.get<ContractSummary[]>(
        "/api/contracts",
        { tier: filters.tier, status: filters.status, queue: filters.queue, supplier: filters.supplier },
        signal,
      ),
    // Keep the list fresh while anything is still being processed.
    refetchInterval: (query) => (query.state.data?.some((c) => c.status === "processing") ? 4000 : false),
  });
}

export function useContract(id: string) {
  return useQuery({
    queryKey: queryKeys.contract(id),
    queryFn: ({ signal }) => api.get<ContractDetail>(`/api/contracts/${id}`, undefined, signal),
    refetchInterval: (query) => (query.state.data?.status === "processing" ? POLL_MS : false),
  });
}

export function useReview(id: string) {
  return useQuery({
    queryKey: queryKeys.review(id),
    queryFn: ({ signal }) => api.get<ReviewOut>(`/api/reviews/${id}`, undefined, signal),
    refetchInterval: (query) => (query.state.data?.status === "processing" ? POLL_MS : false),
  });
}

export function useReviewPages(id: string, enabled = true) {
  return useQuery({
    queryKey: queryKeys.reviewPages(id),
    queryFn: ({ signal }) => api.get<PagesOut>(`/api/reviews/${id}/pages`, undefined, signal),
    enabled,
    staleTime: Infinity,
  });
}

export function useCompare(id: string, enabled: boolean) {
  return useQuery({
    queryKey: queryKeys.compare(id),
    queryFn: ({ signal }) => api.get<CompareOut>(`/api/reviews/${id}/compare`, undefined, signal),
    enabled,
  });
}

export function usePlaybook() {
  return useQuery({
    queryKey: queryKeys.playbook(),
    queryFn: ({ signal }) => api.get<PlaybookOut>("/api/playbook", undefined, signal),
  });
}

export function usePlaybookVersions() {
  return useQuery({
    queryKey: queryKeys.playbookVersions(),
    queryFn: ({ signal }) => api.get<PlaybookVersionSummary[]>("/api/playbook/versions", undefined, signal),
  });
}

export function usePlaybookVersion(id: string | null) {
  return useQuery({
    queryKey: queryKeys.playbookVersion(id ?? "none"),
    queryFn: ({ signal }) => api.get<PlaybookOut>(`/api/playbook/versions/${id}`, undefined, signal),
    enabled: Boolean(id),
  });
}

export function useAudit(filters: AuditFilters, enabled = true) {
  return useQuery({
    queryKey: queryKeys.audit(filters),
    queryFn: ({ signal }) =>
      api.get<AuditEventOut[]>(
        "/api/audit",
        { entity_type: filters.entity_type, entity_id: filters.entity_id, limit: filters.limit },
        signal,
      ),
    enabled,
  });
}

export function useDashboard() {
  return useQuery({
    queryKey: queryKeys.dashboard(),
    queryFn: ({ signal }) => api.get<DashboardOut>("/api/dashboard", undefined, signal),
  });
}

export interface UploadContractInput {
  file: File;
  supplier_name: string;
  contract_type: string;
  category: string;
  estimated_value: string;
}

export function useUploadContract() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: UploadContractInput) => {
      const form = new FormData();
      form.append("file", input.file);
      form.append("supplier_name", input.supplier_name.trim());
      form.append("contract_type", input.contract_type);
      form.append("category", input.category);
      form.append("estimated_value", input.estimated_value.trim());
      return api.upload<ContractDetail>("/api/contracts", form);
    },
    onSuccess: (contract) => {
      queryClient.setQueryData(queryKeys.contract(contract.id), contract);
      void queryClient.invalidateQueries({ queryKey: ["contracts"] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.dashboard() });
    },
  });
}

export function useUploadVersion(contractId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return api.upload<ContractDetail>(`/api/contracts/${contractId}/versions`, form);
    },
    onSuccess: (contract) => {
      queryClient.setQueryData(queryKeys.contract(contract.id), contract);
      void queryClient.invalidateQueries({ queryKey: ["contracts"] });
    },
  });
}

export function useDecision(reviewId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ findingId, input }: { findingId: string; input: DecisionIn }) =>
      api.post<FindingOut>(`/api/findings/${findingId}/decision`, input),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.review(reviewId), exact: true });
      void queryClient.invalidateQueries({ queryKey: ["contracts"] });
      void queryClient.invalidateQueries({ queryKey: ["contract"] });
    },
  });
}

export function useCompleteReview(reviewId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: CompleteIn) => api.post<ReviewOut>(`/api/reviews/${reviewId}/complete`, input),
    onSuccess: (review) => {
      queryClient.setQueryData(queryKeys.review(reviewId), review);
      void queryClient.invalidateQueries({ queryKey: ["contracts"] });
      void queryClient.invalidateQueries({ queryKey: ["contract"] });
      void queryClient.invalidateQueries({ queryKey: queryKeys.dashboard() });
    },
  });
}

export function usePublishPlaybook() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: PublishPlaybookIn) => api.post<PlaybookOut>("/api/playbook/versions", input),
    onSuccess: (playbook) => {
      queryClient.setQueryData(queryKeys.playbook(), playbook);
      void queryClient.invalidateQueries({ queryKey: ["playbook"] });
    },
  });
}
