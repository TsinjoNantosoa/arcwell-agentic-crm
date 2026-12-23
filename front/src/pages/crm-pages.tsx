import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  AlertTriangle,
  Bot,
  BriefcaseBusiness,
  Building2,
  Calendar,
  Check,
  CheckCircle2,
  ChevronDown,
  Columns3,
  Download,
  Edit3,
  FileText,
  Filter,
  Flame,
  Globe2,
  List,
  Mail,
  MapPin,
  MessageSquare,
  MoreHorizontal,
  Phone,
  Plus,
  Search,
  SlidersHorizontal,
  Sparkles,
  SquareKanban,
  Target,
  Users,
} from "lucide-react";
import { toast } from "sonner";
import { useApp } from "../app/app-context";
import { crmApi, queryKeys } from "../services/crm-api";
import { money, scoreLabel } from "../lib/utils";
import {
  Avatar,
  Badge,
  Button,
  Card,
  EmptyState,
  Modal,
  PageLoader,
  Score,
  SearchInput,
} from "../components/ui";
import {
  Confidence,
  CopyButton,
  PageHeader,
  Pagination,
} from "../components/shared";
import type { LeadStatus } from "../types";
import {
  useAccount,
  useAccountIntelligence,
  useActivities,
  useLead,
  useLeads,
  useOpportunities,
} from "../hooks/use-data";
import { ResourceState } from "../components/resource-state";
import { aiApi } from "../services/ai.api";

const statusTone = (status: string) =>
  status === "WON" || status === "QUALIFIED" || status === "COMPLETED"
    ? "success"
    : status === "PROPOSAL" || status === "NEGOTIATION"
      ? "purple"
      : status === "LOST"
        ? "danger"
        : status === "CONTACTED" || status === "IN_PROGRESS"
          ? "info"
          : "neutral";

