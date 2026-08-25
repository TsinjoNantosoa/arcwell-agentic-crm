import {
  accounts,
  activities,
  auditEvents,
  automations,
  automationRuns,
  documents,
  initialApprovals,
  leads,
  opportunities,
  pipelineData,
  sourceData,
  activityData,
  tasks,
} from "./mock-data";
import type {
  AccountIntelligence,
  Approval,
  Automation,
  AutomationRun,
  Call,
  CoachingProfile,
  Contact,
  CRMIntegration,
  DashboardSummary,
  Activity,
  AuditEvent,
  KnowledgeDocument,
} from "../types";

const primaryNames = [
  "John Smith",
  "Maya Patel",
  "Owen Brooks",
  "Aisha Diallo",
  "Leo Martin",
  "Sofia Reyes",
  "Daniel Kim",
  "Nora Bennett",
  "Ethan Williams",
  "Priya Shah",
];

export const contacts: Contact[] = accounts.flatMap((account, index) => {
  const [firstName = "Primary", lastName = "Contact"] = (
    primaryNames[index] ?? `Contact ${index + 1}`
  ).split(" ");
  return [
    {
      id: `contact-${index * 3 + 1}`,
      accountId: account.id,
      firstName,
      lastName,
      jobTitle: index % 2 ? "VP Sales" : "VP Operations",
      email: `${firstName.toLowerCase()}.${lastName.toLowerCase()}@${account.website}`,
      phone: `+1 415 555 ${2100 + index}`,
      isPrimary: true,
    },
    {
      id: `contact-${index * 3 + 2}`,
      accountId: account.id,
      firstName: ["Elena", "Marcus", "Nina"][index % 3] ?? "Elena",
      lastName: ["Park", "Cole", "Ahmed"][index % 3] ?? "Park",
      jobTitle: "IT Director",
      email: `it.${index + 1}@${account.website}`,
      phone: `+1 415 555 ${2200 + index}`,
      isPrimary: false,
    },
    {
      id: `contact-${index * 3 + 3}`,
      accountId: account.id,
      firstName: ["David", "Lucia", "Samir"][index % 3] ?? "David",
      lastName: ["Ng", "Costa", "Khan"][index % 3] ?? "Ng",
      jobTitle: "Finance Director",
      email: `finance.${index + 1}@${account.website}`,
      phone: `+1 415 555 ${2300 + index}`,
      isPrimary: false,
    },
  ];
});

export const accountIntelligence: AccountIntelligence[] = accounts.map(
  (account, index) => {
    const primary = contacts.find(
      (contact) => contact.accountId === account.id && contact.isPrimary,
    )!;
    const interest =
      [
        "workflow automation",
        "revenue intelligence",
        "AI governance",
        "CRM modernization",
        "sales process automation",
      ][index % 5] ?? "workflow automation";
    const objection =
      [
        "pricing",
        "security review",
        "implementation timeline",
        "data residency",
      ][index % 4] ?? "pricing";
    return {
      accountId: account.id,
      primaryContactId: primary.id,
      summary: `${account.name} is evaluating Arcwell for ${interest}. ${primary.firstName} confirmed an active business need and involved Operations, IT, and Finance in the evaluation. The main remaining concern is ${objection}.`,
      mainInterest: interest,
      objections: [
        objection,
        index % 2 ? "procurement process" : "implementation timeline",
      ],
      recommendation: `Send ${account.name} a tailored ${interest} proposal and schedule a stakeholder review within 24 hours.`,
      recommendationReason: `${primary.firstName} showed high buying intent and the account's latest engagement supports moving to the next stage.`,
      confidence: Math.max(72, Math.min(96, account.score + 7)),
      emailSubject: `Next steps for ${account.name}'s ${interest} initiative`,
      emailBody: `Hi ${primary.firstName},\n\nThank you for the discussion. Based on ${account.name}'s priorities, I prepared a tailored proposal covering ${interest}, governance, and rollout support.\n\nWould Thursday work for a 30-minute review with your Operations and IT stakeholders?\n\nBest,\n${account.owner}`,
      evidence: [
        "Product discussion completed",
        "Business need confirmed",
        `${primary.jobTitle} engaged`,
        `Main concern: ${objection}`,
      ],
      requestId: `req_ai_${9400 + index}`,
      correlationId: `corr_${account.id}_${20260825 + index}`,
    };
  },
);

