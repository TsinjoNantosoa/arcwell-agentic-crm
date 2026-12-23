import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  ArrowRight,
  Bot,
  Check,
  ChevronLeft,
  ChevronRight,
  Copy,
  Database,
  ExternalLink,
  FileText,
  RotateCcw,
  ShieldCheck,
  Wrench,
} from "lucide-react";
import { useState, type ReactNode } from "react";
import { toast } from "sonner";
import type { Approval, SourceCitation } from "../types";
import { Badge, Button, Card, Modal } from "./ui";

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="page-header">
      <div>
        {eyebrow && <span className="eyebrow">{eyebrow}</span>}
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {actions && <div className="page-actions">{actions}</div>}
    </header>
  );
}
export function KpiCard({
  label,
  value,
  change,
  icon,
  accent,
}: {
  label: string;
  value: string;
  change?: string;
  icon: ReactNode;
  accent?: string;
}) {
  const up = !change?.startsWith("-");
  return (
    <Card className="kpi-card">
      <div className="kpi-top">
        <span className="kpi-icon" style={{ color: accent }}>
          {icon}
        </span>
        {change && (
          <span className={up ? "trend-up" : "trend-down"}>
            {up ? <ArrowUp /> : <ArrowDown />}
            {change}
          </span>
        )}
      </div>
      <strong>{value}</strong>
      <span>{label}</span>
    </Card>
  );
}
export function Confidence({ value }: { value: number }) {
  return (
    <div className="confidence">
      <div>
        <span>AI confidence</span>
        <strong>{value}%</strong>
      </div>
      <div className="confidence-track">
        <i style={{ width: `${value}%` }} />
      </div>
      <small>Model estimate — human review recommended</small>
    </div>
  );
}
export function SourceCard({ source }: { source: SourceCitation }) {
  return (
    <button
      className="source-card"
      onClick={() => toast.info(`${source.document}, page ${source.page}`)}
    >
      <FileText size={17} />
      <span>
        <strong>{source.document}</strong>
        <small>
          Page {source.page} · “{source.excerpt}”
        </small>
      </span>
      <ExternalLink size={14} />
    </button>
  );
}
export function Pagination({
  page,
  total,
  onChange,
}: {
  page: number;
  total: number;
  onChange: (page: number) => void;
}) {
  return (
    <div className="pagination">
      <span>
        Page {page} of {total}
      </span>
      <div>
        <Button
          variant="outline"
          size="icon"
          disabled={page === 1}
          onClick={() => onChange(page - 1)}
        >
          <ChevronLeft />
        </Button>
        <Button
          variant="outline"
          size="icon"
          disabled={page === total}
          onClick={() => onChange(page + 1)}
        >
          <ChevronRight />
        </Button>
      </div>
    </div>
  );
}