export function LeadsPage() {
  const navigate = useNavigate();
  const { data, isLoading } = useQuery({
    queryKey: queryKeys.leads,
    queryFn: crmApi.leads,
  });
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("ALL");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<string[]>([]);
  const [create, setCreate] = useState(false);
  const filtered = useMemo(
    () =>
      (data ?? []).filter(
        (l) =>
          (status === "ALL" || l.status === status) &&
          `${l.firstName} ${l.lastName} ${l.company} ${l.email}`
            .toLowerCase()
            .includes(query.toLowerCase()),
      ),
    [data, query, status],
  );
  const rows = filtered.slice((page - 1) * 10, page * 10);
  if (isLoading) return <PageLoader />;
  return (
    <div className="page">
      <PageHeader
        title="Leads"
        description="Qualify, prioritize, and move prospects through your revenue pipeline."
        actions={
          <>
            <Button variant="outline">
              <Download />
              Export
            </Button>
            <Button onClick={() => setCreate(true)}>
              <Plus />
              Add lead
            </Button>
          </>
        }
      />
      <div className="metric-row">
        <div>
          <span>All leads</span>
          <strong>{data?.length}</strong>
          <small>+8 this week</small>
        </div>
        <div>
          <span>Qualified</span>
          <strong>
            {data?.filter((l) => l.status === "QUALIFIED").length}
          </strong>
          <small className="green-text">+12.4%</small>
        </div>
        <div>
          <span>Hot & very hot</span>
          <strong>{data?.filter((l) => l.score >= 61).length}</strong>
          <small>Needs attention</small>
        </div>
        <div>
          <span>Avg. lead score</span>
          <strong>68</strong>
          <small className="green-text">+4 pts</small>
        </div>
      </div>
      <Card className="table-card">
        <div className="table-toolbar">
          <SearchInput
            value={query}
            onChange={(v) => {
              setQuery(v);
              setPage(1);
            }}
            placeholder="Search leads…"
          />
          <div>
            <label className="select-control">
              <Filter />
              <select
                value={status}
                onChange={(e) => {
                  setStatus(e.target.value);
                  setPage(1);
                }}
              >
                <option value="ALL">All statuses</option>
                {[
                  "NEW",
                  "CONTACTED",
                  "QUALIFIED",
                  "PROPOSAL",
                  "NEGOTIATION",
                  "WON",
                  "LOST",
                ].map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
              <ChevronDown />
            </label>
            <Button variant="outline">
              <SlidersHorizontal />
              More filters
            </Button>
            <Button variant="outline" size="icon" title="Column visibility">
              <Columns3 />
            </Button>
          </div>
        </div>
        {selected.length > 0 && (
          <div className="bulk-bar">
            <strong>{selected.length} selected</strong>
            <Button variant="ghost" size="sm">
              Assign owner
            </Button>
            <Button variant="ghost" size="sm">
              Change status
            </Button>
            <button onClick={() => setSelected([])}>Clear</button>
          </div>
        )}
        <div className="data-table-wrap">
          <table className="data-table leads-table">
            <thead>
              <tr>
                <th>
                  <input
                    type="checkbox"
                    aria-label="Select all leads"
                    checked={
                      rows.length > 0 &&
                      rows.every((r) => selected.includes(r.id))
                    }
                    onChange={(e) =>
                      setSelected(e.target.checked ? rows.map((r) => r.id) : [])
                    }
                  />
                </th>
                <th>Lead</th>
                <th>Company</th>
                <th>Source</th>
                <th>Status</th>
                <th>Score</th>
                <th>Owner</th>
                <th>Last activity</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {rows.map((lead) => (
                <tr key={lead.id} onClick={() => navigate(`/leads/${lead.id}`)}>
                  <td onClick={(e) => e.stopPropagation()}>
                    <input
                      type="checkbox"
                      aria-label={`Select ${lead.firstName}`}
                      checked={selected.includes(lead.id)}
                      onChange={() =>
                        setSelected((s) =>
                          s.includes(lead.id)
                            ? s.filter((id) => id !== lead.id)
                            : [...s, lead.id],
                        )
                      }
                    />
                  </td>
                  <td>
                    <span className="person-cell">
                      <Avatar
                        name={`${lead.firstName} ${lead.lastName}`}
                        size="sm"
                      />
                      <span>
                        <strong>
                          {lead.firstName} {lead.lastName}
                        </strong>
                        <small>{lead.email}</small>
                      </span>
                    </span>
                  </td>
                  <td>
                    <strong>{lead.company}</strong>
                    <small className="cell-sub">{lead.jobTitle}</small>
                  </td>
                  <td>{lead.source}</td>
                  <td>
                    <Badge tone={statusTone(lead.status)} dot>
                      {lead.status}
                    </Badge>
                  </td>
                  <td>
                    <Score value={lead.score} />
                  </td>
                  <td>
                    <span className="owner-cell">
                      <Avatar name={lead.owner} size="sm" />
                      {lead.owner}
                    </span>
                  </td>
                  <td className="muted">{lead.lastActivity}</td>
                  <td>
                    <button className="row-action">
                      <MoreHorizontal />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {rows.length === 0 && (
            <EmptyState
              icon={<Search />}
              title="No matching leads"
              description="Try changing your search or filters."
            />
          )}
        </div>
        <Pagination
          page={page}
          total={Math.max(1, Math.ceil(filtered.length / 10))}
          onChange={setPage}
        />
      </Card>
      <Modal
        open={create}
        onOpenChange={setCreate}
        title="Create a new lead"
        description="Add a prospect to your CRM workspace."
        footer={
          <>
            <Button variant="ghost" onClick={() => setCreate(false)}>
              Cancel
            </Button>
            <Button
              onClick={() => {
                setCreate(false);
                toast.success("Lead created");
              }}
            >
              Create lead
            </Button>
          </>
        }
      >
        <div className="form-grid">
          <label>
            First name
            <input className="input" placeholder="Jane" />
          </label>
          <label>
            Last name
            <input className="input" placeholder="Doe" />
          </label>
          <label className="full">
            Work email
            <input
              className="input"
              type="email"
              placeholder="jane@company.com"
            />
          </label>
          <label className="full">
            Company
            <input className="input" placeholder="Company name" />
          </label>
          <label>
            Status
            <select className="input">
              <option>NEW</option>
              <option>CONTACTED</option>
              <option>QUALIFIED</option>
            </select>
          </label>
          <label>
            Owner
            <select className="input">
              <option>Sarah Jones</option>
              <option>Alex Morgan</option>
            </select>
          </label>
        </div>
      </Modal>
    </div>
  );
}

export function LeadDetailPage() {
  const { leadId } = useParams();
  const navigate = useNavigate();
  const query = useLead(leadId);
  const activityQuery = useActivities(query.data?.companyId);
  const lead = query.data;
  const [tab, setTab] = useState("Overview");
  const [status, setStatus] = useState<LeadStatus>("NEW");
  useEffect(() => {
    // The detail form keeps an editable draft that is initialized by the query.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (lead) setStatus(lead.status);
  }, [lead]);
  if (query.isLoading) return <PageLoader />;
  if (!lead)
    return (
      <ResourceState
        loading={false}
        error={query.error}
        missing
        resource="lead"
        onRetry={() => void query.refetch()}
      >
        {null}
      </ResourceState>
    );
  return (
    <div className="page detail-page">
      <button className="back-link" onClick={() => navigate("/leads")}>
        <ArrowLeft />
        Back to leads
      </button>
      <Card className="entity-header">
        <div className="entity-main">
          <Avatar name={`${lead.firstName} ${lead.lastName}`} size="lg" />
          <div>
            <div className="entity-title">
              <h1>
                {lead.firstName} {lead.lastName}
              </h1>
              <Badge tone={statusTone(status)} dot>
                {status}
              </Badge>
            </div>
            <p>
              {lead.jobTitle} at <strong>{lead.company}</strong>
            </p>
            <div className="entity-meta">
              <span>
                <Mail />
                {lead.email}
              </span>
              <span>
                <Phone />
                {lead.phone}
              </span>
              <span>
                <MapPin />
                {lead.location}
              </span>
            </div>
          </div>
        </div>
        <div className="entity-actions">
          <Button
            variant="outline"
            onClick={() => toast.info("Lead editor opened in demo mode")}
          >
            <Edit3 />
            Edit
          </Button>
          <Button
            variant="outline"
            onClick={() => toast.success("Activity draft created")}
          >
            <Plus />
            Add activity
          </Button>
          <Button onClick={() => navigate(`/accounts/${lead.companyId}`)}>
            <Sparkles />
            Ask AI
          </Button>
        </div>
      </Card>
      <div className="detail-tabs">
        {[
          "Overview",
          "Activities",
          "Opportunities",
          "Tasks",
          "AI Insights",
          "Audit",
        ].map((item) => (
          <button
            key={item}
            className={tab === item ? "active" : ""}
            onClick={() => setTab(item)}
          >
            {item}
          </button>
        ))}
      </div>
      {tab === "Overview" && (
        <div className="detail-grid">
          <div className="detail-main">
            <Card>
              <div className="card-heading">
                <div>
                  <h2>Lead overview</h2>
                  <p>Qualification and relationship details</p>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => toast.info("Lead editor opened in demo mode")}
                >
                  <Edit3 />
                  Edit
                </Button>
              </div>
              <div className="definition-grid">
                <div>
                  <span>Company</span>
                  <strong>{lead.company}</strong>
                </div>
                <div>
                  <span>Job title</span>
                  <strong>{lead.jobTitle}</strong>
                </div>
                <div>
                  <span>Lead source</span>
                  <strong>{lead.source}</strong>
                </div>
                <div>
                  <span>Owner</span>
                  <strong>{lead.owner}</strong>
                </div>
                <div>
                  <span>Created</span>
                  <strong>{lead.createdAt}</strong>
                </div>
                <div>
                  <span>Last interaction</span>
                  <strong>{lead.lastActivity}</strong>
                </div>
              </div>
            </Card>
            <Card>
              <div className="card-heading">
                <div>
                  <h2>Recent activity</h2>
                  <p>Complete engagement history</p>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setTab("Activities")}
                >
                  View all
                </Button>
              </div>
              <ActivityTimeline
                activities={activityQuery.data ?? []}
                limit={4}
              />
            </Card>
          </div>
          <aside className="detail-aside">
            <Card className="score-card">
              <div className="card-heading">
                <h2>Lead score</h2>
                <Badge tone="purple">AI + rules</Badge>
              </div>
              <div className="score-gauge">
                <strong>{lead.score}</strong>
                <small>/ 100</small>
              </div>
              <Badge tone={lead.score >= 81 ? "purple" : "success"}>
                <Flame />
                {scoreLabel(lead.score)}
              </Badge>
              <div className="score-composition">
                {[
                  ["Rules", Math.min(96, lead.score + 4), 60],
                  ["Engagement", Math.max(45, lead.score - 3), 25],
                  ["AI semantic", Math.max(40, lead.score - 8), 15],
                ].map(([label, value, weight]) => (
                  <div key={label}>
                    <span>
                      <strong>{label}</strong>
                      <small>{weight}% contribution</small>
                    </span>
                    <div>
                      <i style={{ width: `${value}%` }} />
                    </div>
                    <b>{value}</b>
                  </div>
                ))}
              </div>
              <div className="score-factors">
                <div>
                  <CheckCircle2 />
                  <span>
                    <strong>Budget confirmed</strong>
                    <small>+20 points</small>
                  </span>
                </div>
                <div>
                  <CheckCircle2 />
                  <span>
                    <strong>Decision-maker identified</strong>
                    <small>+20 points</small>
                  </span>
                </div>
                <div>
                  <CheckCircle2 />
                  <span>
                    <strong>Demo completed</strong>
                    <small>+15 points</small>
                  </span>
                </div>
                <div>
                  <CheckCircle2 />
                  <span>
                    <strong>Pricing requested</strong>
                    <small>+20 points</small>
                  </span>
                </div>
                <div>
                  <CheckCircle2 />
                  <span>
                    <strong>Email engagement</strong>
                    <small>+5 points</small>
                  </span>
                </div>
                <div className="negative-factor">
                  <AlertTriangle />
                  <span>
                    <strong>Inactivity adjustment</strong>
                    <small>-6 points</small>
                  </span>
                </div>
              </div>
              <div className="score-history">
                <span>
                  Previous <strong>{Math.max(0, lead.score - 22)}</strong>
                </span>
                <ArrowRight />
                <span>
                  Current <strong>{lead.score}</strong>
                </span>
                <Badge tone="success">+22</Badge>
              </div>
            </Card>
            <Card>
              <div className="card-heading">
                <h2>Next task</h2>
                <Badge tone="warning">Due today</Badge>
              </div>
              <div className="next-task">
                <span>
                  <Calendar />
                </span>
                <div>
                  <strong>Send enterprise proposal</strong>
                  <small>Today · 4:00 PM</small>
                </div>
              </div>
              <Button
                variant="outline"
                className="full-button"
                onClick={() =>
                  toast.success("Task marked complete in demo mode")
                }
              >
                Mark complete
              </Button>
            </Card>
            <Card className="status-card">
              <h2>Move lead</h2>
              <select
                className="input"
                value={status}
                onChange={(e) => {
                  setStatus(e.target.value as LeadStatus);
                  toast.success("Lead status updated");
                }}
              >
                {[
                  "NEW",
                  "CONTACTED",
                  "QUALIFIED",
                  "PROPOSAL",
                  "NEGOTIATION",
                  "WON",
                  "LOST",
                ].map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </Card>
          </aside>
        </div>
      )}
      {tab === "Activities" && (
        <Card>
          <div className="card-heading">
            <div>
              <h2>Activity timeline</h2>
              <p>Emails, calls, meetings, notes and tasks</p>
            </div>
            <Button>
              <Plus />
              Add activity
            </Button>
          </div>
          <ActivityTimeline activities={activityQuery.data ?? []} />
        </Card>
      )}
      {tab === "Opportunities" && (
        <OpportunityTable filterCompany={lead.company} />
      )}{" "}
      {tab === "Tasks" && <TasksPage embedded filterCompany={lead.company} />}{" "}
      {tab === "AI Insights" && (
        <AIInsightPanel company={lead.company} score={lead.score} />
      )}{" "}
      {tab === "Audit" && (
        <Card>
          <div className="card-heading">
            <h2>Lead audit trail</h2>
          </div>
          <div className="audit-preview">
            No sensitive changes since the last qualification update.
          </div>
        </Card>
      )}
    </div>
  );
}

function ActivityTimeline({
  activities,
  limit,
}: {
  activities: import("../types").Activity[];
  limit?: number;
}) {
  const icons = {
    DEMO: Target,
    EMAIL: Mail,
    CALL: Phone,
    MEETING: Calendar,
    NOTE: FileText,
    TASK: CheckCircle2,
    SMS: MessageSquare,
  };
  return (
    <div className="timeline">
      {activities.slice(0, limit).map((activity) => {
        const Icon = icons[activity.type];
        return (
          <div key={activity.id}>
            <span
              className={`timeline-icon type-${activity.type.toLowerCase()}`}
            >
              <Icon />
            </span>
            <div>
              <div className="timeline-title">
                <strong>{activity.title}</strong>
                <time>{activity.date}</time>
              </div>
              <p>{activity.description}</p>
              <small>
                {activity.type} · {activity.user}
              </small>
            </div>
          </div>
        );
      })}
    </div>
  );
}

function AIInsightPanel({
  company,
  score,
}: {
  company: string;
  score: number;
}) {
  return (
    <div className="ai-insight-grid">
      <Card className="ai-summary-card">
        <span className="ai-label">
          <Sparkles />
          AI account insight
        </span>
        <h2>High-intent enterprise opportunity</h2>
        <p>
          {company} is showing {score >= 81 ? "very high" : "strong"}{" "}
          engagement. Recent CRM evidence supports a focused follow-up, while
          proposed updates remain subject to policy checks.
        </p>
        <Confidence value={Math.min(96, score + 7)} />
      </Card>
      <Card>
        <div className="card-heading">
          <h2>Qualification signals</h2>
        </div>
        {[
          "Budget is confirmed",
          "Decision authority identified",
          "Clear enterprise use case",
          "Implementation target this quarter",
        ].map((item) => (
          <div className="signal" key={item}>
            <Check />
            {item}
          </div>
        ))}
      </Card>
    </div>
  );
}

export function AccountsPage() {
  const navigate = useNavigate();
  const { data, isLoading } = useQuery({
    queryKey: queryKeys.accounts,
    queryFn: crmApi.accounts,
  });
  const [query, setQuery] = useState("");
  if (isLoading) return <PageLoader />;
  const filtered = (data ?? []).filter((a) =>
    a.name.toLowerCase().includes(query.toLowerCase()),
  );
  return (
    <div className="page">
      <PageHeader
        title="Accounts"
        description="A complete view of every customer relationship and revenue opportunity."
        actions={
          <Button>
            <Plus />
            Add account
          </Button>
        }
      />
      <div className="metric-row">
        <div>
          <span>Total accounts</span>
          <strong>{data?.length}</strong>
          <small>Across 7 industries</small>
        </div>
        <div>
          <span>Active pipeline</span>
          <strong>
            {money(
              (data ?? []).reduce((s, a) => s + a.pipelineValue, 0),
              true,
            )}
          </strong>
          <small className="green-text">+9.8%</small>
        </div>
        <div>
          <span>Customers</span>
          <strong>{data?.filter((a) => a.status === "Customer").length}</strong>
          <small>Healthy portfolio</small>
        </div>
        <div>
          <span>At risk</span>
          <strong>{data?.filter((a) => a.status === "At risk").length}</strong>
          <small className="red-text">Needs attention</small>
        </div>
      </div>
      <div className="account-toolbar">
        <SearchInput
          value={query}
          onChange={setQuery}
          placeholder="Search accounts…"
        />
        <Button variant="outline">
          <Filter />
          Filter
        </Button>
      </div>
      <div className="accounts-grid">
        {filtered.map((account) => (
          <Card key={account.id} className="account-card">
            <button
              className="account-card-link"
              onClick={() => navigate(`/accounts/${account.id}`)}
            >
              <div className="account-card-head">
                <span className="company-logo">
                  {account.name.slice(0, 2).toUpperCase()}
                </span>
                <Badge
                  tone={
                    account.status === "Customer"
                      ? "success"
                      : account.status === "At risk"
                        ? "danger"
                        : "info"
                  }
                  dot
                >
                  {account.status}
                </Badge>
              </div>
              <h2>{account.name}</h2>
              <p>
                {account.industry} · {account.location}
              </p>
              <div className="account-card-metrics">
                <div>
                  <span>Pipeline</span>
                  <strong>{money(account.pipelineValue, true)}</strong>
                </div>
                <div>
                  <span>Lead score</span>
                  <Score value={account.score} compact />
                </div>
                <div>
                  <span>Open opps.</span>
                  <strong>{account.opportunities}</strong>
                </div>
              </div>
              <footer>
                <span className="owner-cell">
                  <Avatar name={account.owner} size="sm" />
                  {account.owner}
                </span>
                <small>{account.lastActivity}</small>
              </footer>
            </button>
          </Card>
        ))}
      </div>
    </div>
  );
}

export function AccountDetailPage() {
  const queryClient = useQueryClient();
  const { refreshApprovals } = useApp();
  const { accountId } = useParams();
  const navigate = useNavigate();
  const accountQuery = useAccount(accountId);
  const intelligenceQuery = useAccountIntelligence(accountId);
  const activityQuery = useActivities(accountId);
  const opportunityQuery = useOpportunities(accountId);
  const leadsQuery = useLeads();
  const account = accountQuery.data;
  const intelligence = intelligenceQuery.data;
  const primaryLead = leadsQuery.data?.find(
    (lead) => lead.company === account?.name,
  );
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [summaryReady, setSummaryReady] = useState(true);
  const [recommendLoading, setRecommendLoading] = useState(false);
  const [emailLoading, setEmailLoading] = useState(false);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  useEffect(() => {
    if (intelligence) {
      // The email composer is an editable draft initialized by the AI context.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setSubject(intelligence.emailSubject);
      setBody(intelligence.emailBody);
    }
  }, [intelligence]);
  const runAnalysis = async (setter: (v: boolean) => void) => {
    if (!accountId) return;
    setter(true);
    try {
      const result = await aiApi.analyze(accountId);
      queryClient.setQueryData(["account-intelligence", accountId], result);
      setSummaryReady(true);
      toast.success("AI result generated from current CRM context");
      // The analysis can register a new proposal that needs a decision.
      await refreshApprovals().catch(() => undefined);
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "The analysis failed.",
      );
    } finally {
      setter(false);
    }
  };
  if (accountQuery.isLoading || intelligenceQuery.isLoading)
    return <PageLoader />;
  if (!account || !intelligence)
    return (
      <ResourceState
        loading={false}
        error={accountQuery.error ?? intelligenceQuery.error}
        missing
        resource="account"
        onRetry={() => {
          void accountQuery.refetch();
          void intelligenceQuery.refetch();
        }}
      >
        {null}
      </ResourceState>
    );
  return (
    <div className="page account-detail">
      <button className="back-link" onClick={() => navigate("/accounts")}>
        <ArrowLeft />
        Back to accounts
      </button>
      <Card className="account-hero">
        <div>
          <span className="company-logo large">
            {account.name.slice(0, 2).toUpperCase()}
          </span>
          <div>
            <div className="entity-title">
              <h1>{account.name}</h1>
              <Badge
                tone={account.status === "Customer" ? "success" : "info"}
                dot
              >
                {account.status}
              </Badge>
            </div>
            <p>
              {account.industry} · {account.location}
            </p>
            <a href={`https://${account.website}`}>
              <Globe2 />
              {account.website}
            </a>
          </div>
        </div>
        <div className="entity-actions">
          <Button variant="outline">
            <Edit3 />
            Edit account
          </Button>
          <Button>
            <Plus />
            Add activity
          </Button>
        </div>
        <div className="account-hero-metrics">
          <div>
            <span>Account owner</span>
            <strong>
              <Avatar name={account.owner} size="sm" />
              {account.owner}
            </strong>
          </div>
          <div>
            <span>Open opportunities</span>
            <strong>{account.opportunities}</strong>
          </div>
          <div>
            <span>Pipeline value</span>
            <strong>{money(account.pipelineValue)}</strong>
          </div>
          <div>
            <span>Lead score</span>
            <Score value={account.score} />
          </div>
          <div>
            <span>Last activity</span>
            <strong>{account.lastActivity}</strong>
          </div>
        </div>
      </Card>
      <div className="ai-section-head">
        <div>
          <span>
            <Sparkles />
          </span>
          <div>
            <h2>AI Sales Assistant</h2>
            <p>
              Grounded in CRM activity, tasks, opportunities, and approved
              knowledge.
            </p>
          </div>
        </div>
        <Badge tone="success" dot>
          Context synced just now
        </Badge>
      </div>
      <div className="account-ai-grid">
        <Card className="account-summary">
          <div className="card-heading">
            <div>
              <span className="ai-label">
                <Bot />
                ACCOUNT SUMMARY
              </span>
              <h2>What’s happening with {account.name}</h2>
            </div>
            <Button
              variant="outline"
              size="sm"
              loading={summaryLoading}
              onClick={() => void runAnalysis(setSummaryLoading)}
            >
              <Sparkles />
              Generate summary
            </Button>
          </div>
          {summaryReady && (
            <>
              <p className="summary-copy">{intelligence.summary}</p>
              <div className="insight-chips">
                <span>
                  <CheckCircle2 />
                  Budget confirmed
                </span>
                <span>
                  <Users />
                  Decision group identified
                </span>
                <span>
                  <Target />
                  Decision this quarter
                </span>
              </div>
              <div className="summary-footer">
                <span>Generated from 18 CRM records</span>
                <span>Updated 2 min ago</span>
              </div>
            </>
          )}
        </Card>
        <Card className="next-action-card">
          <div className="card-heading">
            <span className="ai-label">
              <Target />
              RECOMMENDED NEXT ACTION
            </span>
            <Badge tone="danger">HIGH PRIORITY</Badge>
          </div>
          <h2>{intelligence.recommendation}</h2>
          <p>
            Complete this within the next <strong>24 hours</strong> while buying
            intent is high.
          </p>
          <div className="rationale">
            <span>Why this action</span>
            <p>{intelligence.recommendationReason}</p>
          </div>
          <Confidence value={intelligence.confidence} />
          <Button
            loading={recommendLoading}
            onClick={() => void runAnalysis(setRecommendLoading)}
          >
            <Sparkles />
            Regenerate recommendation
          </Button>
        </Card>
        <Card className="email-draft-card">
          <div className="card-heading">
            <div>
              <span className="ai-label">
                <Mail />
                AI FOLLOW-UP DRAFT
              </span>
              <h2>Ready for your review</h2>
            </div>
            <div>
              <CopyButton text={`${subject}\n\n${body}`} />
              <Button
                variant="outline"
                size="sm"
                loading={emailLoading}
                onClick={() => void runAnalysis(setEmailLoading)}
              >
                <Sparkles />
                Regenerate
              </Button>
            </div>
          </div>
          <label>
            Subject
            <input
              className="input"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
            />
          </label>
          <label>
            Message
            <textarea
              className="textarea email-body"
              value={body}
              onChange={(e) => setBody(e.target.value)}
            />
          </label>
          <div className="email-meta">
            <span>
              Tone <Badge>Professional</Badge>
            </span>
            <span>
              Objective <Badge>Schedule proposal review</Badge>
            </span>
            <Button
              onClick={() =>
                toast.success("Email saved as a draft — no message was sent")
              }
            >
              <FileText />
              Save as draft
            </Button>
          </div>
        </Card>
        <Card className="ai-proposal-card">
          <div className="proposal-ribbon">
            <Sparkles />
            AI PROPOSED ACTION
          </div>
          <div className="card-heading">
            <div>
              <h2>Change lead status</h2>
              <p>
                {primaryLead
                  ? `${primaryLead.firstName} ${primaryLead.lastName}`
                  : "Primary contact"}{" "}
                · {account.name}
              </p>
            </div>
            <Badge tone="warning" dot>
              Approval required
            </Badge>
          </div>
          <div className="value-change large">
            <div>
              <small>Current status</small>
              <strong>CONTACTED</strong>
            </div>
            <ArrowRight />
            <div>
              <small>Proposed status</small>
              <strong>QUALIFIED</strong>
            </div>
          </div>
          <div className="reason">
            <span>AI rationale</span>
            <p>
              Budget, decision authority, business need, and target timeline
              were confirmed.
            </p>
          </div>
          <Confidence value={intelligence.confidence} />
          <Button onClick={() => navigate("/approvals")}>
            Review in approvals
            <ArrowRight />
          </Button>
        </Card>
      </div>
      <div className="account-lower-grid">
        <Card>
          <div className="card-heading">
            <div>
              <h2>Recent activity</h2>
              <p>Latest customer signals</p>
            </div>
            <Button variant="ghost" size="sm">
              View all
            </Button>
          </div>
          <ActivityTimeline activities={activityQuery.data ?? []} limit={4} />
        </Card>
        <Card>
          <div className="card-heading">
            <div>
              <h2>Open opportunities</h2>
              <p>{money(account.pipelineValue)} in pipeline</p>
            </div>
          </div>
          {(opportunityQuery.data ?? []).map((o) => (
            <div className="opportunity-mini" key={o.id}>
              <div>
                <strong>{o.name}</strong>
                <small>{o.expectedClose}</small>
              </div>
              <span>
                <strong>{money(o.amount)}</strong>
                <Badge tone={statusTone(o.stage)}>{o.stage}</Badge>
              </span>
            </div>
          ))}
          {(opportunityQuery.data ?? []).length === 0 && (
            <EmptyState
              icon={<BriefcaseBusiness />}
              title="No open opportunities"
              description="Create an opportunity for this account."
            />
          )}
        </Card>
      </div>
    </div>
  );
}

export function OpportunitiesPage() {
  const [view, setView] = useState<"table" | "board">("board");
  const { data: opportunityData = [], isLoading } = useOpportunities();
  if (isLoading) return <PageLoader />;
  const open = opportunityData.filter(
    (item) => !["WON", "LOST"].includes(item.stage),
  );
  const pipeline = open.reduce((sum, item) => sum + item.amount, 0);
  const average = Math.round(
    opportunityData.reduce((sum, item) => sum + item.amount, 0) /
      Math.max(1, opportunityData.length),
  );
  return (
    <div className="page">
      <PageHeader
        title="Opportunities"
        description="Track value, momentum, and risk across every active deal."
        actions={
          <Button>
            <Plus />
            New opportunity
          </Button>
        }
      />
      <div className="metric-row">
        <div>
          <span>Open pipeline</span>
          <strong>{money(pipeline, true)}</strong>
          <small className="green-text">+9.8%</small>
        </div>
        <div>
          <span>Weighted pipeline</span>
          <strong>
            {money(
              open.reduce(
                (sum, item) => sum + (item.amount * item.probability) / 100,
                0,
              ),
              true,
            )}
          </strong>
          <small>58.8% weighted</small>
        </div>
        <div>
          <span>Win rate</span>
          <strong>32.4%</strong>
          <small className="green-text">+2.6 pts</small>
        </div>
        <div>
          <span>Avg. deal size</span>
          <strong>{money(average, true)}</strong>
          <small>Across {opportunityData.length} deals</small>
        </div>
      </div>
      <div className="view-toolbar">
        <div className="segmented">
          <button
            className={view === "board" ? "active" : ""}
            onClick={() => setView("board")}
          >
            <SquareKanban />
            Pipeline
          </button>
          <button
            className={view === "table" ? "active" : ""}
            onClick={() => setView("table")}
          >
            <List />
            Table
          </button>
        </div>
        <Button variant="outline">
          <Filter />
          Filter
        </Button>
      </div>
      {view === "board" ? (
        <OpportunityBoard opportunities={opportunityData} />
      ) : (
        <OpportunityTable opportunities={opportunityData} />
      )}
    </div>
  );
}
function OpportunityBoard({
  opportunities,
}: {
  opportunities: import("../types").Opportunity[];
}) {
  const stages = [
    "NEW",
    "CONTACTED",
    "QUALIFIED",
    "PROPOSAL",
    "NEGOTIATION",
    "WON",
  ];
  return (
    <div className="kanban">
      {stages.map((stage) => {
        const items = opportunities.filter((o) => o.stage === stage);
        return (
          <div className="kanban-column" key={stage}>
            <header>
              <span>
                <i className={`stage-${stage.toLowerCase()}`} />
                {stage}
              </span>
              <b>{items.length}</b>
              <small>
                {money(
                  items.reduce((s, o) => s + o.amount, 0),
                  true,
                )}
              </small>
            </header>
            <div>
              {items.map((item) => (
                <Card className="deal-card" key={item.id}>
                  <Badge tone={statusTone(item.stage)}>
                    {item.probability}% probability
                  </Badge>
                  <h3>{item.name}</h3>
                  <p>
                    <Building2 />
                    {item.company}
                  </p>
                  <strong>{money(item.amount)}</strong>
                  <footer>
                    <span>
                      <Avatar name={item.owner} size="sm" />
                      {item.owner.split(" ")[0]}
                    </span>
                    <small>{item.age} days</small>
                  </footer>
                </Card>
              ))}
              {!items.length && (
                <div className="kanban-empty">No opportunities</div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
function OpportunityTable({
  filterCompany,
  opportunities: provided,
}: {
  filterCompany?: string;
  opportunities?: import("../types").Opportunity[];
}) {
  const query = useOpportunities();
  const opportunities = provided ?? query.data ?? [];
  const list = filterCompany
    ? opportunities.filter((o) => o.company === filterCompany)
    : opportunities;
  return (
    <Card className="table-card">
      <div className="data-table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Opportunity</th>
              <th>Company</th>
              <th>Amount</th>
              <th>Stage</th>
              <th>Probability</th>
              <th>Expected close</th>
              <th>Owner</th>
            </tr>
          </thead>
          <tbody>
            {list.map((o) => (
              <tr key={o.id}>
                <td>
                  <strong>{o.name}</strong>
                </td>
                <td>{o.company}</td>
                <td>
                  <strong>{money(o.amount)}</strong>
                </td>
                <td>
                  <Badge tone={statusTone(o.stage)} dot>
                    {o.stage}
                  </Badge>
                </td>
                <td>
                  <span className="probability">
                    <i style={{ width: `${o.probability}%` }} />
                  </span>
                  {o.probability}%
                </td>
                <td>{o.expectedClose}</td>
                <td>{o.owner}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

export function TasksPage({
  embedded = false,
  filterCompany,
}: {
  embedded?: boolean;
  filterCompany?: string;
}) {
  const { appTasks, toggleTask } = useApp();
  const [filter, setFilter] = useState("OPEN");
  const list = appTasks.filter(
    (t) =>
      (filterCompany ? t.relatedTo === filterCompany : true) &&
      (filter === "ALL" ||
        (filter === "UPCOMING" && t.status !== "COMPLETED") ||
        t.status === filter),
  );
  const content = (
    <>
      <div className="task-filters">
        {["OPEN", "IN_PROGRESS", "UPCOMING", "COMPLETED", "ALL"].map((item) => (
          <button
            className={filter === item ? "active" : ""}
            key={item}
            onClick={() => setFilter(item)}
          >
            {item.replace("_", " ")}
          </button>
        ))}
      </div>
      <Card className="task-list">
        {list.map((task) => (
          <div
            className={task.status === "COMPLETED" ? "task-done" : ""}
            key={task.id}
          >
            <button
              className="task-checkbox"
              onClick={() => {
                toggleTask(task.id);
                toast.success(
                  task.status === "COMPLETED"
                    ? "Task reopened"
                    : "Task completed",
                );
              }}
            >
              {task.status === "COMPLETED" && <Check />}
            </button>
            <span className="task-body">
              <strong>{task.title}</strong>
              <small>
                {task.relatedTo} · {task.category}
              </small>
            </span>
            <Badge
              tone={
                task.priority === "URGENT"
                  ? "danger"
                  : task.priority === "HIGH"
                    ? "warning"
                    : "neutral"
              }
            >
              {task.priority}
            </Badge>
            <span className="owner-cell">
              <Avatar name={task.owner} size="sm" />
              {task.owner}
            </span>
            <span className={task.dueDate === "Today" ? "due-today" : ""}>
              {task.dueDate}
            </span>
            <button className="row-action">
              <MoreHorizontal />
            </button>
          </div>
        ))}
      </Card>
    </>
  );
  if (embedded) return <div>{content}</div>;
  return (
    <div className="page">
      <PageHeader
        title="Tasks"
        description="Keep every customer commitment and next step on track."
        actions={
          <Button>
            <Plus />
            Create task
          </Button>
        }
      />
      <div className="metric-row">
        <div>
          <span>Due today</span>
          <strong>8</strong>
          <small className="red-text">2 overdue</small>
        </div>
        <div>
          <span>In progress</span>
          <strong>6</strong>
          <small>Across 4 owners</small>
        </div>
        <div>
          <span>Upcoming</span>
          <strong>11</strong>
          <small>Next 7 days</small>
        </div>
        <div>
          <span>Completed</span>
          <strong>24</strong>
          <small className="green-text">This week</small>
        </div>
      </div>
      {content}
    </div>
  );
}