const transcriptFor = (agent: string, customer: string, company: string) => [
  {
    id: "seg-1",
    startSeconds: 0,
    timestamp: "00:00",
    speaker: agent,
    role: "AGENT" as const,
    text: `Thanks for joining today. I'd like to understand how ${company} currently manages customer workflows.`,
  },
  {
    id: "seg-2",
    startSeconds: 18,
    timestamp: "00:18",
    speaker: customer,
    role: "CUSTOMER" as const,
    text: "Our main concern is scaling the process without losing governance. Pricing and implementation time are important for us.",
  },
  {
    id: "seg-3",
    startSeconds: 76,
    timestamp: "01:16",
    speaker: agent,
    role: "AGENT" as const,
    text: "Which teams need to approve the rollout, and what outcome would make the investment successful?",
  },
  {
    id: "seg-4",
    startSeconds: 128,
    timestamp: "02:08",
    speaker: customer,
    role: "CUSTOMER" as const,
    text: "Operations owns the project. IT and Finance will review security and commercial terms. We want to launch this quarter.",
  },
  {
    id: "seg-5",
    startSeconds: 312,
    timestamp: "05:12",
    speaker: agent,
    role: "AGENT" as const,
    text: "I'll send a proposal with the rollout plan and arrange a technical security review for the stakeholder group.",
  },
  {
    id: "seg-6",
    startSeconds: 428,
    timestamp: "07:08",
    speaker: customer,
    role: "CUSTOMER" as const,
    text: "That works. Please include Enterprise pricing and the implementation timeline.",
  },
];

export const calls: Call[] = Array.from({ length: 16 }, (_, index) => {
  const account = accounts[index % accounts.length]!;
  const contact = contacts.find(
    (item) => item.accountId === account.id && item.isPrimary,
  )!;
  const quality = 78 + (index % 14);
  return {
    id: `call-${index + 1}`,
    accountId: account.id,
    contactId: contact.id,
    contactName: `${contact.firstName} ${contact.lastName}`,
    company: account.name,
    salesAgent: account.owner,
    occurredAt:
      index === 0
        ? "Aug 25, 2026 · 2:32 PM"
        : `Aug ${24 - (index % 12)}, 2026 · ${9 + (index % 7)}:15 AM`,
    durationSeconds: 1122 - index * 19,
    provider:
      index % 5 === 4 ? "Manual upload" : index % 2 ? "Twilio" : "Plivo",
    sentiment: index % 7 === 6 ? "NEUTRAL" : "POSITIVE",
    intent: index % 5 === 4 ? "MEDIUM" : "HIGH",
    disposition:
      index % 3 === 0
        ? "Demo completed"
        : index % 3 === 1
          ? "Discovery completed"
          : "Follow-up scheduled",
    followUpRequired: index % 4 !== 3,
    status: index === 14 ? "PROCESSING" : index === 15 ? "FAILED" : "ANALYZED",
    summary: `${contact.firstName} expressed strong interest in ${accountIntelligence[index % accounts.length]!.mainInterest}. Pricing and implementation timeline remain the main objections. Operations is sponsoring the evaluation and requested a clear next step.`,
    objections: accountIntelligence[index % accounts.length]!.objections,
    quality: {
      overall: quality,
      scriptAdherence: 88 + (index % 7),
      discoveryQuality: 82 + (index % 10),
      objectionHandling: 76 + (index % 11),
      nextStepClarity: 89 + (index % 7),
      talkRatio: 44,
      listenRatio: 56,
    },
    confidence: 88 + (index % 7),
    transcript: transcriptFor(account.owner, contact.firstName, account.name),
    requestId: `req_call_${9500 + index}`,
    correlationId: `corr_call_${account.id}_${index + 1}`,
    proposedActions: [
      {
        type: "Call disposition",
        currentValue: "OPEN",
        proposedValue: "COMPLETED",
      },
      {
        type: "Lead status",
        currentValue: "CONTACTED",
        proposedValue: "QUALIFIED",
      },
      {
        type: "Add objection",
        currentValue: "—",
        proposedValue:
          accountIntelligence[
            index % accounts.length
          ]!.objections[0]!.toUpperCase(),
      },
      {
        type: "Create task",
        currentValue: "—",
        proposedValue: "Send tailored proposal tomorrow",
      },
    ],
  };
});