export function ApprovalCard({
  approval,
  onResolve,
}: {
  approval: Approval;
  onResolve: (
    status: "APPROVED" | "REJECTED",
    reason?: string,
  ) => Promise<void> | void;
}) {
  const [confirm, setConfirm] = useState<"APPROVED" | "REJECTED" | null>(null);
  const [rejectionReason, setRejectionReason] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const reason = rejectionReason.trim();
  // The API requires a rejection reason of at least three characters.
  const reasonMissing = confirm === "REJECTED" && reason.length < 3;
  const complete = async () => {
    if (!confirm || reasonMissing) return;
    setSubmitting(true);
    try {
      await onResolve(confirm, confirm === "REJECTED" ? reason : undefined);
      toast.success(
        confirm === "APPROVED"
          ? "Action approved and audit event created"
          : "Action rejected",
      );
      setConfirm(null);
    } catch (error) {
      toast.error(
        error instanceof Error
          ? error.message
          : "The decision could not be saved.",
      );
    } finally {
      setSubmitting(false);
    }
  };
  return (
    <Card className="approval-card">
      <div className="approval-card-head">
        <div className="action-icon">
          <Database size={18} />
        </div>
        <div>
          <Badge
            tone={
              approval.status === "PENDING"
                ? "warning"
                : approval.status === "APPROVED"
                  ? "success"
                  : "danger"
            }
            dot
          >
            {approval.status}
          </Badge>
          <h3>{approval.actionType}</h3>
          <p>{approval.resource}</p>
        </div>
        <span className="muted">{approval.requestedAt}</span>
      </div>
      {approval.tool && (
        <div className="approval-technical-strip">
          <span>
            <Wrench />
            Tool <strong>{approval.tool}</strong>
          </span>
          <span>
            <Bot />
            Agent <strong>{approval.agent}</strong>
          </span>
          <Badge tone={approval.riskLevel === "HIGH" ? "danger" : "warning"}>
            Risk {approval.riskLevel}
          </Badge>
        </div>
      )}
      <div className="value-change">
        <div>
          <small>Current</small>
          <strong>{approval.currentValue}</strong>
        </div>
        <span>→</span>
        <div>
          <small>Proposed</small>
          <strong>{approval.proposedValue}</strong>
        </div>
      </div>
      <div className="reason">
        <span>AI rationale</span>
        <p>{approval.reason}</p>
      </div>
      {approval.evidence && (
        <div className="approval-evidence">
          <span>CRM Evidence</span>
          <div>
            {approval.evidence.map((item) => (
              <small key={item}>
                <Check />
                {item}
              </small>
            ))}
          </div>
        </div>
      )}
      {approval.policyChecks && (
        <details className="approval-policy">
          <summary>
            <span>
              <ShieldCheck />
              Policy checks
            </span>
            <Badge tone="warning">{approval.policyChecks.length} checks</Badge>
          </summary>
          <div>
            {approval.policyChecks.map((check) => (
              <p key={check.label} className={check.status.toLowerCase()}>
                {check.status === "PASSED" ? <Check /> : <AlertTriangle />}
                <span>
                  {check.label}
                  <small>{check.detail}</small>
                </span>
                <Badge tone={check.status === "PASSED" ? "success" : "warning"}>
                  {check.status}
                </Badge>
              </p>
            ))}
          </div>
        </details>
      )}
      {approval.toolArguments && (
        <details className="tool-arguments">
          <summary>
            Tool arguments <code>{approval.requestId}</code>
          </summary>
          <pre>{JSON.stringify(approval.toolArguments, null, 2)}</pre>
        </details>
      )}
      <div className="execution-flow">
        {[
          "AI Agent",
          "Tool Proposal",
          "Schema",
          "Permission",
          "Policy",
          "Human Approval",
          "CRM API",
          "Audit",
        ].map((step, index) => (
          <span
            className={
              index < 5
                ? "done"
                : index === 5 && approval.status === "PENDING"
                  ? "waiting"
                  : approval.status === "APPROVED"
                    ? "done"
                    : ""
            }
            key={step}
          >
            {step}
            {index < 7 && <ArrowRight />}
          </span>
        ))}
      </div>
      <div className="approval-meta">
        <span>Requested by {approval.requestedBy}</span>
        <span>{approval.confidence}% confidence</span>
      </div>
      {approval.status === "PENDING" && (
        <div className="approval-actions">
          <Button variant="outline" onClick={() => setConfirm("REJECTED")}>
            Reject
          </Button>
          <Button onClick={() => setConfirm("APPROVED")}>
            <Check />
            Approve & Execute
          </Button>
        </div>
      )}
      <Modal
        open={Boolean(confirm)}
        onOpenChange={(open) => !open && setConfirm(null)}
        title={
          confirm === "APPROVED"
            ? "Approve proposed change?"
            : "Reject proposed change?"
        }
        description="This decision will be recorded in the audit log."
        footer={
          <>
            <Button variant="ghost" onClick={() => setConfirm(null)}>
              Cancel
            </Button>
            <Button
              variant={confirm === "REJECTED" ? "danger" : "primary"}
              loading={submitting}
              disabled={reasonMissing}
              onClick={() => void complete()}
            >
              {confirm === "APPROVED" ? "Approve & Execute" : "Reject request"}
            </Button>
          </>
        }
      >
        <div className="confirmation-note">
          <AlertTriangle />
          <p>
            <strong>{approval.actionType}</strong>
            <br />
            {approval.currentValue} → {approval.proposedValue}
          </p>
        </div>
        {confirm === "REJECTED" && (
          <textarea
            className="textarea"
            placeholder="Reason for rejection (at least 3 characters)"
            value={rejectionReason}
            onChange={(event) => setRejectionReason(event.target.value)}
          />
        )}
      </Modal>
    </Card>
  );
}
export function CopyButton({ text }: { text: string }) {
  return (
    <Button
      variant="ghost"
      size="sm"
      onClick={async () => {
        await navigator.clipboard.writeText(text);
        toast.success("Copied to clipboard");
      }}
    >
      <Copy />
      Copy
    </Button>
  );
}
export function RetryButton({ onClick }: { onClick: () => void }) {
  return (
    <Button variant="outline" size="sm" onClick={onClick}>
      <RotateCcw />
      Retry
    </Button>
  );
}
