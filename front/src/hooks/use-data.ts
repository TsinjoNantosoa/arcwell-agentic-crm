import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { dataProvider } from "../services/data-provider";
import { approvalsApi } from "../services/approvals.api";
import { automationsApi } from "../services/automations.api";
import { knowledgeApi } from "../services/knowledge.api";
import { callsApi } from "../services/calls.api";
import { integrationsApi } from "../services/integrations.api";

export const keys = {
  leads: ["leads"] as const,
  accounts: ["accounts"] as const,
  opportunities: ["opportunities"] as const,
  tasks: ["tasks"] as const,
  activities: ["activities"] as const,
  approvals: ["approvals"] as const,
  integrations: ["integrations"] as const,
  calls: ["calls"] as const,
  coaching: ["coaching"] as const,
  documents: ["documents"] as const,
  automations: ["automations"] as const,
  runs: ["automation-runs"] as const,
  audit: ["audit"] as const,
  dashboard: ["dashboard-summary"] as const,
};
export const useLeads = () =>
  useQuery({ queryKey: keys.leads, queryFn: () => dataProvider.getLeads() });
export const useLead = (id?: string) =>
  useQuery({
    queryKey: [...keys.leads, id],
    queryFn: () => dataProvider.getLead(id!),
    enabled: Boolean(id),
  });
export const useAccounts = () =>
  useQuery({
    queryKey: keys.accounts,
    queryFn: () => dataProvider.getAccounts(),
  });
export const useAccount = (id?: string) =>
  useQuery({
    queryKey: [...keys.accounts, id],
    queryFn: () => dataProvider.getAccount(id!),
    enabled: Boolean(id),
  });
export const useAccountIntelligence = (id?: string) =>
  useQuery({
    queryKey: ["account-intelligence", id],
    queryFn: () => dataProvider.getAccountIntelligence(id!),
    enabled: Boolean(id),
  });
export const useActivities = (accountId?: string) =>
  useQuery({
    queryKey: [...keys.activities, accountId],
    queryFn: () => dataProvider.getActivities(accountId),
  });
export const useOpportunities = (accountId?: string) =>
  useQuery({
    queryKey: [...keys.opportunities, accountId],
    queryFn: () => dataProvider.getOpportunities(accountId),
  });
export const useTasks = (accountId?: string) =>
  useQuery({
    queryKey: [...keys.tasks, accountId],
    queryFn: () => dataProvider.getTasks(accountId),
  });
export const useApprovals = () =>
  useQuery({ queryKey: keys.approvals, queryFn: approvalsApi.list });
export const useResolveApproval = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({
      id,
      status,
      reason,
    }: {
      id: string;
      status: "APPROVED" | "REJECTED";
      reason?: string;
    }) => approvalsApi.resolve(id, status, reason),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: keys.approvals });
      void client.invalidateQueries({ queryKey: keys.audit });
      void client.invalidateQueries({ queryKey: keys.leads });
      void client.invalidateQueries({ queryKey: keys.accounts });
      void client.invalidateQueries({ queryKey: keys.dashboard });
    },
  });
};
export const useIntegrations = () =>
  useQuery({
    queryKey: keys.integrations,
    queryFn: () => dataProvider.getIntegrations(),
  });
export const useIntegration = (id?: string) =>
  useQuery({
    queryKey: [...keys.integrations, id],
    queryFn: () => dataProvider.getIntegration(id!),
    enabled: Boolean(id),
  });
export const useSyncIntegration = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: integrationsApi.sync,
    onSuccess: () => void client.invalidateQueries({ queryKey: keys.integrations }),
  });
};
export const useCalls = () =>
  useQuery({ queryKey: keys.calls, queryFn: () => dataProvider.getCalls() });
export const useCall = (id?: string) =>
  useQuery({
    queryKey: [...keys.calls, id],
    queryFn: () => dataProvider.getCall(id!),
    enabled: Boolean(id),
  });
export const useSubmitCallProposals = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: callsApi.submitProposals,
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: keys.approvals });
      void client.invalidateQueries({ queryKey: keys.audit });
    },
  });
};
export const useCoaching = () =>
  useQuery({
    queryKey: keys.coaching,
    queryFn: () => dataProvider.getCoaching(),
  });
export const useKnowledgeDocuments = () =>
  useQuery({ queryKey: keys.documents, queryFn: knowledgeApi.list });
export const useUploadDocument = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: knowledgeApi.upload,
    onSuccess: () =>
      void client.invalidateQueries({ queryKey: keys.documents }),
  });
};
export const useAutomations = () =>
  useQuery({ queryKey: keys.automations, queryFn: automationsApi.list });
export const useAutomation = (id?: string) =>
  useQuery({
    queryKey: [...keys.automations, id],
    queryFn: () => automationsApi.detail(id!),
    enabled: Boolean(id),
  });
export const useAutomationRuns = () =>
  useQuery({ queryKey: keys.runs, queryFn: automationsApi.runs });
export const useAutomationRun = (id?: string) =>
  useQuery({
    queryKey: [...keys.runs, id],
    queryFn: () => automationsApi.run(id!),
    enabled: Boolean(id),
  });
export const useRetryAutomationRun = () => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: automationsApi.retry,
    onSuccess: () => void client.invalidateQueries({ queryKey: keys.runs }),
  });
};
export const useAuditEvents = () =>
  useQuery({
    queryKey: keys.audit,
    queryFn: () => dataProvider.getAuditEvents(),
  });
export const useDashboardSummary = () =>
  useQuery({
    queryKey: keys.dashboard,
    queryFn: () => dataProvider.getDashboardSummary(),
  });
export const useGlobalSearch = (query: string) =>
  useQuery({
    queryKey: ["global-search", query],
    queryFn: () => dataProvider.globalSearch(query),
    enabled: query.length >= 2,
    staleTime: 10_000,
  });
