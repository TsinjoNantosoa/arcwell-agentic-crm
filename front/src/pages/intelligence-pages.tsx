import { useRef, useState, type DragEvent } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Bot,
  Box,
  Check,
  CheckCircle2,
  ChevronDown,
  CircleDollarSign,
  Clock3,
  Cloud,
  Copy,
  Database,
  Download,
  FileText,
  Filter,
  Gauge,
  HardDrive,
  Lock,
  Mail,
  MessageSquare,
  MoreHorizontal,
  Network,
  Pause,
  Play,
  Plus,
  RefreshCcw,
  RotateCcw,
  Send,
  Server,
  Settings2,
  Shield,
  ShieldCheck,
  Sparkles,
  Trash2,
  Upload,
  Users,
  Workflow,
  XCircle,
  Zap,
} from "lucide-react";
import { toast } from "sonner";
import { useApp } from "../app/app-context";
import { can } from "../lib/utils";
import type { Approval, AuditEvent, SourceCitation } from "../types";
import {
  ApprovalCard,
  KpiCard,
  PageHeader,
  SourceCard,
} from "../components/shared";
import {
  Avatar,
  Badge,
  Button,
  Card,
  EmptyState,
  Modal,
  PageLoader,
  SearchInput,
} from "../components/ui";
import {
  useAutomation,
  useAutomationRun,
  useAutomationRuns,
  useAutomations,
  useDashboardSummary,
  useKnowledgeDocuments,
  useRetryAutomationRun,
} from "../hooks/use-data";
import { ResourceState } from "../components/resource-state";
import type { AutomationRun } from "../types";
import { aiApi } from "../services/ai.api";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: SourceCitation[];
  blocked?: boolean;
}
const starterMessages: ChatMessage[] = [
  {
    id: "m1",
    role: "assistant",
    content:
      "Good afternoon, Sarah. I can help you analyze accounts, prioritize follow-ups, and answer questions using your approved CRM and knowledge sources. What would you like to know?",
  },
];
const suggestions = [
  "Which leads need follow-up today?",
  "Summarize what happened with ACME this week",
  "What discount can I offer Enterprise customers?",
  "Which opportunities are at risk?",
];
export function AIAssistantPage() {
  const { data: dashboard } = useDashboardSummary();
  const { data: knowledge = [] } = useKnowledgeDocuments();
  const [messages, setMessages] = useState(starterMessages);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const ask = async (text = input) => {
    if (!text.trim() || loading) return;
    const user: ChatMessage = {
      id: `u-${crypto.randomUUID()}`,
      role: "user",
      content: text,
    };
    setMessages((m) => [...m, user]);
    setInput("");
    setLoading(true);
    try {
      const response = await aiApi.ask(text);
      const answer: ChatMessage = {
        id: `a-${crypto.randomUUID()}`,
        role: "assistant",
        ...response,
      };
      setMessages((m) => [...m, answer]);
    } finally {
      setLoading(false);
    }
  };
  return (
    <div className="assistant-page">
      <header className="assistant-header">
        <div>
          <span className="assistant-avatar">
            <Sparkles />
          </span>
          <div>
            <h1>AI Sales Assistant</h1>
            <p>
              <i />
              Grounded in CRM + 5 approved knowledge sources
            </p>
          </div>
        </div>
        <Button variant="outline" onClick={() => setMessages(starterMessages)}>
          <RefreshCcw />
          New conversation
        </Button>
      </header>
      <div className="assistant-body">
        <aside className="assistant-sidebar">
          <span className="eyebrow">SUGGESTED</span>
          {suggestions.map((q) => (
            <button onClick={() => void ask(q)} key={q}>
              <MessageSquare />
              {q}
            </button>
          ))}
          <Card className="assistant-context">
            <span>
              <Database />
              Active context
            </span>
            <div>
              <strong>CRM workspace</strong>
              <small>
                {dashboard?.totalLeads ?? 0} leads · Accounts, activities,
                calls, tasks
              </small>
            </div>
            <div>
              <strong>Knowledge base</strong>
              <small>
                {
                  knowledge.filter((document) => document.status === "Indexed")
                    .length
                }{" "}
                indexed · Pricing, sales, security
              </small>
            </div>
            <Badge tone="success" dot>
              Permissions applied
            </Badge>
          </Card>
        </aside>
        <main className="chat-panel">
          <div className="messages">
            {messages.map((message) => (
              <div
                className={`message ${message.role} ${message.blocked ? "blocked" : ""}`}
                key={message.id}
              >
                {message.role === "assistant" && (
                  <span className="message-avatar">
                    <Sparkles />
                  </span>
                )}
                <div>
                  {message.blocked && (
                    <>
                      <Badge tone="danger">
                        <Shield />
                        Request blocked
                      </Badge>
                      <Badge tone="warning">
                        Demo mode · simulated policy response
                      </Badge>
                    </>
                  )}
                  <p>{message.content}</p>
                  {message.sources && (
                    <div className="message-sources">
                      <span>Sources used</span>
                      {message.sources.map((source) => (
                        <SourceCard key={source.document} source={source} />
                      ))}
                    </div>
                  )}
                  {message.role === "assistant" && (
                    <div className="message-actions">
                      <button
                        onClick={() => {
                          navigator.clipboard.writeText(message.content);
                          toast.success("Answer copied");
                        }}
                      >
                        <Copy />
                        Copy
                      </button>
                      <button
                        onClick={() => toast.success("Answer regenerated")}
                      >
                        <RotateCcw />
                        Retry
                      </button>
                      <small>
                        AI can make mistakes. Verify important details.
                      </small>
                    </div>
                  )}
                </div>
              </div>
            ))}
            {loading && (
              <div className="message assistant">
                <span className="message-avatar">
                  <Sparkles />
                </span>
                <div className="typing">
                  <i />
                  <i />
                  <i />
                  <span>Analyzing CRM context and sources…</span>
                </div>
              </div>
            )}
          </div>
          <form
            className="chat-composer"
            onSubmit={(e) => {
              e.preventDefault();
              ask();
            }}
          >
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about leads, accounts, policies, or next actions…"
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  ask();
                }
              }}
            />
            <div>
              <span>
                <ShieldCheck />
                Role and document permissions are enforced
              </span>
              <Button
                type="submit"
                size="icon"
                disabled={!input.trim() || loading}
              >
                <Send />
              </Button>
            </div>
          </form>
        </main>
      </div>
    </div>
  );
}