export const integrations: CRMIntegration[] = [
  {
    id: "suitecrm",
    name: "SuiteCRM",
    category: "Primary CRM",
    status: "CONNECTED",
    environment: "Demo",
    health: "Simulated",
    apiVersion: "REST API V8",
    authentication: "OAuth 2.0 · Configured",
    lastRequest: "38 sec ago",
    latencyMs: 84,
    webhookStatus: "Healthy",
    lastSync: "38 sec ago",
    permissions: [
      "accounts.read",
      "contacts.read",
      "leads.read",
      "tasks.propose",
    ],
    modules: [
      "Accounts",
      "Contacts",
      "Leads",
      "Opportunities",
      "Calls",
      "Emails",
      "Tasks",
    ].map((label, i) => ({
      id: label.toLowerCase(),
      label,
      enabled: true,
      recordCount: [10, 30, 25, 10, 16, 184, 30][i] ?? 0,
      direction: i < 6 ? "READ" : "BIDIRECTIONAL",
    })),
    mappings: [
      {
        id: "m1",
        sourceField: "accounts.id",
        targetField: "account_id",
        direction: "CRM_TO_ARCWELL",
        status: "ACTIVE",
      },
      {
        id: "m2",
        sourceField: "accounts.name",
        targetField: "company_name",
        direction: "CRM_TO_ARCWELL",
        status: "ACTIVE",
      },
      {
        id: "m3",
        sourceField: "contacts.email",
        targetField: "contact_email",
        direction: "CRM_TO_ARCWELL",
        status: "ACTIVE",
      },
      {
        id: "m4",
        sourceField: "leads.status",
        targetField: "lead_status",
        direction: "BIDIRECTIONAL",
        status: "ACTIVE",
      },
      {
        id: "m5",
        sourceField: "opportunities.sales_stage",
        targetField: "opportunity_stage",
        direction: "BIDIRECTIONAL",
        status: "ACTIVE",
        transformed: true,
      },
      {
        id: "m6",
        sourceField: "calls.recording_url",
        targetField: "recording_url",
        direction: "CRM_TO_ARCWELL",
        status: "ACTIVE",
      },
      {
        id: "m7",
        sourceField: "calls.duration",
        targetField: "call_duration",
        direction: "CRM_TO_ARCWELL",
        status: "ACTIVE",
        transformed: true,
      },
    ],
    accessPolicy: [
      {
        category: "READ",
        actions: [
          "Accounts",
          "Contacts",
          "Leads",
          "Activities",
          "Calls",
          "Emails",
          "Tasks",
        ],
      },
      {
        category: "CONTROLLED_WRITE",
        actions: [
          "Create task proposal",
          "Update lead proposal",
          "Create follow-up proposal",
        ],
      },
      {
        category: "REQUIRES_APPROVAL",
        actions: [
          "Change lead status",
          "Change opportunity stage",
          "Send customer communication",
          "Schedule external appointment",
        ],
      },
      {
        category: "FORBIDDEN",
        actions: [
          "Delete customer",
          "Export customer database",
          "Modify user permissions",
          "Change payment information",
        ],
      },
    ],
  },
  ...[
    ["plivo", "Plivo", "Call provider", 112],
    ["openai", "OpenAI", "AI provider", 812],
    ["qdrant", "Qdrant", "Vector database", 28],
    ["sendgrid", "SendGrid", "Email provider", 146],
    ["n8n", "n8n", "External automation", 94],
  ].map(([id, name, category, latency]) => ({
    id: id as string,
    name: name as string,
    category: category as string,
    status: "CONNECTED" as const,
    environment: "Demo" as const,
    health: "Simulated" as const,
    apiVersion: "Configured",
    authentication: "Configured",
    lastRequest: `${(Number(latency) % 50) + 12} sec ago`,
    latencyMs: latency as number,
    webhookStatus:
      name === "Qdrant" || name === "OpenAI"
        ? ("Not applicable" as const)
        : ("Healthy" as const),
    lastSync: "2 min ago",
    permissions: ["Scoped access", "Audit enabled"],
  })),
];

