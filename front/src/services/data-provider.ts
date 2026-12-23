import { apiClient, USE_MOCK_API } from "./api-client";
import { dashboardSummary, mockSnapshot } from "../data/mock-v2";
import type {
  Account,
  AccountIntelligence,
  Activity,
  Approval,
  AuditEvent,
  Automation,
  AutomationRun,
  Call,
  CoachingProfile,
  CRMIntegration,
  DashboardSummary,
  KnowledgeDocument,
  Lead,
  Opportunity,
  Task,
} from "../types";

export interface DataProvider {
  getLeads(): Promise<Lead[]>;
  getLead(id: string): Promise<Lead | null>;
  getAccounts(): Promise<Account[]>;
  getAccount(id: string): Promise<Account | null>;
  getAccountIntelligence(id: string): Promise<AccountIntelligence | null>;
  analyzeAccount(id: string): Promise<AccountIntelligence | null>;
  getActivities(accountId?: string): Promise<Activity[]>;
  getOpportunities(accountId?: string): Promise<Opportunity[]>;
  getTasks(accountId?: string): Promise<Task[]>;
  getApprovals(): Promise<Approval[]>;
  resolveApproval(
    id: string,
    status: "APPROVED" | "REJECTED",
    reason?: string,
  ): Promise<Approval>;
  getIntegrations(): Promise<CRMIntegration[]>;
  getIntegration(id: string): Promise<CRMIntegration | null>;
  syncIntegration(id: string): Promise<SyncRunResult>;
  getCalls(): Promise<Call[]>;
  getCall(id: string): Promise<Call | null>;
  submitCallProposals(id: string): Promise<Approval[]>;
  getCoaching(): Promise<CoachingProfile[]>;
  getKnowledgeDocuments(): Promise<KnowledgeDocument[]>;
  uploadDocument(file: File): Promise<KnowledgeDocument>;
  getAutomations(): Promise<Automation[]>;
  getAutomation(id: string): Promise<Automation | null>;
  getAutomationRuns(): Promise<AutomationRun[]>;
  getAutomationRun(id: string): Promise<AutomationRun | null>;
  retryAutomationRun(id: string): Promise<AutomationRun>;
  getAuditEvents(): Promise<AuditEvent[]>;
  getDashboardSummary(): Promise<DashboardSummary>;
  globalSearch(query: string): Promise<
    Array<{
      name: string;
      meta: string;
      path: string;
      kind: "Lead" | "Account";
    }>
  >;
}

export interface SyncRunResult {
  id: string;
  status: "QUEUED" | "RUNNING" | "SUCCESS" | "PARTIAL_SUCCESS" | "FAILED";
  recordsRead: number;
  recordsCreated: number;
  recordsUpdated: number;
  recordsSkipped: number;
  recordsFailed: number;
  durationMs: number;
  requestId: string;
  correlationId: string;
}

const approvalState = structuredClone(mockSnapshot.approvals);
let documentState = structuredClone(mockSnapshot.documents);
let auditState = structuredClone(mockSnapshot.auditEvents);
const runState = structuredClone(mockSnapshot.automationRuns);
const wait = (ms = 260) => apiClient.mock(ms);

