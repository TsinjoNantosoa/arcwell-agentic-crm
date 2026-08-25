export type Role = "ADMIN" | "MANAGER" | "SALES_REP";
export type LeadStatus =
  | "NEW"
  | "CONTACTED"
  | "QUALIFIED"
  | "PROPOSAL"
  | "NEGOTIATION"
  | "WON"
  | "LOST";
export type Priority = "LOW" | "MEDIUM" | "HIGH" | "URGENT";

export interface User {
  id: string;
  name: string;
  email: string;
  role: Role;
  avatar?: string;
}
export interface Lead {
  id: string;
  firstName: string;
  lastName: string;
  email: string;
  phone: string;
  companyId: string;
  company: string;
  jobTitle: string;
  source: string;
  status: LeadStatus;
  score: number;
  owner: string;
  lastActivity: string;
  createdAt: string;
  location: string;
}
export interface Account {
  id: string;
  name: string;
  industry: string;
  website: string;
  location: string;
  employees: number;
  status: "Prospect" | "Customer" | "At risk";
  owner: string;
  pipelineValue: number;
  score: number;
  opportunities: number;
  lastActivity: string;
  description: string;
}
export interface Opportunity {
  id: string;
  name: string;
  company: string;
  amount: number;
  currency: string;
  stage: LeadStatus;
  probability: number;
  expectedClose: string;
  owner: string;
  age: number;
}
export interface Task {
  id: string;
  title: string;
  relatedTo: string;
  priority: Priority;
  owner: string;
  dueDate: string;
  status: "OPEN" | "IN_PROGRESS" | "COMPLETED";
  category: string;
}
export interface Activity {
  id: string;
  type: "EMAIL" | "CALL" | "MEETING" | "NOTE" | "DEMO" | "TASK" | "SMS";
  title: string;
  description: string;
  date: string;
  user: string;
}
export interface Approval {
  id: string;
  actionType: string;
  resource: string;
  requestedBy: string;
  requestedAt: string;
  currentValue: string;
  proposedValue: string;
  reason: string;
  confidence: number;
  status: "PENDING" | "APPROVED" | "REJECTED";
  tool?: string;
  agent?: string;
  riskLevel?: "LOW" | "MEDIUM" | "HIGH";
  requestId?: string;
  correlationId?: string;
  policyChecks?: PolicyCheck[];
  evidence?: string[];
  toolArguments?: Record<string, unknown>;
  rejectionReason?: string;
}
export interface KnowledgeDocument {
  id: string;
  filename: string;
  type: string;
  size: string;
  status: "Uploaded" | "Processing" | "Indexed" | "Failed";
  chunks: number;
  uploadedBy: string;
  createdAt: string;
  access: string;
}
export interface Automation {
  id: string;
  name: string;
  description: string;
  trigger: string;
  active: boolean;
  steps: string[];
  executions: number;
  successRate: number;
  lastRun: string;
  avgDuration: string;
  source?: string;
  version?: string;
  owner?: string;
  failures?: number;
}
export interface AutomationRun {
  id: string;
  automationId: string;
  started: string;
  duration: string;
  status: "SUCCESS" | "RUNNING" | "FAILED" | "RETRYING";
  trigger: string;
  requestId?: string;
  correlationId?: string;
  externalEventId?: string;
  idempotencyKey?: string;
  signatureStatus?: "VERIFIED" | "FAILED";
  nodes?: AutomationNodeRun[];
}
export interface AuditEvent {
  id: string;
  timestamp: string;
  user: string;
  event: string;
  resource: string;
  action: string;
  requestId: string;
  status: "Success" | "Blocked" | "Failed";
  before?: Record<string, unknown>;
  after?: Record<string, unknown>;
}
export interface SourceCitation {
  document: string;
  page: number;
  excerpt: string;
}
export type Permission =
  | "lead.read"
  | "lead.update"
  | "approval.read"
  | "approval.approve"
  | "knowledge.write"
  | "audit.read"
  | "admin.settings";