export const enrichedApprovals: Approval[] = initialApprovals.map(
  (approval, index) => ({
    ...approval,
    tool: index === 1 ? "create_task_proposal" : "update_lead_proposal",
    agent: "AI Sales Assistant",
    riskLevel: index === 2 ? "HIGH" : "MEDIUM",
    requestId: `req_93829${index + 2}`,
    correlationId: `corr_approval_${index + 1}`,
    toolArguments: {
      lead_id: index + 1,
      field: index === 1 ? "task" : "status",
      current_value: approval.currentValue,
      proposed_value: approval.proposedValue,
    },
    evidence:
      index === 0
        ? [
            "Demo completed",
            "Budget confirmed",
            "Decision-maker identified",
            "Pricing requested",
          ]
        : [
            "Customer request recorded",
            "CRM activity verified",
            "Next step identified",
          ],
    policyChecks: [
      { label: "Tool is allowlisted", status: "PASSED" },
      { label: "Input schema validated", status: "PASSED" },
      { label: "User authenticated", status: "PASSED" },
      { label: "Permission lead.update verified", status: "PASSED" },
      { label: "Resource access verified", status: "PASSED" },
      { label: "Business rules passed", status: "PASSED" },
      { label: "Human approval required", status: "WARNING" },
    ],
  }),
);

export const enrichedAutomations: Automation[] = automations.map(
  (automation, index) => ({
    ...automation,
    source: "SuiteCRM webhook",
    version: `v2.${4 - (index % 3)}`,
    owner: index % 2 ? "Revenue Operations" : "AI Platform",
    failures: index % 3,
  }),
);
export const enrichedRuns: AutomationRun[] = automationRuns.map(
  (run, index) => ({
    ...run,
    requestId: `req_run_${9382 - index}`,
    correlationId: `corr_run_${9382 - index}`,
    externalEventId: `evt_${293838 - index}`,
    idempotencyKey: `suitecrm:${run.trigger}:${9382 - index}`,
    signatureStatus: "VERIFIED",
    nodes: [
      {
        id: "n1",
        name: "Validate payload",
        type: "VALIDATION",
        status: "SUCCESS",
        durationMs: 84,
        input: { event: run.trigger },
        output: { valid: true },
      },
      {
        id: "n2",
        name: "Deduplicate event",
        type: "VALIDATION",
        status: "SUCCESS",
        durationMs: 32,
        output: { duplicate: false },
      },
      {
        id: "n3",
        name: "Lead enrichment",
        type: "TRANSFORM",
        status: run.status === "FAILED" ? "FAILED" : "SUCCESS",
        durationMs: 412,
        attempt: run.status === "FAILED" ? 2 : 1,
        maxAttempts: 4,
        error:
          run.status === "FAILED"
            ? "HTTP 429 · Provider rate limit"
            : undefined,
      },
      {
        id: "n4",
        name: "Calculate score",
        type: "TRANSFORM",
        status: run.status === "FAILED" ? "PENDING" : "SUCCESS",
        durationMs: 126,
        output: { score: 84 },
      },
      {
        id: "n5",
        name: "AI qualification",
        type: "AI",
        status: run.status === "FAILED" ? "PENDING" : "SUCCESS",
        durationMs: 832,
        model: "Configured AI Model",
        inputTokens: 1102,
        outputTokens: 182,
        estimatedCost: 0.0042,
        confidence: 91,
        output: { classification: "QUALIFIED", structured_output: "VALID" },
      },
      {
        id: "n6",
        name: "CRM proposal",
        type: "CRM",
        status: run.status === "FAILED" ? "PENDING" : "SUCCESS",
        durationMs: 188,
        output: { approval_required: true },
      },
      {
        id: "n7",
        name: "Audit event",
        type: "AUDIT",
        status: run.status === "FAILED" ? "PENDING" : "SUCCESS",
        durationMs: 41,
        output: { request_id: `req_run_${9382 - index}` },
      },
    ],
  }),
);

