import { dataProvider } from "./data-provider";

export const crmApi = {
  leads: () => dataProvider.getLeads(),
  lead: (id: string) => dataProvider.getLead(id),
  accounts: () => dataProvider.getAccounts(),
  account: (id: string) => dataProvider.getAccount(id),
  activities: (accountId?: string) => dataProvider.getActivities(accountId),
  opportunities: (accountId?: string) =>
    dataProvider.getOpportunities(accountId),
  tasks: (accountId?: string) => dataProvider.getTasks(accountId),
  approvals: () => dataProvider.getApprovals(),
  documents: () => dataProvider.getKnowledgeDocuments(),
  automations: () => dataProvider.getAutomations(),
  automationRuns: () => dataProvider.getAutomationRuns(),
  audit: () => dataProvider.getAuditEvents(),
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
