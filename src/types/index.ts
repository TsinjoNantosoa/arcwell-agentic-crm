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
}
export interface AutomationRun {
  id: string;
  automationId: string;
  started: string;
  duration: string;
  status: "SUCCESS" | "RUNNING" | "FAILED" | "RETRYING";
  trigger: string;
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