export const coachingProfiles: CoachingProfile[] = [
  {
    userId: "usr-1",
    name: "Sarah Jones",
    role: "Sales Manager",
    callsAnalyzed: 42,
    conversionRate: 31,
    score: 86,
    metrics: [
      { label: "Discovery", value: 91 },
      { label: "Product knowledge", value: 88 },
      { label: "Objection handling", value: 79 },
      { label: "Next-step clarity", value: 92 },
      { label: "Talk/listen balance", value: 83 },
    ],
    recommendation:
      "Pricing objections remain the main improvement opportunity. Instead of immediately discussing discounts, reinforce business value and ask one additional qualification question.",
    strengths: [
      "Clear next steps",
      "Strong discovery questions",
      "Concise product positioning",
    ],
    focusAreas: ["Pricing objection reframing", "Earlier stakeholder mapping"],
  },
  {
    userId: "usr-2",
    name: "Alex Morgan",
    role: "Senior Sales Rep",
    callsAnalyzed: 38,
    conversionRate: 28,
    score: 82,
    metrics: [
      { label: "Discovery", value: 86 },
      { label: "Product knowledge", value: 91 },
      { label: "Objection handling", value: 76 },
      { label: "Next-step clarity", value: 84 },
      { label: "Talk/listen balance", value: 79 },
    ],
    recommendation:
      "Leave more room for customer responses after technical questions and confirm the decision process before presenting the solution.",
    strengths: ["Technical fluency", "Product knowledge"],
    focusAreas: ["Talk/listen balance", "Decision-process discovery"],
  },
];

// The demo volume is generated deterministically while preserving the hand-written
// golden records used by the main ACME walkthrough.
export const expandedActivities: Activity[] = [
  ...activities,
  ...Array.from({ length: 45 }, (_, index): Activity => ({
    id: `act-generated-${index + 1}`,
    type: (["EMAIL", "CALL", "MEETING", "NOTE", "TASK"] as const)[index % 5]!,
    title: `${["Follow-up sent", "Discovery call", "Stakeholder meeting", "CRM note", "Next step created"][index % 5]} · ${accounts[index % accounts.length]?.name}`,
    description: `Demo activity linked to ${accounts[index % accounts.length]?.name} and its current commercial workflow.`,
    date: `${(index % 12) + 1}h ago`,
    user: ["Sarah Jones", "Alex Morgan", "Jamie Chen"][index % 3]!,
  })),
];

export const expandedApprovals: Approval[] = [
  ...enrichedApprovals,
  ...Array.from(
    { length: Math.max(0, 8 - enrichedApprovals.length) },
    (_, index) => ({
      ...enrichedApprovals[index % enrichedApprovals.length]!,
      id: `apr-generated-${index + 1}`,
      resource: `${leads[index + 5]?.firstName} ${leads[index + 5]?.lastName} · ${leads[index + 5]?.company}`,
      requestId: `req_approval_generated_${index + 1}`,
      correlationId: `corr_approval_generated_${index + 1}`,
    }),
  ),
];