const mockProvider: DataProvider = {
  async getLeads() {
    await wait();
    return structuredClone(mockSnapshot.leads);
  },
  async getLead(id) {
    await wait(160);
    return structuredClone(
      mockSnapshot.leads.find((item) => item.id === id) ?? null,
    );
  },
  async getAccounts() {
    await wait();
    return structuredClone(mockSnapshot.accounts);
  },
  async getAccount(id) {
    await wait(160);
    return structuredClone(
      mockSnapshot.accounts.find((item) => item.id === id) ?? null,
    );
  },
  async getAccountIntelligence(id) {
    await wait(220);
    return structuredClone(
      mockSnapshot.accountIntelligence.find((item) => item.accountId === id) ??
        null,
    );
  },
  analyzeAccount(id) {
    return this.getAccountIntelligence(id);
  },
  async getActivities() {
    await wait(180);
    return structuredClone(mockSnapshot.activities);
  },
  async getOpportunities(accountId) {
    await wait(180);
    const account = accountId
      ? mockSnapshot.accounts.find((item) => item.id === accountId)
      : undefined;
    return structuredClone(
      account
        ? mockSnapshot.opportunities.filter(
            (item) => item.company === account.name,
          )
        : mockSnapshot.opportunities,
    );
  },
  async getTasks(accountId) {
    await wait(180);
    const account = accountId
      ? mockSnapshot.accounts.find((item) => item.id === accountId)
      : undefined;
    return structuredClone(
      account
        ? mockSnapshot.tasks.filter((item) => item.relatedTo === account.name)
        : mockSnapshot.tasks,
    );
  },
  async getApprovals() {
    await wait();
    return structuredClone(approvalState);
  },
  async resolveApproval(id, status, reason) {
    await wait(520);
    const approval = approvalState.find((item) => item.id === id);
    if (!approval) throw new Error("Approval not found");
    approval.status = status;
    approval.rejectionReason = reason;
    auditState = [
      {
        id: `aud-${crypto.randomUUID()}`,
        timestamp: "Just now",
        user: "Current demo user",
        event: `AI_ACTION_${status}`,
        resource: approval.resource,
        action: approval.actionType,
        requestId: approval.requestId ?? `req_${crypto.randomUUID()}`,
        status: "Success",
        before: { value: approval.currentValue },
        after: { value: approval.proposedValue, reason },
      },
      ...auditState,
    ];
    return structuredClone(approval);
  },
  async getIntegrations() {
    await wait();
    return structuredClone(mockSnapshot.integrations);
  },
  async getIntegration(id) {
    await wait(180);
    return structuredClone(
      mockSnapshot.integrations.find((item) => item.id === id) ?? null,
    );
  },
  async syncIntegration(id) {
    await wait(400);
    return {
      id: `sync-${crypto.randomUUID()}`,
      status: "SUCCESS",
      recordsRead: 0,
      recordsCreated: 0,
      recordsUpdated: 0,
      recordsSkipped: 0,
      recordsFailed: 0,
      durationMs: 0,
      requestId: `req_${id}`,
      correlationId: `corr_${id}`,
    };
  },
  async getCalls() {
    await wait();
    return structuredClone(mockSnapshot.calls);
  },
  async getCall(id) {
    await wait(190);
    return structuredClone(
      mockSnapshot.calls.find((item) => item.id === id) ?? null,
    );
  },
  async submitCallProposals() {
    await wait(520);
    return structuredClone(
      approvalState.filter((item) => item.status === "PENDING"),
    );
  },
  async getCoaching() {
    await wait();
    return structuredClone(mockSnapshot.coachingProfiles);
  },
  async getKnowledgeDocuments() {
    await wait();
    return structuredClone(documentState);
  },
  async uploadDocument(file) {
    await wait(480);
    const document: KnowledgeDocument = {
      id: `doc-${crypto.randomUUID()}`,
      filename: file.name,
      type: file.name.split(".").pop()?.toUpperCase() ?? "FILE",
      size: `${Math.max(0.1, file.size / 1024 / 1024).toFixed(1)} MB`,
      status: "Processing",
      chunks: 0,
      uploadedBy: "Current demo user",
      createdAt: "Just now",
      access: "Sales",
    };
    documentState = [document, ...documentState];
    return structuredClone(document);
  },
  async getAutomations() {
    await wait();
    return structuredClone(mockSnapshot.automations);
  },
  async getAutomation(id) {
    await wait(180);
    return structuredClone(
      mockSnapshot.automations.find((item) => item.id === id) ?? null,
    );
  },
  async getAutomationRuns() {
    await wait();
    return structuredClone(runState);
  },
  async getAutomationRun(id) {
    await wait(180);
    return structuredClone(runState.find((item) => item.id === id) ?? null);
  },
  async retryAutomationRun(id) {
    await wait(650);
    const run = runState.find((item) => item.id === id);
    if (!run) throw new Error("Run not found");
    run.status = "RETRYING";
    run.nodes = run.nodes?.map((node) =>
      node.status === "FAILED"
        ? {
            ...node,
            status: "RETRYING" as const,
            attempt: (node.attempt ?? 1) + 1,
          }
        : node,
    );
    return structuredClone(run);
  },
  async getAuditEvents() {
    await wait();
    return structuredClone(auditState);
  },
  async getDashboardSummary() {
    await wait();
    return dashboardSummary();
  },
  async globalSearch(query) {
    await wait(100);
    const normalized = query.toLowerCase();
    return [
      ...mockSnapshot.leads.map((lead) => ({
        name: `${lead.firstName} ${lead.lastName}`,
        meta: lead.company,
        path: `/leads/${lead.id}`,
        kind: "Lead" as const,
      })),
      ...mockSnapshot.accounts.map((account) => ({
        name: account.name,
        meta: account.industry,
        path: `/accounts/${account.id}`,
        kind: "Account" as const,
      })),
    ]
      .filter((item) =>
        `${item.name} ${item.meta}`.toLowerCase().includes(normalized),
      )
      .slice(0, 8);
  },
};

