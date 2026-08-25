import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ArrowRight,
  BriefcaseBusiness,
  CheckCircle2,
  CircleDollarSign,
  Flame,
  ListTodo,
  Sparkles,
  Target,
  Users,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import {
  activityData,
  initialApprovals,
  leads,
  pipelineData,
  sourceData,
  tasks,
} from "../data/mock-data";
import { Avatar, Badge, Button, Card, Score } from "../components/ui";
import { KpiCard, PageHeader } from "../components/shared";

export function DashboardPage() {
  const navigate = useNavigate();
  return (
    <div className="page">
      <PageHeader
        eyebrow="TUESDAY, AUGUST 25"
        title="Good afternoon, Sarah"
        description="Here’s what needs your attention across the revenue engine."
        actions={<Button variant="outline">Last 30 days</Button>}
      />
      <div className="attention-strip">
        <div className="attention-icon">
          <Sparkles />
        </div>
        <div>
          <strong>3 AI actions are waiting for review</strong>
          <p>
            Approving them now will keep two high-intent opportunities moving.
          </p>
        </div>
        <Button size="sm" onClick={() => navigate("/approvals")}>
          Review actions
          <ArrowRight />
        </Button>
      </div>
      <div className="kpi-grid seven">
        <KpiCard
          label="Total leads"
          value="1,284"
          change="8.2%"
          icon={<Users />}
        />
        <KpiCard
          label="Qualified leads"
          value="184"
          change="12.4%"
          icon={<Target />}
        />
        <KpiCard label="Hot leads" value="47" change="5.6%" icon={<Flame />} />
        <KpiCard
          label="Open opportunities"
          value="86"
          change="4.1%"
          icon={<BriefcaseBusiness />}
        />
        <KpiCard
          label="Pipeline value"
          value="$2.84M"
          change="9.8%"
          icon={<CircleDollarSign />}
        />
        <KpiCard
          label="Pending tasks"
          value="28"
          change="-6.3%"
          icon={<ListTodo />}
        />
        <KpiCard
          label="AI approvals"
          value="3"
          icon={<CheckCircle2 />}
          accent="#8b70f4"
        />
      </div>
      <div className="dashboard-grid">
        <Card className="chart-card pipeline-chart">
          <div className="card-heading">
            <div>
              <h2>Sales pipeline</h2>
              <p>Opportunity value and conversion by stage</p>
            </div>
            <Badge tone="success">$2.84M total</Badge>
          </div>
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={pipelineData}
                margin={{ top: 10, right: 4, left: -20, bottom: 0 }}
              >
                <CartesianGrid vertical={false} stroke="var(--line)" />
                <XAxis dataKey="stage" axisLine={false} tickLine={false} />
                <YAxis
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v) => `$${v}k`}
                />
                <Tooltip
                  cursor={{ fill: "var(--surface-muted)" }}
                  contentStyle={{
                    border: "1px solid var(--line)",
                    borderRadius: 10,
                    boxShadow: "var(--shadow)",
                  }}
                  formatter={(value) => [`$${value}k`, "Pipeline"]}
                />
                <Bar dataKey="amount" radius={[5, 5, 0, 0]} fill="#20b486" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card className="chart-card source-chart">
          <div className="card-heading">
            <div>
              <h2>Lead sources</h2>
              <p>Acquisition mix this month</p>
            </div>
          </div>
          <div className="donut-wrap">
            <ResponsiveContainer width="54%" height={210}>
              <PieChart>
                <Pie
                  data={sourceData}
                  dataKey="value"
                  innerRadius={62}
                  outerRadius={84}
                  paddingAngle={3}
                >
                  {sourceData.map((item) => (
                    <Cell key={item.name} fill={item.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <div className="donut-total">
              <strong>1,284</strong>
              <small>Total leads</small>
            </div>
            <div className="chart-legend">
              {sourceData.map((item) => (
                <div key={item.name}>
                  <i style={{ background: item.color }} />
                  <span>{item.name}</span>
                  <strong>{item.value}%</strong>
                </div>
              ))}
            </div>
          </div>
        </Card>
        <Card className="chart-card activity-chart">
          <div className="card-heading">
            <div>
              <h2>Team activity</h2>
              <p>Engagement volume over the past 7 days</p>
            </div>
            <div className="inline-legend">
              <span>
                <i className="green" />
                Emails
              </span>
              <span>
                <i className="purple" />
                Calls
              </span>
            </div>
          </div>
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={activityData}
                margin={{ top: 10, right: 8, left: -22, bottom: 0 }}
              >
                <CartesianGrid vertical={false} stroke="var(--line)" />
                <XAxis dataKey="day" axisLine={false} tickLine={false} />
                <YAxis axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    border: "1px solid var(--line)",
                    borderRadius: 10,
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="emails"
                  stroke="#20b486"
                  strokeWidth={2.4}
                  dot={false}
                />
                <Line
                  type="monotone"
                  dataKey="calls"
                  stroke="#8373e6"
                  strokeWidth={2.4}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card className="recommendations-panel">
          <div className="card-heading">
            <div>
              <h2>AI recommendations</h2>
              <p>Highest-impact next actions</p>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate("/ai-assistant")}
            >
              View all
            </Button>
          </div>
          <div className="recommendation-list">
            {[
              {
                company: "ACME Corporation",
                action: "Send enterprise pricing proposal",
                priority: "High",
                score: 91,
              },
              {
                company: "VantaWorks",
                action: "Schedule security review",
                priority: "High",
                score: 88,
              },
              {
                company: "Lumen Finance",
                action: "Engage regional decision-maker",
                priority: "Medium",
                score: 82,
              },
            ].map((item, index) => (
              <button
                key={item.company}
                onClick={() => navigate(`/accounts/${index + 1}`)}
              >
                <span className="ai-mini">
                  <Sparkles />
                </span>
                <span>
                  <strong>{item.company}</strong>
                  <small>{item.action}</small>
                </span>
                <Badge tone={item.priority === "High" ? "danger" : "warning"}>
                  {item.priority}
                </Badge>
                <em>{item.score}%</em>
              </button>
            ))}
          </div>
        </Card>
        <Card className="recent-leads">
          <div className="card-heading">
            <div>
              <h2>Recent leads</h2>
              <p>Latest activity across your pipeline</p>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate("/leads")}
            >
              View all
              <ArrowRight />
            </Button>
          </div>
          <div className="mini-table">
            <div className="mini-row header">
              <span>Lead</span>
              <span>Status</span>
              <span>Score</span>
              <span>Owner</span>
              <span>Last activity</span>
            </div>
            {leads.slice(0, 5).map((lead) => (
              <button
                className="mini-row"
                key={lead.id}
                onClick={() => navigate(`/leads/${lead.id}`)}
              >
                <span className="person-cell">
                  <Avatar
                    size="sm"
                    name={`${lead.firstName} ${lead.lastName}`}
                  />
                  <span>
                    <strong>
                      {lead.firstName} {lead.lastName}
                    </strong>
                    <small>{lead.company}</small>
                  </span>
                </span>
                <span>
                  <Badge
                    tone={
                      lead.status === "QUALIFIED"
                        ? "success"
                        : lead.status === "PROPOSAL"
                          ? "purple"
                          : "neutral"
                    }
                    dot
                  >
                    {lead.status}
                  </Badge>
                </span>
                <span>
                  <Score value={lead.score} compact />
                </span>
                <span>{lead.owner}</span>
                <span className="muted">{lead.lastActivity}</span>
              </button>
            ))}
          </div>
        </Card>
        <Card className="upcoming-tasks">
          <div className="card-heading">
            <div>
              <h2>Upcoming tasks</h2>
              <p>Due soon</p>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate("/tasks")}
            >
              View all
            </Button>
          </div>
          <div className="task-mini-list">
            {tasks.slice(0, 4).map((task) => (
              <div key={task.id}>
                <button className="task-check" />
                <span>
                  <strong>{task.title}</strong>
                  <small>{task.relatedTo}</small>
                </span>
                <div>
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
                  <small>{task.dueDate}</small>
                </div>
              </div>
            ))}
          </div>
        </Card>
        <Card className="pending-panel">
          <div className="card-heading">
            <div>
              <h2>Pending approvals</h2>
              <p>AI-proposed changes</p>
            </div>
          </div>
          {initialApprovals
            .filter((a) => a.status === "PENDING")
            .slice(0, 2)
            .map((a) => (
              <div className="pending-item" key={a.id}>
                <span>
                  <Sparkles />
                </span>
                <div>
                  <strong>{a.resource.split(" · ")[0]}</strong>
                  <small>{a.actionType}</small>
                  <p>
                    {a.currentValue} <ArrowRight /> {a.proposedValue}
                  </p>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => navigate("/approvals")}
                >
                  Review
                </Button>
              </div>
            ))}
        </Card>
      </div>
    </div>
  );
}
