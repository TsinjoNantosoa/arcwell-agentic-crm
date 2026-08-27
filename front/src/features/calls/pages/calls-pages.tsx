import { useMemo, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Bot,
  Check,
  Clock3,
  Copy,
  Headphones,
  Pause,
  Phone,
  Play,
  Search,
  ShieldCheck,
  Sparkles,
  Volume2,
} from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import { Confidence, PageHeader } from "../../../components/shared";
import { ResourceState } from "../../../components/resource-state";
import { TechnicalDetails } from "../../../components/technical-details";
import {
  Avatar,
  Badge,
  Button,
  Card,
  PageLoader,
  Score,
  SearchInput,
} from "../../../components/ui";
import {
  useCall,
  useCalls,
  useSubmitCallProposals,
} from "../../../hooks/use-data";

const formatDuration = (seconds: number) =>
  `${Math.floor(seconds / 60)}m ${String(seconds % 60).padStart(2, "0")}s`;
const sentimentTone = (value: string) =>
  value === "POSITIVE"
    ? "success"
    : value === "NEGATIVE"
      ? "danger"
      : "neutral";

export function CallsPage() {
  const navigate = useNavigate();
  const { data = [], isLoading } = useCalls();
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("ALL");
  const rows = data.filter(
    (call) =>
      (status === "ALL" || call.status === status) &&
      `${call.contactName} ${call.company} ${call.salesAgent}`
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  if (isLoading) return <PageLoader />;
  const average = Math.round(
    data
      .filter((c) => c.status === "ANALYZED")
      .reduce((sum, c) => sum + c.quality.overall, 0) /
      Math.max(1, data.filter((c) => c.status === "ANALYZED").length),
  );
  return (
    <div className="page">
      <PageHeader
        eyebrow="CONVERSATION INTELLIGENCE"
        title="Call Intelligence"
        description="Structured insights, coaching signals, and controlled CRM proposals from recorded calls."
        actions={<Badge tone="warning">Demo analysis · no live audio</Badge>}
      />
      <div className="metric-row">
        <div>
          <span>Calls analyzed</span>
          <strong>{data.filter((c) => c.status === "ANALYZED").length}</strong>
          <small>This month</small>
        </div>
        <div>
          <span>Average quality</span>
          <strong>{average}/100</strong>
          <small className="green-text">+4 points</small>
        </div>
        <div>
          <span>Follow-ups required</span>
          <strong>{data.filter((c) => c.followUpRequired).length}</strong>
          <small>Across active accounts</small>
        </div>
        <div>
          <span>High intent</span>
          <strong>{data.filter((c) => c.intent === "HIGH").length}</strong>
          <small>Ready for action</small>
        </div>
      </div>
      <Card className="table-card">
        <div className="table-toolbar">
          <SearchInput
            value={query}
            onChange={setQuery}
            placeholder="Search contact, company, or agent…"
          />
          <select
            className="input compact-select"
            value={status}
            onChange={(event) => setStatus(event.target.value)}
          >
            <option value="ALL">All statuses</option>
            <option>ANALYZED</option>
            <option>PROCESSING</option>
            <option>FAILED</option>
          </select>
        </div>
        <div className="data-table-wrap">
          <table className="data-table calls-table">
            <thead>
              <tr>
                <th>Contact</th>
                <th>Sales agent</th>
                <th>Date</th>
                <th>Duration</th>
                <th>Provider</th>
                <th>Sentiment</th>
                <th>Quality</th>
                <th>Disposition</th>
                <th>Follow-up</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {rows.map((call) => (
                <tr key={call.id} onClick={() => navigate(`/calls/${call.id}`)}>
                  <td>
                    <span className="person-cell">
                      <Avatar name={call.contactName} />
                      <span>
                        <strong>{call.contactName}</strong>
                        <small>{call.company}</small>
                      </span>
                    </span>
                  </td>
                  <td>{call.salesAgent}</td>
                  <td>{call.occurredAt.split(" · ")[0]}</td>
                  <td>{formatDuration(call.durationSeconds)}</td>
                  <td>
                    <Badge>{call.provider}</Badge>
                  </td>
                  <td>
                    <Badge tone={sentimentTone(call.sentiment)} dot>
                      {call.sentiment}
                    </Badge>
                  </td>
                  <td>
                    <Score value={call.quality.overall} />
                  </td>
                  <td>{call.disposition}</td>
                  <td>
                    <Badge tone={call.followUpRequired ? "warning" : "success"}>
                      {call.followUpRequired ? "Required" : "Complete"}
                    </Badge>
                  </td>
                  <td>
                    <Badge
                      tone={
                        call.status === "ANALYZED"
                          ? "success"
                          : call.status === "FAILED"
                            ? "danger"
                            : "warning"
                      }
                      dot
                    >
                      {call.status}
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
    </div>
  );
}

export function CallDetailPage() {
  const { callId } = useParams();
  const navigate = useNavigate();
  const query = useCall(callId);
  const call = query.data;
  const [playing, setPlaying] = useState(false);
  const [transcriptQuery, setTranscriptQuery] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const submitProposals = useSubmitCallProposals();
  const transcript = useMemo(
    () =>
      call?.transcript.filter((segment) =>
        `${segment.speaker} ${segment.text}`
          .toLowerCase()
          .includes(transcriptQuery.toLowerCase()),
      ) ?? [],
    [call, transcriptQuery],
  );
  return (
    <ResourceState
      loading={query.isLoading}
      error={query.error}
      missing={!query.isLoading && !call}
      resource="call"
      onRetry={() => void query.refetch()}
    >
      {call && (
        <div className="page call-detail">
          <button className="back-link" onClick={() => navigate("/calls")}>
            <ArrowLeft />
            Back to calls
          </button>
          <Card className="call-hero">
            <div>
              <Avatar name={call.contactName} size="lg" />
              <div>
                <div className="entity-title">
                  <h1>{call.contactName}</h1>
                  <Badge tone="success" dot>
                    {call.status}
                  </Badge>
                </div>
                <p>
                  {call.company} · Call with {call.salesAgent}
                </p>
                <div className="entity-meta">
                  <span>
                    <Clock3 />
                    {call.occurredAt}
                  </span>
                  <span>
                    <Phone />
                    {formatDuration(call.durationSeconds)}
                  </span>
                  <span>
                    <Headphones />
                    {call.provider}
                  </span>
                </div>
              </div>
            </div>
            <TechnicalDetails
              details={{
                request_id: call.requestId,
                correlation_id: call.correlationId,
                provider: call.provider,
                duration_seconds: call.durationSeconds,
                analysis_status: call.status,
                environment: "DEMO",
              }}
            />
          </Card>
          <Card className="mock-player">
            <button onClick={() => setPlaying(!playing)}>
              {playing ? <Pause /> : <Play />}
            </button>
            <div>
              <span>
                {playing
                  ? "Playing demo representation"
                  : "Recording representation"}
              </span>
              <div className="waveform">
                {Array.from({ length: 48 }, (_, index) => (
                  <i
                    key={index}
                    className={playing && index < 16 ? "active" : ""}
                    style={{ height: `${8 + ((index * 13) % 24)}px` }}
                  />
                ))}
              </div>
            </div>
            <time>
              {playing ? "05:42" : "00:00"} /{" "}
              {formatDuration(call.durationSeconds)}
            </time>
            <Volume2 />
          </Card>
          <div className="call-insight-grid">
            <Card className="call-summary">
              <span className="ai-label">
                <Sparkles />
                AI CALL SUMMARY
              </span>
              <h2>Strong enterprise buying intent</h2>
              <p>{call.summary}</p>
              <div className="objection-list">
                <span>Detected objections</span>
                {call.objections.map((item) => (
                  <Badge key={item} tone="warning">
                    {item}
                  </Badge>
                ))}
              </div>
              <Confidence value={call.confidence} />
            </Card>
            <Card className="call-analysis">
              <div className="card-heading">
                <h2>Call analysis</h2>
                <Badge tone="warning">Demo model output</Badge>
              </div>
              <div className="analysis-grid">
                <div>
                  <span>Customer intent</span>
                  <strong className="green-text">{call.intent}</strong>
                </div>
                <div>
                  <span>Sentiment</span>
                  <strong>{call.sentiment}</strong>
                </div>
                <div>
                  <span>Follow-up required</span>
                  <strong>{call.followUpRequired ? "YES" : "NO"}</strong>
                </div>
                <div>
                  <span>AI confidence</span>
                  <strong>{call.confidence}%</strong>
                </div>
              </div>
            </Card>
            <Card className="quality-card">
              <div className="card-heading">
                <div>
                  <h2>Sales Quality Score</h2>
                  <p>Conversation-level coaching evaluation</p>
                </div>
                <strong>
                  {call.quality.overall}
                  <small>/100</small>
                </strong>
              </div>
              {[
                ["Script adherence", call.quality.scriptAdherence],
                ["Discovery quality", call.quality.discoveryQuality],
                ["Objection handling", call.quality.objectionHandling],
                ["Next-step clarity", call.quality.nextStepClarity],
              ].map(([label, value]) => (
                <div className="quality-row" key={label}>
                  <span>{label}</span>
                  <div>
                    <i style={{ width: `${value}%` }} />
                  </div>
                  <strong>{value}%</strong>
                </div>
              ))}
              <div className="ratio">
                <span>Talk / listen ratio</span>
                <strong>
                  {call.quality.talkRatio} / {call.quality.listenRatio}
                </strong>
                <div>
                  <i style={{ width: `${call.quality.talkRatio}%` }} />
                  <b />
                </div>
              </div>
            </Card>
            <Card className="call-actions">
              <div className="card-heading">
                <div>
                  <span className="ai-label">
                    <Bot />
                    STRUCTURED TOOL PROPOSALS
                  </span>
                  <h2>AI Proposed CRM Updates</h2>
                </div>
                <Badge tone={submitted ? "success" : "warning"} dot>
                  {submitted ? "Submitted" : "Review required"}
                </Badge>
              </div>
              {call.proposedActions.map((action) => (
                <div className="proposed-update" key={action.type}>
                  <span>
                    <strong>{action.type}</strong>
                    <small>SuiteCRM proposal</small>
                  </span>
                  <div>
                    <em>{action.currentValue}</em>
                    <ArrowRight />
                    <b>{action.proposedValue}</b>
                  </div>
                </div>
              ))}
              <div className="policy-inline">
                <ShieldCheck />
                <span>
                  <strong>Policy boundary</strong>
                  <small>
                    These changes cannot execute until permissions and human
                    approval are verified.
                  </small>
                </span>
              </div>
              <Button
                disabled={submitted || submitProposals.isPending}
                loading={submitProposals.isPending}
                onClick={() => {
                  if (!callId) return;
                  submitProposals.mutate(callId, {
                    onSuccess: (approvals) => {
                      setSubmitted(true);
                      toast.success(`${approvals.length} CRM proposals submitted to Approval Center`);
                    },
                    onError: () => toast.error("Unable to submit CRM proposals"),
                  });
                }}
              >
                {submitted ? <Check /> : <ShieldCheck />}
                {submitted
                  ? "Submitted for approval"
                  : "Review proposed actions"}
              </Button>
            </Card>
          </div>
          <Card className="transcript-card">
            <div className="card-heading">
              <div>
                <h2>Call transcript</h2>
                <p>
                  Speaker-separated demo transcript · click a timestamp to jump
                </p>
              </div>
              <SearchInput
                value={transcriptQuery}
                onChange={setTranscriptQuery}
                placeholder="Search transcript…"
              />
            </div>
            <div className="transcript">
              {transcript.map((segment) => (
                <div key={segment.id}>
                  <button
                    onClick={() =>
                      toast.info(
                        `Jumped to ${segment.timestamp} in demo player`,
                      )
                    }
                  >
                    {segment.timestamp}
                  </button>
                  <Avatar name={segment.speaker} />
                  <div>
                    <span>
                      <strong>{segment.speaker}</strong>
                      <Badge
                        tone={segment.role === "AGENT" ? "purple" : "info"}
                      >
                        {segment.role}
                      </Badge>
                    </span>
                    <p>{segment.text}</p>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        void navigator.clipboard.writeText(segment.text);
                        toast.success("Transcript snippet copied");
                      }}
                    >
                      <Copy />
                      Copy snippet
                    </Button>
                  </div>
                </div>
              ))}
              {transcript.length === 0 && (
                <div className="transcript-empty">
                  <Search />
                  <p>No transcript segments match your search.</p>
                </div>
              )}
            </div>
          </Card>
        </div>
      )}
    </ResourceState>
  );
}