export interface Contact {
  id: string;
  accountId: string;
  firstName: string;
  lastName: string;
  jobTitle: string;
  email: string;
  phone: string;
  isPrimary: boolean;
}
export interface AccountIntelligence {
  accountId: string;
  primaryContactId: string;
  summary: string;
  mainInterest: string;
  objections: string[];
  recommendation: string;
  recommendationReason: string;
  confidence: number;
  emailSubject: string;
  emailBody: string;
  evidence: string[];
  requestId: string;
  correlationId: string;
}
export interface PolicyCheck {
  label: string;
  status: "PASSED" | "WARNING" | "FAILED";
  detail?: string;
}
export interface CRMModule {
  id: string;
  label: string;
  enabled: boolean;
  recordCount: number;
  direction: "READ" | "WRITE" | "BIDIRECTIONAL";
}
export interface FieldMapping {
  id: string;
  sourceField: string;
  targetField: string;
  direction: "CRM_TO_ARCWELL" | "ARCWELL_TO_CRM" | "BIDIRECTIONAL";
  status: "ACTIVE" | "WARNING";
  transformed?: boolean;
}
export interface DataAccessPolicy {
  category: "READ" | "CONTROLLED_WRITE" | "REQUIRES_APPROVAL" | "FORBIDDEN";
  actions: string[];
}
export interface CRMIntegration {
  id: string;
  name: string;
  category: string;
  status: "CONNECTED" | "DEGRADED" | "NOT_CONFIGURED" | "SIMULATED";
  environment: "Production" | "Staging" | "Demo";
  health: "Healthy" | "Degraded" | "Simulated";
  apiVersion: string;
  authentication: string;
  lastRequest: string;
  latencyMs: number;
  webhookStatus: "Healthy" | "Degraded" | "Not applicable";
  lastSync: string;
  permissions: string[];
  modules?: CRMModule[];
  mappings?: FieldMapping[];
  accessPolicy?: DataAccessPolicy[];
}
export interface CallTranscriptSegment {
  id: string;
  startSeconds: number;
  timestamp: string;
  speaker: string;
  role: "AGENT" | "CUSTOMER";
  text: string;
}
export interface CallQualityScore {
  overall: number;
  scriptAdherence: number;
  discoveryQuality: number;
  objectionHandling: number;
  nextStepClarity: number;
  talkRatio: number;
  listenRatio: number;
}
export interface Call {
  id: string;
  accountId: string;
  contactId: string;
  contactName: string;
  company: string;
  salesAgent: string;
  occurredAt: string;
  durationSeconds: number;
  provider: "Plivo" | "Twilio" | "Manual upload";
  sentiment: "POSITIVE" | "NEUTRAL" | "NEGATIVE";
  intent: "HIGH" | "MEDIUM" | "LOW";
  disposition: string;
  followUpRequired: boolean;
  status: "ANALYZED" | "PROCESSING" | "FAILED";
  summary: string;
  objections: string[];
  quality: CallQualityScore;
  confidence: number;
  transcript: CallTranscriptSegment[];
  requestId: string;
  correlationId: string;
  proposedActions: Array<{
    type: string;
    currentValue: string;
    proposedValue: string;
  }>;
}
export interface CoachingProfile {
  userId: string;
  name: string;
  role: string;
  callsAnalyzed: number;
  conversionRate: number;
  score: number;
  metrics: Array<{ label: string; value: number }>;
  recommendation: string;
  strengths: string[];
  focusAreas: string[];
}
export interface AutomationNodeRun {
  id: string;
  name: string;
  type: "VALIDATION" | "TRANSFORM" | "AI" | "CRM" | "AUDIT";
  status: "SUCCESS" | "FAILED" | "RUNNING" | "PENDING" | "RETRYING";
  durationMs?: number;
  input?: Record<string, unknown>;
  output?: Record<string, unknown>;
  model?: string;
  inputTokens?: number;
  outputTokens?: number;
  estimatedCost?: number;
  confidence?: number;
  attempt?: number;
  maxAttempts?: number;
  error?: string;
}
export interface DashboardSummary {
  totalLeads: number;
  qualifiedLeads: number;
  hotLeads: number;
  openOpportunities: number;
  pipelineValue: number;
  pendingTasks: number;
  pendingApprovals: number;
  automationSuccessRate: number;
  callQualityAverage: number;
}
