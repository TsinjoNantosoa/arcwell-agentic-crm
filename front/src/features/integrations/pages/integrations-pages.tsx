import {
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  Database,
  Link2,
  Network,
  RefreshCcw,
  Server,
  ShieldCheck,
  Webhook,
  X,
  Zap,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { PageHeader } from "../../../components/shared";
import { Badge, Button, Card, PageLoader } from "../../../components/ui";
import { ResourceState } from "../../../components/resource-state";
import { TechnicalDetails } from "../../../components/technical-details";
import { useIntegration, useIntegrations, useSyncIntegration } from "../../../hooks/use-data";

const iconFor = (name: string) =>
  name === "SuiteCRM"
    ? Database
    : name === "Qdrant"
      ? Server
      : name === "n8n"
        ? Network
        : Zap;

export function IntegrationsPage() {
  const navigate = useNavigate();
  const { data = [], isLoading } = useIntegrations();
  if (isLoading) return <PageLoader />;
  return (
    <div className="page">
      <PageHeader
        eyebrow="EXTERNAL SYSTEMS"
        title="Integration Center"
        description="Understand exactly which systems Arcwell reads, what it may propose, and where human control applies."
        actions={
          <Badge tone="warning" dot>
            Demo mode · simulated connections
          </Badge>
        }
      />
      <Card className="integration-story">
        <div>
          <span>
            <Database />
          </span>
          <div>
            <small>EXISTING CRM</small>
            <strong>SuiteCRM</strong>
          </div>
        </div>
        <ArrowRight />
        <div>
          <span>
            <Webhook />
          </span>
          <div>
            <small>API + WEBHOOKS</small>
            <strong>Event ingestion</strong>
          </div>
        </div>
        <ArrowRight />
        <div className="active">
          <span>
            <Zap />
          </span>
          <div>
            <small>AŖCWELL AI LAYER</small>
            <strong>Reason · propose · control</strong>
          </div>
        </div>
        <ArrowRight />
        <div>
          <span>
            <ShieldCheck />
          </span>
          <div>
            <small>CONTROLLED OUTCOME</small>
            <strong>Approval + audit</strong>
          </div>
        </div>
      </Card>
      <div className="integrations-overview">
        {data.map((integration) => {
          const Icon = iconFor(integration.name);
          return (
            <Card
              className={`connection-card ${integration.id === "suitecrm" ? "primary" : ""}`}
              key={integration.id}
            >
              <header>
                <span>
                  <Icon />
                </span>
                <Badge
                  tone={
                    integration.status === "CONNECTED" ? "success" : "warning"
                  }
                  dot
                >
                  {integration.status}
                </Badge>
              </header>
              <h2>{integration.name}</h2>
              <p>{integration.category}</p>
              <div className="connection-health">
                <div>
                  <span>Environment</span>
                  <strong>{integration.environment}</strong>
                </div>
                <div>
                  <span>Health</span>
                  <strong>{integration.health}</strong>
                </div>
                <div>
                  <span>Last request</span>
                  <strong>{integration.lastRequest}</strong>
                </div>
                <div>
                  <span>Latency</span>
                  <strong>{integration.latencyMs} ms</strong>
                </div>
                <div>
                  <span>Webhooks</span>
                  <strong>{integration.webhookStatus}</strong>
                </div>
                <div>
                  <span>Last sync</span>
                  <strong>{integration.lastSync}</strong>
                </div>
              </div>
              <footer>
                {integration.id === "suitecrm" ? (
                  <Button onClick={() => navigate("/integrations/crm")}>
                    Open CRM integration
                    <ArrowRight />
                  </Button>
                ) : (
                  <Button
                    variant="outline"
                    onClick={() => navigate("/settings")}
                  >
                    View configuration
                  </Button>
                )}
                <TechnicalDetails
                  title="Telemetry"
                  details={{
                    integration_id: integration.id,
                    environment: "DEMO",
                    status: "SIMULATED",
                    authentication: "Configured · secret hidden",
                    latency_ms: integration.latencyMs,
                  }}
                />
              </footer>
            </Card>
          );
        })}
      </div>
    </div>
  );
}

export function CRMIntegrationPage() {
  const navigate = useNavigate();
  const query = useIntegration("suitecrm");
  const sync = useSyncIntegration();
  const crm = query.data;
  return (
    <ResourceState
      loading={query.isLoading}
      error={query.error}
      missing={!query.isLoading && !crm}
      resource="CRM integration"
      onRetry={() => void query.refetch()}
    >
      {crm && (
        <div className="page">
          <button
            className="back-link"
            onClick={() => navigate("/integrations")}
          >
            <ArrowLeft />
            Back to integrations
          </button>
          <PageHeader
            eyebrow="PRIMARY CRM · DEMO CONNECTION"
            title="SuiteCRM Integration"
            description="REST API V8 · OAuth 2.0 · Bidirectional proposal workflow"
            actions={
              <>
                <Badge tone={crm.status === "CONNECTED" ? "success" : "warning"}>{crm.status}</Badge>
                <Button
                  variant="outline"
                  disabled={sync.isPending}
                  onClick={() => sync.mutate(crm.id, { onSuccess: (run) => toast.success(`Sync ${run.status}: ${run.recordsCreated} created, ${run.recordsUpdated} updated, ${run.recordsFailed} failed`), onError: () => toast.error("Synchronization failed") })}
                >
                  <RefreshCcw />
                  {sync.isPending ? "Starting sync…" : "Run sync"}
                </Button>
              </>
            }
          />
          <Card className="crm-hero">
            <div>
              <span className="suite-logo">S</span>
              <div>
                <h2>SuiteCRM</h2>
                <p>Primary customer system of record</p>
              </div>
              <Badge tone="success" dot>
                Connected
              </Badge>
            </div>
            <div className="crm-health-grid">
              {[
                ["Environment", crm.environment],
                ["API", crm.apiVersion],
                ["Authentication", crm.authentication],
                ["Last sync", crm.lastSync],
                ["API latency", `${crm.latencyMs} ms`],
                ["Webhook status", crm.webhookStatus],
              ].map(([label, value]) => (
                <div key={label}>
                  <span>{label}</span>
                  <strong>{value}</strong>
                </div>
              ))}
            </div>
          </Card>
          <div className="crm-layout">
            <Card className="connected-modules">
              <div className="card-heading">
                <div>
                  <h2>Connected CRM modules</h2>
                  <p>Resources synchronized through the SuiteCRM adapter</p>
                </div>
                <Badge tone="success">7 active</Badge>
              </div>
              {crm.modules?.map((module) => (
                <div key={module.id}>
                  <CheckCircle2 />
                  <span>
                    <strong>{module.label}</strong>
                    <small>
                      {module.recordCount.toLocaleString()} demo records
                    </small>
                  </span>
                  <Badge>{module.direction}</Badge>
                </div>
              ))}
            </Card>
            <Card className="sync-health">
              <div className="card-heading">
                <div>
                  <h2>Synchronization health</h2>
                  <p>Last 24 hours</p>
                </div>
                <Badge tone="success" dot>
                  Healthy
                </Badge>
              </div>
              {[
                ["Last sync", "38 sec ago"],
                ["Records synchronized today", "1,283"],
                ["Failed sync events", "2"],
                ["Webhook delivery success", "99.8%"],
                ["Average latency", "126 ms"],
              ].map(([label, value]) => (
                <div key={label}>
                  <span>{label}</span>
                  <strong>{value}</strong>
                </div>
              ))}
              <Button
                variant="outline"
                onClick={() => navigate("/automations")}
              >
                View event processing
                <ArrowRight />
              </Button>
            </Card>
          </div>
          <section>
            <div className="section-heading">
              <div>
                <span className="eyebrow">POLICY BOUNDARY</span>
                <h2>AI Data Access</h2>
                <p>
                  Arcwell can reason and propose. It cannot bypass validation,
                  permissions, or human approval.
                </p>
              </div>
              <Button
                variant="outline"
                onClick={() => navigate("/integrations/crm/mapping")}
              >
                View field mapping
                <ArrowRight />
              </Button>
            </div>
            <div className="access-policy-grid">
              {crm.accessPolicy?.map((policy) => (
                <Card
                  className={`policy-card policy-${policy.category.toLowerCase()}`}
                  key={policy.category}
                >
                  <header>
                    <span>
                      {policy.category === "READ" ? (
                        <Check />
                      ) : policy.category === "CONTROLLED_WRITE" ? (
                        <Link2 />
                      ) : policy.category === "REQUIRES_APPROVAL" ? (
                        <ShieldCheck />
                      ) : (
                        <X />
                      )}
                    </span>
                    <h3>{policy.category.replaceAll("_", " ")}</h3>
                  </header>
                  {policy.actions.map((action) => (
                    <div key={action}>
                      {policy.category === "FORBIDDEN" ? (
                        <X />
                      ) : policy.category === "REQUIRES_APPROVAL" ? (
                        <ShieldCheck />
                      ) : (
                        <Check />
                      )}
                      {action}
                    </div>
                  ))}
                </Card>
              ))}
            </div>
          </section>
        </div>
      )}
    </ResourceState>
  );
}

export function CRMMappingPage() {
  const navigate = useNavigate();
  const { data: crm, isLoading, error, refetch } = useIntegration("suitecrm");
  return (
    <ResourceState
      loading={isLoading}
      error={error}
      missing={!isLoading && !crm}
      resource="CRM mapping"
      onRetry={() => void refetch()}
    >
      {crm && (
        <div className="page">
          <button
            className="back-link"
            onClick={() => navigate("/integrations/crm")}
          >
            <ArrowLeft />
            Back to SuiteCRM
          </button>
          <PageHeader
            title="CRM Field Mapping"
            description="Versioned contract between SuiteCRM REST API V8 and Arcwell's normalized domain model."
            actions={<Badge tone="warning">Demo mapping · v2.4</Badge>}
          />
          <Card className="mapping-flow">
            <div>
              <Database />
              <span>
                <strong>SuiteCRM</strong>
                <small>System of record</small>
              </span>
            </div>
            <ArrowRight />
            <div>
              <Network />
              <span>
                <strong>Arcwell Adapter</strong>
                <small>Validate + normalize</small>
              </span>
            </div>
            <ArrowRight />
            <div>
              <Zap />
              <span>
                <strong>Arcwell Domain</strong>
                <small>Agent-ready context</small>
              </span>
            </div>
          </Card>
          <Card className="table-card">
            <div className="data-table-wrap">
              <table className="data-table mapping-table">
                <thead>
                  <tr>
                    <th>SuiteCRM field</th>
                    <th>Direction</th>
                    <th>Arcwell field</th>
                    <th>Transformation</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {crm.mappings?.map((mapping) => (
                    <tr key={mapping.id}>
                      <td>
                        <code>{mapping.sourceField}</code>
                      </td>
                      <td>
                        <Badge
                          tone={
                            mapping.direction === "BIDIRECTIONAL"
                              ? "purple"
                              : "info"
                          }
                        >
                          {mapping.direction.replaceAll("_", " → ")}
                        </Badge>
                      </td>
                      <td>
                        <code>{mapping.targetField}</code>
                      </td>
                      <td>{mapping.transformed ? "Normalized" : "Direct"}</td>
                      <td>
                        <Badge tone="success" dot>
                          {mapping.status}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
          <Card className="mapping-note">
            <ShieldCheck />
            <div>
              <strong>
                Writes remain proposals until policy evaluation completes
              </strong>
              <p>
                A bidirectional field mapping does not authorize the browser or
                AI agent to update SuiteCRM directly.
              </p>
            </div>
          </Card>
        </div>
      )}
    </ResourceState>
  );
}