export function ApprovalsPage() {
  const { approvals, resolveApproval, user } = useApp();
  const [tab, setTab] = useState("PENDING");
  const [selected, setSelected] = useState<Approval | null>(null);
  const filtered = approvals.filter((a) => tab === "ALL" || a.status === tab);
  const allowed = can(user?.role ?? "SALES_REP", "approval.approve");
  return (
    <div className="page">
      <PageHeader
        title="AI action approvals"
        description="Review sensitive changes before they reach your CRM."
        actions={
          <Badge tone="success">
            <ShieldCheck />
            Human control active
          </Badge>
        }
      />
      <div className="approval-banner">
        <span>
          <Sparkles />
        </span>
        <div>
          <strong>
            {approvals.filter((a) => a.status === "PENDING").length} actions
            need a human decision
          </strong>
          <p>
            Each decision is permission-checked and recorded with its full
            before-and-after state.
          </p>
        </div>
      </div>
      <div className="tabs-bar">
        {["PENDING", "APPROVED", "REJECTED", "ALL"].map((item) => (
          <button
            className={tab === item ? "active" : ""}
            key={item}
            onClick={() => setTab(item)}
          >
            {item[0] + item.slice(1).toLowerCase()}
            <span>
              {item === "ALL"
                ? approvals.length
                : approvals.filter((a) => a.status === item).length}
            </span>
          </button>
        ))}
      </div>
      {filtered.length ? (
        <div className="approval-grid">
          {filtered.map((approval) => (
            <div key={approval.id} onDoubleClick={() => setSelected(approval)}>
              <ApprovalCard
                approval={approval}
                onResolve={async (status, reason) => {
                  if (!allowed)
                    throw new Error(
                      "Your current role cannot approve this action",
                    );
                  await resolveApproval(approval.id, status, reason);
                }}
              />
            </div>
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<CheckCircle2 />}
          title={`No ${tab.toLowerCase()} approvals`}
          description="You’re all caught up. New AI-proposed actions will appear here."
        />
      )}
      <Modal
        open={Boolean(selected)}
        onOpenChange={(open) => !open && setSelected(null)}
        title="Approval request details"
        description={selected?.id}
      >
        {selected && (
          <div className="approval-detail">
            <div>
              <span>Resource</span>
              <strong>{selected.resource}</strong>
            </div>
            <div>
              <span>Requested by</span>
              <strong>{selected.requestedBy}</strong>
            </div>
            <div className="full">
              <span>Reason</span>
              <p>{selected.reason}</p>
            </div>
            <div>
              <span>Before</span>
              <pre>
                {JSON.stringify({ value: selected.currentValue }, null, 2)}
              </pre>
            </div>
            <div>
              <span>After</span>
              <pre>
                {JSON.stringify({ value: selected.proposedValue }, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

export function KnowledgePage() {
  const { appDocuments, addDocument, removeDocument, reindexDocument, user } =
    useApp();
  const [query, setQuery] = useState("");
  const [upload, setUpload] = useState(false);
  const [deleteId, setDeleteId] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const filtered = appDocuments.filter((d) =>
    d.filename.toLowerCase().includes(query.toLowerCase()),
  );
  const handleFiles = async (files: FileList | null) => {
    const file = files?.[0];
    if (!file) return;
    const ext = file.name.split(".").pop()?.toLowerCase();
    if (!["pdf", "docx", "txt", "md", "markdown"].includes(ext ?? "")) {
      toast.error("Unsupported file. Use PDF, DOCX, TXT, or Markdown.");
      return;
    }
    if (file.size > 20 * 1024 * 1024) {
      toast.error("The file must be smaller than 20 MB.");
      return;
    }
    setUpload(false);
    try {
      await addDocument(file);
      toast.success("Document uploaded and queued for indexing");
    } catch (error) {
      toast.error(
        error instanceof Error
          ? error.message
          : "The document could not be uploaded.",
      );
    }
  };
  const drop = (e: DragEvent) => {
    e.preventDefault();
    void handleFiles(e.dataTransfer.files);
  };
  return (
    <div className="page">
      <PageHeader
        title="Knowledge Base"
        description="Control the approved sources used to ground AI answers."
        actions={
          <Button
            onClick={() => setUpload(true)}
            disabled={!can(user?.role ?? "SALES_REP", "knowledge.write")}
          >
            <Upload />
            Upload document
          </Button>
        }
      />
      <div className="metric-row">
        <div>
          <span>Documents</span>
          <strong>{appDocuments.length}</strong>
          <small>Across 4 content types</small>
        </div>
        <div>
          <span>Indexed</span>
          <strong>
            {appDocuments.filter((d) => d.status === "Indexed").length}
          </strong>
          <small className="green-text">Ready for retrieval</small>
        </div>
        <div>
          <span>Total chunks</span>
          <strong>{appDocuments.reduce((s, d) => s + d.chunks, 0)}</strong>
          <small>Permission-filtered</small>
        </div>
        <div>
          <span>Storage used</span>
          <strong>9.6 MB</strong>
          <small>of 5 GB</small>
        </div>
      </div>
      <Card className="knowledge-info">
        <span>
          <ShieldCheck />
        </span>
        <div>
          <strong>Permission-aware retrieval is active</strong>
          <p>
            AI responses only use documents available to the current user’s role
            and workspace.
          </p>
        </div>
        <Badge tone="success" dot>
          Protected
        </Badge>
      </Card>
      <Card className="table-card">
        <div className="table-toolbar">
          <SearchInput
            value={query}
            onChange={setQuery}
            placeholder="Search documents…"
          />
          <div>
            <Button
              variant="outline"
              onClick={() => toast.info("Access filter is active in demo mode")}
            >
              <Filter />
              Access level
            </Button>
            <Button
              variant="outline"
              onClick={() =>
                toast.success("Knowledge list exported in demo mode")
              }
            >
              <Download />
              Export list
            </Button>
          </div>
        </div>
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Document</th>
                <th>Status</th>
                <th>Size</th>
                <th>Chunks</th>
                <th>Access</th>
                <th>Uploaded by</th>
                <th>Created</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((doc) => (
                <tr key={doc.id}>
                  <td>
                    <span className="document-cell">
                      <span>
                        <FileText />
                      </span>
                      <span>
                        <strong>{doc.filename}</strong>
                        <small>{doc.type}</small>
                      </span>
                    </span>
                  </td>
                  <td>
                    <Badge
                      tone={
                        doc.status === "Indexed"
                          ? "success"
                          : doc.status === "Failed"
                            ? "danger"
                            : doc.status === "Processing"
                              ? "warning"
                              : "neutral"
                      }
                      dot
                    >
                      {doc.status}
                    </Badge>
                  </td>
                  <td>{doc.size}</td>
                  <td>{doc.chunks || "—"}</td>
                  <td>
                    <Badge>{doc.access}</Badge>
                  </td>
                  <td>{doc.uploadedBy}</td>
                  <td>{doc.createdAt}</td>
                  <td>
                    <div className="row-actions">
                      <button
                        title="Re-index"
                        onClick={() => {
                          reindexDocument(doc.id);
                          toast.success("Document queued for re-indexing");
                        }}
                      >
                        <RefreshCcw />
                      </button>
                      <button
                        title="Delete"
                        onClick={() => setDeleteId(doc.id)}
                      >
                        <Trash2 />
                      </button>
                      <button>
                        <MoreHorizontal />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
      <Modal
        open={upload}
        onOpenChange={setUpload}
        title="Upload knowledge document"
        description="Files are validated and processed asynchronously."
        footer={
          <Button variant="ghost" onClick={() => setUpload(false)}>
            Cancel
          </Button>
        }
      >
        <div
          className="drop-zone"
          onDragOver={(e) => e.preventDefault()}
          onDrop={drop}
          onClick={() => inputRef.current?.click()}
        >
          <input
            ref={inputRef}
            type="file"
            hidden
            accept=".pdf,.docx,.txt,.md,.markdown"
            onChange={(e) => void handleFiles(e.target.files)}
          />
          <span>
            <Upload />
          </span>
          <h3>Drop a file here, or click to browse</h3>
          <p>PDF, DOCX, TXT, or Markdown · Maximum 20 MB</p>
          <div>
            <Badge>PDF</Badge>
            <Badge>DOCX</Badge>
            <Badge>TXT</Badge>
            <Badge>MD</Badge>
          </div>
        </div>
        <div className="upload-note">
          <Shield />
          Document access defaults to <strong>Sales</strong>. You can change it
          after upload.
        </div>
      </Modal>
      <Modal
        open={Boolean(deleteId)}
        onOpenChange={(open) => !open && setDeleteId(null)}
        title="Delete this document?"
        description="The document and its indexed chunks will no longer be available to AI answers."
        footer={
          <>
            <Button variant="ghost" onClick={() => setDeleteId(null)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              onClick={() => {
                if (deleteId) removeDocument(deleteId);
                setDeleteId(null);
                toast.success("Document removed");
              }}
            >
              Delete document
            </Button>
          </>
        }
      />
    </div>
  );
}

export function AutomationsPage() {
  const navigate = useNavigate();
  const { data: automations = [], isLoading } = useAutomations();
  const { data: automationRuns = [] } = useAutomationRuns();
  const [active, setActive] = useState<Record<string, boolean>>({});
  if (isLoading) return <PageLoader />;
  return (
    <div className="page">
      <PageHeader
        title="Automations"
        description="Observe the workflows connecting CRM events, AI analysis, approvals, and outcomes."
        actions={
          <Button>
            <Plus />
            New workflow
          </Button>
        }
      />
      <div className="metric-row five">
        <div>
          <span>Total workflows</span>
          <strong>12</strong>
          <small>5 core workflows</small>
        </div>
        <div>
          <span>Active</span>
          <strong>10</strong>
          <small className="green-text">All scheduled</small>
        </div>
        <div>
          <span>Runs today</span>
          <strong>1,284</strong>
          <small className="green-text">+7.2%</small>
        </div>
        <div>
          <span>Success rate</span>
          <strong>98.7%</strong>
          <small>Across all runs</small>
        </div>
        <div>
          <span>Failed runs</span>
          <strong>4</strong>
          <small className="red-text">Needs review</small>
        </div>
      </div>
      <Card className="automation-health">
        <div>
          <span className="health-pulse">
            <Workflow />
          </span>
          <div>
            <strong>Automation engine is healthy</strong>
            <p>
              Queue latency 240 ms · 6 workers online · Last event processed 8
              seconds ago
            </p>
          </div>
        </div>
        <Button variant="outline" onClick={() => navigate("/monitoring")}>
          View system health
        </Button>
      </Card>
      <div className="automation-list">
        {automations.map((auto) => (
          <Card className="automation-card" key={auto.id}>
            <div className="automation-card-main">
              <div className="workflow-icon">
                <Workflow />
              </div>
              <div>
                <div className="automation-title">
                  <h2>{auto.name}</h2>
                  <Badge
                    tone={
                      (active[auto.id] ?? auto.active) ? "success" : "neutral"
                    }
                    dot
                  >
                    {(active[auto.id] ?? auto.active) ? "Active" : "Paused"}
                  </Badge>
                </div>
                <p>{auto.description}</p>
                <span className="trigger-pill">
                  <Zap />
                  Trigger: <strong>{auto.trigger}</strong>
                </span>
                <span className="trigger-pill">
                  Source: <strong>{auto.source}</strong>
                </span>
                <span className="trigger-pill">
                  Version: <strong>{auto.version}</strong>
                </span>
              </div>
            </div>
            <div className="workflow-flow">
              <span className="flow-trigger">
                <Zap />
              </span>
              {auto.steps.map((step, index) => (
                <span key={step}>
                  <i />
                  <b>{step}</b>
                  {index < auto.steps.length - 1 && <ArrowRight />}
                </span>
              ))}
            </div>
            <div className="automation-stats">
              <div>
                <span>Executions</span>
                <strong>{auto.executions.toLocaleString()}</strong>
              </div>
              <div>
                <span>Success rate</span>
                <strong className="green-text">{auto.successRate}%</strong>
              </div>
              <div>
                <span>Avg. duration</span>
                <strong>{auto.avgDuration}</strong>
              </div>
              <div>
                <span>Last run</span>
                <strong>{auto.lastRun}</strong>
              </div>
              <div>
                <span>Failures</span>
                <strong className={auto.failures ? "red-text" : "green-text"}>
                  {auto.failures}
                </strong>
              </div>
              <div>
                <span>Owner</span>
                <strong>{auto.owner}</strong>
              </div>
              <div className="automation-controls">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    setActive((state) => ({
                      ...state,
                      [auto.id]: !(state[auto.id] ?? auto.active),
                    }));
                    toast.success(
                      (active[auto.id] ?? auto.active)
                        ? "Automation paused"
                        : "Automation enabled",
                    );
                  }}
                >
                  {(active[auto.id] ?? auto.active) ? <Pause /> : <Play />}
                  {(active[auto.id] ?? auto.active) ? "Pause" : "Enable"}
                </Button>
                <Button
                  size="sm"
                  onClick={() => navigate(`/automations/${auto.id}`)}
                >
                  View details
                  <ArrowRight />
                </Button>
              </div>
            </div>
          </Card>
        ))}
      </div>
      <Card className="runs-card">
        <div className="card-heading">
          <div>
            <h2>Recent runs</h2>
            <p>Latest execution history across all workflows</p>
          </div>
          <Button variant="ghost">View all</Button>
        </div>
        <RunsTable
          runs={automationRuns.slice(0, 6)}
          onOpen={(id) => navigate(`/automations/runs/${id}`)}
        />
      </Card>
    </div>
  );
}

function RunsTable({
  runs,
  onOpen,
}: {
  runs: AutomationRun[];
  onOpen: (id: string) => void;
}) {
  return (
    <div className="data-table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            <th>Run ID</th>
            <th>Trigger</th>
            <th>Started</th>
            <th>Duration</th>
            <th>Status</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {runs.map((run) => (
            <tr key={run.id} onClick={() => onOpen(run.id)}>
              <td>
                <code>{run.id}</code>
              </td>
              <td>
                <Badge>{run.trigger}</Badge>
              </td>
              <td>{run.started}</td>
              <td>{run.duration}</td>
              <td>
                <Badge
                  tone={
                    run.status === "SUCCESS"
                      ? "success"
                      : run.status === "FAILED"
                        ? "danger"
                        : run.status === "RUNNING"
                          ? "info"
                          : "warning"
                  }
                  dot
                >
                  {run.status}
                </Badge>
              </td>
              <td>
                <ArrowRight />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function AutomationDetailPage() {
  const { automationId } = useParams();
  const navigate = useNavigate();
  const query = useAutomation(automationId);
  const runsQuery = useAutomationRuns();
  const auto = query.data;
  const runs = (runsQuery.data ?? []).filter(
    (run) => run.automationId === automationId,
  );
  if (query.isLoading || runsQuery.isLoading) return <PageLoader />;
  if (!auto)
    return (
      <ResourceState
        loading={false}
        error={query.error}
        missing
        resource="automation"
        onRetry={() => void query.refetch()}
      >
        {null}
      </ResourceState>
    );
  return (
    <div className="page">
      <button className="back-link" onClick={() => navigate("/automations")}>
        <ArrowLeft />
        Back to automations
      </button>
      <PageHeader
        title={auto.name}
        description={auto.description}
        actions={
          <>
            <Button
              variant="outline"
              onClick={() =>
                toast.info("Workflow configuration requires the backend editor")
              }
            >
              <Settings2 />
              Configure
            </Button>
            <Button
              variant="outline"
              onClick={() => toast.success("Automation paused in demo mode")}
            >
              <Pause />
              Pause
            </Button>
          </>
        }
      />
      <div className="automation-detail-grid">
        <Card className="workflow-visual">
          <div className="card-heading">
            <div>
              <h2>Workflow steps</h2>
              <p>
                Supervision view — configuration is managed by the automation
                service
              </p>
            </div>
            <Badge tone="success" dot>
              Active
            </Badge>
          </div>
          <div className="vertical-flow">
            <div className="flow-node trigger">
              <span>
                <Zap />
              </span>
              <div>
                <small>TRIGGER</small>
                <strong>{auto.trigger}</strong>
              </div>
            </div>
            {auto.steps.map((step, index) => (
              <div className="flow-step" key={step}>
                <i />
                <div className="flow-node">
                  <span>{index + 1}</span>
                  <div>
                    <small>STEP {index + 1}</small>
                    <strong>{step}</strong>
                  </div>
                  <Badge tone="success">
                    <Check />
                    Configured
                  </Badge>
                </div>
              </div>
            ))}
          </div>
        </Card>
        <aside>
          <Card>
            <div className="card-heading">
              <h2>Performance</h2>
            </div>
            <div className="definition-list">
              <div>
                <span>Total executions</span>
                <strong>{auto.executions.toLocaleString()}</strong>
              </div>
              <div>
                <span>Success rate</span>
                <strong className="green-text">{auto.successRate}%</strong>
              </div>
              <div>
                <span>Average duration</span>
                <strong>{auto.avgDuration}</strong>
              </div>
              <div>
                <span>Last run</span>
                <strong>{auto.lastRun}</strong>
              </div>
            </div>
          </Card>
          <Card>
            <div className="card-heading">
              <h2>Guardrails</h2>
            </div>
            <div className="guardrail">
              <ShieldCheck />
              <span>
                <strong>Permission check</strong>
                <small>Applied before every write</small>
              </span>
            </div>
            <div className="guardrail">
              <CheckCircle2 />
              <span>
                <strong>Structured validation</strong>
                <small>Schema v1.3</small>
              </span>
            </div>
            <div className="guardrail">
              <Users />
              <span>
                <strong>Human approval</strong>
                <small>Sensitive actions only</small>
              </span>
            </div>
          </Card>
        </aside>
      </div>
      <Card className="runs-card">
        <div className="card-heading">
          <div>
            <h2>Execution history</h2>
            <p>Recent runs for this workflow</p>
          </div>
        </div>
        <RunsTable
          runs={runs}
          onOpen={(id) => navigate(`/automations/runs/${id}`)}
        />
      </Card>
    </div>
  );
}

export function AutomationRunPage() {
  const { runId } = useParams();
  const navigate = useNavigate();
  const query = useAutomationRun(runId);
  const retry = useRetryAutomationRun();
  const run = query.data;
  if (query.isLoading) return <PageLoader />;
  if (!run)
    return (
      <ResourceState
        loading={false}
        error={query.error}
        missing
        resource="automation run"
        onRetry={() => void query.refetch()}
      >
        {null}
      </ResourceState>
    );
  return (
    <div className="page">
      <button className="back-link" onClick={() => navigate(-1)}>
        <ArrowLeft />
        Back to execution history
      </button>
      <PageHeader
        eyebrow={`RUN ${run.id}`}
        title="Automation execution"
        description={`${run.trigger} · Started ${run.started}`}
        actions={
          <>
            <Badge
              tone={
                run.status === "SUCCESS"
                  ? "success"
                  : run.status === "FAILED"
                    ? "danger"
                    : "info"
              }
              dot
            >
              {run.status}
            </Badge>
            {run.status === "FAILED" && (
              <Button
                loading={retry.isPending}
                onClick={() =>
                  retry.mutate(run.id, {
                    onSuccess: () =>
                      toast.success(
                        "Retry started with the same idempotency key",
                      ),
                  })
                }
              >
                <RefreshCcw />
                Retry now
              </Button>
            )}
          </>
        }
      />
      <div className="run-layout">
        <Card className="run-timeline">
          <div className="card-heading">
            <div>
              <h2>Execution trace</h2>
              <p>End-to-end workflow steps with validated outputs</p>
            </div>
            <span>{run.duration}</span>
          </div>
          {(run.nodes ?? []).map((node) => {
            const isFail = node.status === "FAILED";
            const pending = node.status === "PENDING";
            return (
              <details
                className={`run-step node-detail ${isFail ? "failed" : ""} ${pending ? "pending" : ""}`}
                key={node.id}
              >
                <summary>
                  <span>
                    {isFail ? <XCircle /> : pending ? <Clock3 /> : <Check />}
                  </span>
                  <div>
                    <strong>{node.name}</strong>
                    <small>
                      {node.error ??
                        (pending
                          ? "Not executed"
                          : `${node.durationMs ?? 0} ms · ${node.status}`)}
                    </small>
                    {isFail && (
                      <div className="error-detail">
                        <code>{node.error}</code>
                        <p>
                          Attempt {node.attempt} / {node.maxAttempts} ·
                          Exponential backoff · next retry 00:01:42
                        </p>
                      </div>
                    )}
                  </div>
                  <ChevronDown />
                </summary>
                <div className="node-payload">
                  <div>
                    <span>Input</span>
                    <pre>{JSON.stringify(node.input ?? {}, null, 2)}</pre>
                  </div>
                  <div>
                    <span>Output</span>
                    <pre>{JSON.stringify(node.output ?? {}, null, 2)}</pre>
                  </div>
                  {node.type === "AI" && (
                    <div className="ai-node-meta">
                      <Badge tone="purple">Structured output valid</Badge>
                      <span>
                        Model <strong>{node.model}</strong>
                      </span>
                      <span>
                        Tokens{" "}
                        <strong>
                          {node.inputTokens} in / {node.outputTokens} out
                        </strong>
                      </span>
                      <span>
                        Cost <strong>${node.estimatedCost?.toFixed(4)}</strong>
                      </span>
                      <span>
                        Confidence <strong>{node.confidence}%</strong>
                      </span>
                    </div>
                  )}
                </div>
              </details>
            );
          })}
        </Card>
        <aside>
          <Card>
            <div className="card-heading">
              <h2>Run details</h2>
            </div>
            <div className="definition-list">
              <div>
                <span>Run ID</span>
                <strong>{run.id}</strong>
              </div>
              <div>
                <span>Trigger</span>
                <strong>{run.trigger}</strong>
              </div>
              <div>
                <span>Duration</span>
                <strong>{run.duration}</strong>
              </div>
              <div>
                <span>Worker</span>
                <strong>worker-03</strong>
              </div>
              <div>
                <span>Request ID</span>
                <code>{run.requestId}</code>
              </div>
            </div>
          </Card>
          <Card>
            <div className="card-heading">
              <h2>Input event</h2>
              <Button variant="ghost" size="sm">
                <Copy />
                Copy
              </Button>
            </div>
            <pre className="json-view">
              {JSON.stringify(
                {
                  event: run.trigger,
                  lead_id: 45,
                  external_event_id: run.externalEventId,
                  idempotency_key: run.idempotencyKey,
                  webhook_signature: run.signatureStatus,
                  correlation_id: run.correlationId,
                  received_at: "2026-08-25T15:42:01Z",
                },
                null,
                2,
              )}
            </pre>
          </Card>
        </aside>
      </div>
    </div>
  );
}

export function AuditPage() {
  const { appAudit } = useApp();
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<AuditEvent | null>(null);
  const filtered = appAudit.filter((e) =>
    `${e.user} ${e.event} ${e.resource} ${e.requestId}`
      .toLowerCase()
      .includes(query.toLowerCase()),
  );
  return (
    <div className="page">
      <PageHeader
        title="Audit logs"
        description="Immutable traceability across users, AI decisions, tools, and CRM changes."
        actions={
          <Button variant="outline">
            <Download />
            Export logs
          </Button>
        }
      />
      <Card className="audit-notice">
        <ShieldCheck />
        <div>
          <strong>Audit logging is active</strong>
          <p>
            Every sensitive action is recorded with actor, request ID,
            before-and-after state, and outcome.
          </p>
        </div>
        <Badge tone="success" dot>
          Retention: 365 days
        </Badge>
      </Card>
      <Card className="table-card">
        <div className="table-toolbar">
          <SearchInput
            value={query}
            onChange={setQuery}
            placeholder="Search user, event, resource, or request ID…"
          />
          <div>
            <Button variant="outline">
              <Filter />
              Event type
            </Button>
            <Button variant="outline">
              <Clock3 />
              Date range
            </Button>
          </div>
        </div>
        <div className="data-table-wrap">
          <table className="data-table audit-table">
            <thead>
              <tr>
                <th>Timestamp</th>
                <th>User / actor</th>
                <th>Event</th>
                <th>Resource</th>
                <th>Action</th>
                <th>Request ID</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((event) => (
                <tr key={event.id} onClick={() => setSelected(event)}>
                  <td>{event.timestamp}</td>
                  <td>
                    <span className="owner-cell">
                      <Avatar name={event.user} size="sm" />
                      {event.user}
                    </span>
                  </td>
                  <td>
                    <Badge
                      tone={
                        event.event.includes("BLOCKED")
                          ? "danger"
                          : event.event.includes("AI_")
                            ? "purple"
                            : "neutral"
                      }
                    >
                      {event.event}
                    </Badge>
                  </td>
                  <td>{event.resource}</td>
                  <td>{event.action}</td>
                  <td>
                    <code>{event.requestId}</code>
                  </td>
                  <td>
                    <Badge
                      tone={
                        event.status === "Success"
                          ? "success"
                          : event.status === "Blocked"
                            ? "warning"
                            : "danger"
                      }
                      dot
                    >
                      {event.status}
                    </Badge>
                  </td>
                  <td>
                    <ArrowRight />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
      <Modal
        open={Boolean(selected)}
        onOpenChange={(open) => !open && setSelected(null)}
        title="Audit event"
        description={selected?.requestId}
      >
        {selected && (
          <div className="audit-detail">
            <div className="audit-detail-grid">
              <div>
                <span>Event</span>
                <strong>{selected.event}</strong>
              </div>
              <div>
                <span>Status</span>
                <Badge
                  tone={selected.status === "Success" ? "success" : "danger"}
                >
                  {selected.status}
                </Badge>
              </div>
              <div>
                <span>Actor</span>
                <strong>{selected.user}</strong>
              </div>
              <div>
                <span>Resource</span>
                <strong>{selected.resource}</strong>
              </div>
              <div>
                <span>Timestamp</span>
                <strong>{selected.timestamp}</strong>
              </div>
              <div>
                <span>Request ID</span>
                <code>{selected.requestId}</code>
              </div>
            </div>
            {selected.before && (
              <div className="diff-grid">
                <div>
                  <span>Before</span>
                  <pre>{JSON.stringify(selected.before, null, 2)}</pre>
                </div>
                <ArrowRight />
                <div>
                  <span>After</span>
                  <pre>{JSON.stringify(selected.after, null, 2)}</pre>
                </div>
              </div>
            )}
            <div className="audit-chain">
              <ShieldCheck />
              <span>
                <strong>Integrity verified</strong>
                <small>This event is part of the immutable audit chain.</small>
              </span>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

const latencyData = [
  { t: "09:00", api: 182, ai: 820 },
  { t: "10:00", api: 196, ai: 760 },
  { t: "11:00", api: 174, ai: 910 },
  { t: "12:00", api: 224, ai: 840 },
  { t: "13:00", api: 191, ai: 730 },
  { t: "14:00", api: 208, ai: 885 },
  { t: "15:00", api: 186, ai: 810 },
];
export function MonitoringPage() {
  const services = [
    ["SuiteCRM API", "Healthy", "Demo connection", "84 ms", Database],
    ["FastAPI", "Mock", "Not connected", "—", Server],
    ["Redis", "Simulated", "Demo telemetry", "2 ms", Zap],
    ["Qdrant", "Simulated", "Demo telemetry", "18 ms", HardDrive],
    ["AI Provider", "Healthy", "Simulated output", "812 ms", Sparkles],
    ["Worker", "Simulated", "6 demo workers", "6 online", Workflow],
    ["Plivo", "Healthy", "Demo connection", "112 ms", Cloud],
  ] as const;
  return (
    <div className="page">
      <PageHeader
        title="Monitoring"
        description="Health, performance, cost, and AI operations in one place."
        actions={
          <>
            <Badge tone="success" dot>
              Live · 8s ago
            </Badge>
            <Button
              variant="outline"
              onClick={() => toast.success("Demo telemetry refreshed")}
            >
              <RefreshCcw />
              Refresh
            </Button>
          </>
        }
      />
      <div className="system-status">
        <span>
          <CheckCircle2 />
        </span>
        <div>
          <strong>All critical systems operational</strong>
          <p>
            AI Provider latency is elevated but requests are completing within
            SLO.
          </p>
        </div>
        <Badge tone="warning">1 degraded service</Badge>
      </div>
      <div className="kpi-grid six">
        <KpiCard
          label="API requests"
          value="124.8K"
          change="7.8%"
          icon={<Network />}
        />
        <KpiCard
          label="Error rate"
          value="0.18%"
          change="-0.04%"
          icon={<AlertTriangle />}
        />
        <KpiCard
          label="Avg. latency"
          value="186 ms"
          change="-8.2%"
          icon={<Gauge />}
        />
        <KpiCard
          label="AI calls"
          value="8,942"
          change="12.1%"
          icon={<Sparkles />}
        />
        <KpiCard
          label="Token usage"
          value="12.4M"
          change="9.4%"
          icon={<Bot />}
        />
        <KpiCard
          label="Est. AI cost"
          value="$184.20"
          change="5.3%"
          icon={<CircleDollarSign />}
        />
      </div>
      <div className="monitoring-grid">
        <Card className="latency-chart">
          <div className="card-heading">
            <div>
              <h2>Request latency</h2>
              <p>p95 response time · last 6 hours</p>
            </div>
            <div className="inline-legend">
              <span>
                <i className="green" />
                API
              </span>
              <span>
                <i className="purple" />
                AI
              </span>
            </div>
          </div>
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={latencyData} margin={{ left: -20, right: 8 }}>
                <defs>
                  <linearGradient id="apiFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0" stopColor="#20b486" stopOpacity={0.25} />
                    <stop offset="1" stopColor="#20b486" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="aiFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0" stopColor="#8373e6" stopOpacity={0.2} />
                    <stop offset="1" stopColor="#8373e6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid vertical={false} stroke="var(--line)" />
                <XAxis dataKey="t" axisLine={false} tickLine={false} />
                <YAxis axisLine={false} tickLine={false} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="ai"
                  stroke="#8373e6"
                  fill="url(#aiFill)"
                  strokeWidth={2}
                />
                <Area
                  type="monotone"
                  dataKey="api"
                  stroke="#20b486"
                  fill="url(#apiFill)"
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card className="service-health">
          <div className="card-heading">
            <div>
              <h2>System health</h2>
              <p>Core dependencies and providers</p>
            </div>
          </div>
          {services.map(([name, status, uptime, latency, Icon]) => (
            <div key={name}>
              <span className="service-icon">
                <Icon />
              </span>
              <span>
                <strong>{name}</strong>
                <small>{uptime} uptime</small>
              </span>
              <Badge tone={status === "Healthy" ? "success" : "warning"} dot>
                {status}
              </Badge>
              <em>{latency}</em>
            </div>
          ))}
        </Card>
        <Card className="operational-metrics">
          <div className="card-heading">
            <div>
              <h2>Operational signals</h2>
              <p>Automation, RAG, tools, and queue</p>
            </div>
          </div>
          <div className="ops-grid">
            {[
              ["Tool calls", "14,284", "99.2% success"],
              ["Failed tool calls", "112", "0.8% of total"],
              ["RAG latency", "238 ms", "p95 retrieval"],
              ["Queue size", "18", "6 running"],
              ["Failed jobs", "4", "Last 24 hours"],
              ["Approval latency", "12 min", "Median review"],
            ].map(([label, value, meta]) => (
              <div key={label}>
                <span>{label}</span>
                <strong>{value}</strong>
                <small>{meta}</small>
              </div>
            ))}
          </div>
        </Card>
        <Card className="cost-chart">
          <div className="card-heading">
            <div>
              <h2>AI spend by workload</h2>
              <p>Estimated cost · last 7 days</p>
            </div>
            <strong>$184.20</strong>
          </div>
          <div className="cost-bars">
            {[
              ["Account analysis", 72, 40],
              ["Email drafts", 48, 26],
              ["RAG assistant", 36, 20],
              ["Lead scoring", 18, 10],
              ["Other", 10, 4],
            ].map(([label, cost, pct]) => (
              <div key={label as string}>
                <span>{label}</span>
                <div>
                  <i style={{ width: `${pct}%` }} />
                </div>
                <strong>${cost}</strong>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}

export function SettingsPage() {
  const { user } = useApp();
  const [tab, setTab] = useState("General");
  const [saved, setSaved] = useState(false);
  const tabs = [
    ["General", Settings2],
    ["AI", Sparkles],
    ["Security", Shield],
    ["Integrations", Box],
    ["Notifications", Mail],
    ["Team", Users],
  ] as const;
  const save = () => {
    setSaved(true);
    toast.success("Settings saved");
  };
  return (
    <div className="page">
      <PageHeader
        title="Settings"
        description="Configure your workspace, AI policies, security, and integrations."
        actions={
          <Button onClick={save}>
            <Check />
            {saved ? "Saved" : "Save changes"}
          </Button>
        }
      />
      <div className="settings-layout">
        <aside className="settings-nav">
          {tabs.map(([label, Icon]) => (
            <button
              className={tab === label ? "active" : ""}
              key={label}
              onClick={() => setTab(label)}
            >
              <Icon />
              {label}
            </button>
          ))}
        </aside>
        <main className="settings-content">
          {tab === "General" && (
            <>
              <SettingsSection
                title="Workspace"
                description="Basic details used across your Arcwell workspace."
              >
                <div className="form-grid">
                  <label>
                    Workspace name
                    <input
                      className="input"
                      defaultValue="Arcwell Revenue Operations"
                    />
                  </label>
                  <label>
                    Default timezone
                    <select className="input">
                      <option>Indian/Antananarivo (UTC+3)</option>
                      <option>America/New_York</option>
                    </select>
                  </label>
                  <label>
                    Default currency
                    <select className="input">
                      <option>USD — US Dollar</option>
                      <option>EUR — Euro</option>
                    </select>
                  </label>
                  <label>
                    Date format
                    <select className="input">
                      <option>MMM D, YYYY</option>
                      <option>DD/MM/YYYY</option>
                    </select>
                  </label>
                </div>
              </SettingsSection>
              <SettingsSection
                title="Appearance"
                description="Choose how Arcwell looks on this device."
              >
                <div className="theme-options">
                  <button className="selected">
                    <span className="theme-preview light-preview" />
                    Light
                    <Check />
                  </button>
                  <button>
                    <span className="theme-preview dark-preview" />
                    Dark
                  </button>
                  <button>
                    <span className="theme-preview system-preview" />
                    System
                  </button>
                </div>
              </SettingsSection>
            </>
          )}
          {tab === "AI" && (
            <>
              <SettingsSection
                title="AI model"
                description="Controls presented to the backend AI orchestration service."
              >
                <div className="form-grid">
                  <label>
                    Default model
                    <select className="input">
                      <option>GPT-5.2</option>
                      <option>GPT-5 mini</option>
                    </select>
                  </label>
                  <label>
                    Temperature
                    <input
                      className="input"
                      type="number"
                      defaultValue="0.2"
                      step="0.1"
                    />
                  </label>
                  <label>
                    Maximum output tokens
                    <input
                      className="input"
                      type="number"
                      defaultValue="2048"
                    />
                  </label>
                  <label>
                    RAG top K
                    <input className="input" type="number" defaultValue="6" />
                  </label>
                </div>
              </SettingsSection>
              <SettingsSection
                title="Decision controls"
                description="Uncertainty thresholds and required review policies."
              >
                <Toggle
                  label="Require approval for sensitive CRM updates"
                  description="AI can propose changes but cannot execute them directly."
                  checked
                />
                <Toggle
                  label="Cite knowledge sources"
                  description="Require source metadata for document-grounded answers."
                  checked
                />
                <label className="range-label">
                  <span>
                    <strong>Minimum confidence threshold</strong>
                    <small>
                      Below this level, results are marked for manual review.
                    </small>
                  </span>
                  <strong>75%</strong>
                  <input type="range" defaultValue="75" />
                </label>
              </SettingsSection>
            </>
          )}
          {tab === "Security" && (
            <>
              <SettingsSection
                title="Access & sessions"
                description="Backend-enforced session and access policies."
              >
                <div className="form-grid">
                  <label>
                    Session timeout
                    <select className="input">
                      <option>8 hours</option>
                      <option>4 hours</option>
                      <option>24 hours</option>
                    </select>
                  </label>
                  <label>
                    Approval expiry
                    <select className="input">
                      <option>48 hours</option>
                      <option>24 hours</option>
                    </select>
                  </label>
                </div>
                <Toggle
                  label="Enforce multi-factor authentication"
                  description="Require MFA for managers and administrators."
                  checked
                />
                <Toggle
                  label="Audit all AI tool calls"
                  description="Record arguments, outcome, actor, and request ID."
                  checked
                />
                <Toggle
                  label="Prompt injection protection"
                  description="Block and record suspicious instruction patterns."
                  checked
                />
              </SettingsSection>
              <SettingsSection
                title="Sensitive actions"
                description="Always require explicit approval for these categories."
              >
                {[
                  "CRM status changes",
                  "External email or meeting actions",
                  "Customer data exports",
                  "Permission changes",
                ].map((label) => (
                  <Toggle
                    key={label}
                    label={label}
                    checked
                    description="Human review required"
                  />
                ))}
              </SettingsSection>
            </>
          )}
          {tab === "Integrations" && (
            <div className="integration-grid">
              {(
                [
                  ["OpenAI", "AI provider", "Connected", Sparkles],
                  ["Qdrant", "Vector database", "Connected", Database],
                  ["Email", "Communication", "Not configured", Mail],
                  ["Twilio / Plivo", "Voice & SMS", "Not configured", Cloud],
                  ["n8n", "External automation", "Not configured", Workflow],
                  ["FastAPI", "Backend API", "Mock mode", Server],
                ] as const
              ).map(([name, type, status, Icon]) => (
                <Card className="integration-card" key={name as string}>
                  <span>
                    <Icon />
                  </span>
                  <div>
                    <h3>{name as string}</h3>
                    <p>{type as string}</p>
                  </div>
                  <Badge
                    tone={
                      status === "Connected"
                        ? "success"
                        : status === "Mock mode"
                          ? "warning"
                          : "neutral"
                    }
                    dot
                  >
                    {status as string}
                  </Badge>
                  <Button variant="outline" size="sm">
                    Configure
                  </Button>
                </Card>
              ))}
            </div>
          )}
          {tab === "Notifications" && (
            <SettingsSection
              title="Notification preferences"
              description="Choose which events should interrupt your team."
            >
              <Toggle
                label="Pending approval requests"
                description="Notify managers when an AI action requires review."
                checked
              />
              <Toggle
                label="Failed automation runs"
                description="Notify workflow owners after the final retry."
                checked
              />
              <Toggle
                label="High-intent lead signals"
                description="Notify owners when a lead becomes very hot."
                checked
              />
              <Toggle
                label="Knowledge ingestion failures"
                description="Notify uploaders when indexing fails."
                checked
              />
            </SettingsSection>
          )}
          {tab === "Team" && (
            <SettingsSection
              title="Team and roles"
              description="Frontend visibility reflects backend-managed permissions."
            >
              <div className="team-list">
                {(
                  [
                    ["Sarah Jones", "sarah@arcwell.ai", "MANAGER"],
                    ["Alex Morgan", "alex@arcwell.ai", "ADMIN"],
                    ["Jamie Chen", "jamie@arcwell.ai", "SALES REP"],
                    ["Mia Laurent", "mia@arcwell.ai", "SALES REP"],
                  ] as const
                ).map(([name, email, role]) => (
                  <div key={email}>
                    <Avatar name={name} />
                    <span>
                      <strong>{name}</strong>
                      <small>{email}</small>
                    </span>
                    <Badge>{role}</Badge>
                    <Button variant="ghost" size="icon">
                      <MoreHorizontal />
                    </Button>
                  </div>
                ))}
              </div>
            </SettingsSection>
          )}
          {tab === "Security" && user?.role !== "ADMIN" && (
            <div className="permission-note">
              <Lock />
              Some advanced security settings require the ADMIN role.
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
function SettingsSection({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children: React.ReactNode;
}) {
  return (
    <Card className="settings-section">
      <header>
        <h2>{title}</h2>
        <p>{description}</p>
      </header>
      <div>{children}</div>
    </Card>
  );
}
function Toggle({
  label,
  description,
  checked = false,
}: {
  label: string;
  description: string;
  checked?: boolean;
}) {
  const [on, setOn] = useState(checked);
  return (
    <button className="toggle-row" onClick={() => setOn(!on)}>
      <span>
        <strong>{label}</strong>
        <small>{description}</small>
      </span>
      <i className={on ? "on" : ""}>
        <b />
      </i>
    </button>
  );
}
