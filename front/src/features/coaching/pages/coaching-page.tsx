import {
  Award,
  CheckCircle2,
  Sparkles,
  Target,
  TrendingUp,
  Users,
} from "lucide-react";
import { PageHeader } from "../../../components/shared";
import { Avatar, Badge, Card, PageLoader, Score } from "../../../components/ui";
import { useCoaching } from "../../../hooks/use-data";

export function CoachingPage() {
  const { data = [], isLoading } = useCoaching();
  if (isLoading) return <PageLoader />;
  const profile = data[0];
  if (!profile) return null;
  return (
    <div className="page">
      <PageHeader
        eyebrow="MANAGER VIEW"
        title="Sales Coaching"
        description="Conversation-level performance insights grounded in analyzed calls."
        actions={
          <Badge tone="warning">Demo coaching · not an HR assessment</Badge>
        }
      />
      <Card className="coach-hero">
        <Avatar name={profile.name} size="lg" />
        <div>
          <h2>{profile.name}</h2>
          <p>{profile.role} · Revenue team</p>
        </div>
        <div>
          <span>Calls analyzed</span>
          <strong>{profile.callsAnalyzed}</strong>
        </div>
        <div>
          <span>Conversion rate</span>
          <strong>{profile.conversionRate}%</strong>
        </div>
        <div>
          <span>AI coaching score</span>
          <Score value={profile.score} />
        </div>
      </Card>
      <div className="coaching-layout">
        <Card className="coaching-metrics">
          <div className="card-heading">
            <div>
              <h2>Coaching metrics</h2>
              <p>Rolling 30-day analysis</p>
            </div>
            <Award />
          </div>
          {profile.metrics.map((metric) => (
            <div className="coaching-metric" key={metric.label}>
              <span>{metric.label}</span>
              <div>
                <i style={{ width: `${metric.value}%` }} />
              </div>
              <strong>{metric.value}%</strong>
            </div>
          ))}
        </Card>
        <Card className="coaching-recommendation">
          <span className="ai-label">
            <Sparkles />
            AI COACHING RECOMMENDATION
          </span>
          <h2>Reframe pricing objections around business value</h2>
          <p>{profile.recommendation}</p>
          <div>
            <Target />
            <span>
              <strong>Suggested practice</strong>
              <small>
                Ask: “Which operational cost would this initiative need to
                reduce to make the investment compelling?”
              </small>
            </span>
          </div>
        </Card>
        <Card>
          <div className="card-heading">
            <div>
              <h2>Observed strengths</h2>
              <p>Consistent behaviors across analyzed calls</p>
            </div>
            <TrendingUp />
          </div>
          <div className="coaching-list">
            {profile.strengths.map((item) => (
              <div key={item}>
                <CheckCircle2 />
                {item}
              </div>
            ))}
          </div>
        </Card>
        <Card>
          <div className="card-heading">
            <div>
              <h2>Focus areas</h2>
              <p>Recommended for the next coaching session</p>
            </div>
            <Users />
          </div>
          <div className="coaching-list focus">
            {profile.focusAreas.map((item) => (
              <div key={item}>
                <Target />
                {item}
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