export const expandedAutomations: Automation[] = [
  ...enrichedAutomations,
  ...Array.from(
    { length: Math.max(0, 8 - enrichedAutomations.length) },
    (_, index) => ({
      ...enrichedAutomations[index % enrichedAutomations.length]!,
      id: `auto-generated-${index + 1}`,
      name:
        [
          "Call Follow-up Governance",
          "At-risk Deal Alert",
          "Knowledge Re-indexing",
        ][index] ?? `CRM Workflow ${index + 1}`,
      trigger:
        ["call.completed", "opportunity.stalled", "document.uploaded"][index] ??
        "crm.updated",
      executions: 88 + index * 31,
    }),
  ),
];

export const expandedRuns: AutomationRun[] = Array.from(
  { length: 25 },
  (_, index) => ({
    ...enrichedRuns[index % enrichedRuns.length]!,
    id:
      index < enrichedRuns.length
        ? enrichedRuns[index]!.id
        : `run-generated-${index + 1}`,
    requestId: `req_run_${9300 + index}`,
    correlationId: `corr_run_${9300 + index}`,
  }),
);

export const expandedDocuments: KnowledgeDocument[] = [
  ...documents,
  ...Array.from({ length: Math.max(0, 10 - documents.length) }, (_, index) => ({
    ...documents[index % documents.length]!,
    id: `doc-generated-${index + 1}`,
    filename:
      [
        "CRM Data Policy.pdf",
        "Objection Playbook.md",
        "Security FAQ.pdf",
        "Implementation Guide.docx",
      ][index] ?? `Reference ${index + 1}.pdf`,
    chunks: 18 + index * 7,
  })),
];

export const expandedAuditEvents: AuditEvent[] = Array.from(
  { length: 50 },
  (_, index) => ({
    ...auditEvents[index % auditEvents.length]!,
    id:
      index < auditEvents.length
        ? auditEvents[index]!.id
        : `aud-generated-${index + 1}`,
    requestId: `req_audit_${9000 + index}`,
    timestamp:
      index < auditEvents.length
        ? auditEvents[index]!.timestamp
        : `${index + 1}h ago`,
  }),
);

export const dashboardSummary = (): DashboardSummary => ({
  totalLeads: leads.length,
  qualifiedLeads: leads.filter((lead) => lead.status === "QUALIFIED").length,
  hotLeads: leads.filter((lead) => lead.score >= 61).length,
  openOpportunities: opportunities.filter(
    (opportunity) => !["WON", "LOST"].includes(opportunity.stage),
  ).length,
  pipelineValue: opportunities
    .filter((opportunity) => !["WON", "LOST"].includes(opportunity.stage))
    .reduce((total, opportunity) => total + opportunity.amount, 0),
  pendingTasks: tasks.filter((task) => task.status !== "COMPLETED").length,
  pendingApprovals: expandedApprovals.filter(
    (approval) => approval.status === "PENDING",
  ).length,
  automationSuccessRate:
    expandedAutomations.reduce(
      (total, automation) => total + automation.successRate,
      0,
    ) / expandedAutomations.length,
  callQualityAverage:
    calls.reduce((total, call) => total + call.quality.overall, 0) /
    calls.length,
});

export const mockSnapshot = {
  accounts,
  accountIntelligence,
  activities: expandedActivities,
  activityData,
  approvals: expandedApprovals,
  auditEvents: expandedAuditEvents,
  automations: expandedAutomations,
  automationRuns: expandedRuns,
  calls,
  coachingProfiles,
  contacts,
  documents: expandedDocuments,
  integrations,
  leads,
  opportunities,
  pipelineData,
  sourceData,
  tasks,
};
