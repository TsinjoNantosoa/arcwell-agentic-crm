import {
  accounts,
  auditEvents,
  automations,
  automationRuns,
  documents,
  initialApprovals,
  leads,
  opportunities,
  tasks,
} from "../data/mock-data";
import type {
  Account,
  Approval,
  AuditEvent,
  Automation,
  AutomationRun,
  KnowledgeDocument,
  Lead,
  Opportunity,
  Task,
} from "../types";
import { apiClient, USE_MOCK_API } from "./api-client";

const mockOr = async <T>(value: T, endpoint: string): Promise<T> => {
  if (USE_MOCK_API) {
    await apiClient.mock();
    return structuredClone(value);
  }
  return apiClient.request<T>(endpoint);
};

export const crmApi = {
  leads: (): Promise<Lead[]> => mockOr(leads, "/leads"),
  lead: (id: string): Promise<Lead | undefined> =>
    mockOr(
      leads.find((lead) => lead.id === id),
      `/leads/${id}`,
    ),
  accounts: (): Promise<Account[]> => mockOr(accounts, "/accounts"),
  account: (id: string): Promise<Account | undefined> =>
    mockOr(
      accounts.find((account) => account.id === id),
      `/accounts/${id}`,
    ),
  opportunities: (): Promise<Opportunity[]> =>
    mockOr(opportunities, "/opportunities"),
  tasks: (): Promise<Task[]> => mockOr(tasks, "/tasks"),
  approvals: (): Promise<Approval[]> => mockOr(initialApprovals, "/approvals"),
  documents: (): Promise<KnowledgeDocument[]> =>
    mockOr(documents, "/knowledge/documents"),
  automations: (): Promise<Automation[]> => mockOr(automations, "/automations"),
  automationRuns: (): Promise<AutomationRun[]> =>
    mockOr(automationRuns, "/automations/runs"),
  audit: (): Promise<AuditEvent[]> => mockOr(auditEvents, "/audit"),
};

export const queryKeys = {
  leads: ["leads"] as const,
  accounts: ["accounts"] as const,
  opportunities: ["opportunities"] as const,
  tasks: ["tasks"] as const,
  approvals: ["approvals"] as const,
  documents: ["documents"] as const,
  automations: ["automations"] as const,
  automationRuns: ["automation-runs"] as const,
  audit: ["audit"] as const,
};