const realProvider: DataProvider = {
  getLeads: () => apiClient.request("/leads"),
  getLead: (id) => apiClient.request(`/leads/${id}`),
  getAccounts: () => apiClient.request("/accounts"),
  getAccount: (id) => apiClient.request(`/accounts/${id}`),
  getAccountIntelligence: (id) =>
    apiClient.request(`/ai/accounts/${id}/context`),
  analyzeAccount: (id) =>
    apiClient.request(`/ai/accounts/${id}/analyze`, { method: "POST" }),
  getActivities: (id) =>
    apiClient.request(id ? `/accounts/${id}/activities` : "/activities"),
  getOpportunities: (id) =>
    apiClient.request(
      id ? `/opportunities?account_id=${id}` : "/opportunities",
    ),
  getTasks: (id) =>
    apiClient.request(id ? `/tasks?account_id=${id}` : "/tasks"),
  getApprovals: () => apiClient.request("/approvals"),
  resolveApproval: (id, status, reason) =>
    status === "APPROVED"
      ? apiClient.request(`/approvals/${id}/approve`, { method: "POST" })
      : apiClient.request(`/approvals/${id}/reject`, {
          method: "POST",
          body: JSON.stringify({ reason }),
        }),
  getIntegrations: () => apiClient.request("/integrations"),
  getIntegration: (id) => apiClient.request(`/integrations/${id}`),
  syncIntegration: (id) =>
    apiClient.request(`/integrations/${id}/sync`, { method: "POST" }),
  getCalls: () => apiClient.request("/calls"),
  getCall: (id) => apiClient.request(`/calls/${id}`),
  submitCallProposals: (id) =>
    apiClient.request(`/calls/${id}/proposals`, { method: "POST" }),
  getCoaching: () => apiClient.request("/coaching"),
  getKnowledgeDocuments: () => apiClient.request("/knowledge/documents"),
  uploadDocument: (file) => {
    const form = new FormData();
    form.append("file", file);
    return apiClient.request("/knowledge/documents", {
      method: "POST",
      body: form,
    });
  },
  getAutomations: () => apiClient.request("/automations"),
  getAutomation: (id) => apiClient.request(`/automations/${id}`),
  getAutomationRuns: () => apiClient.request("/automation-runs"),
  getAutomationRun: (id) => apiClient.request(`/automation-runs/${id}`),
  retryAutomationRun: (id) =>
    apiClient.request(`/automation-runs/${id}/retry`, { method: "POST" }),
  getAuditEvents: () => apiClient.request("/audit"),
  getDashboardSummary: () => apiClient.request("/dashboard/summary"),
  globalSearch: (query) =>
    apiClient.request(`/search?q=${encodeURIComponent(query)}`),
};

export const dataProvider: DataProvider = USE_MOCK_API
  ? mockProvider
  : realProvider;
