from datetime import date, datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IdMixin, TimestampMixin, utcnow


class Organization(Base, IdMixin, TimestampMixin):
    __tablename__ = "organizations"
    name: Mapped[str] = mapped_column(String(160))
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")


class User(Base, IdMixin, TimestampMixin):
    __tablename__ = "users"
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    email: Mapped[str] = mapped_column(String(254), index=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(30), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (UniqueConstraint("organization_id", "email"),)


class RefreshToken(Base, IdMixin):
    __tablename__ = "refresh_tokens"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    replaced_by_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TenantMixin:
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id"), index=True)


class Account(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "accounts"
    name: Mapped[str] = mapped_column(String(200), index=True)
    industry: Mapped[str] = mapped_column(String(120))
    website: Mapped[str] = mapped_column(String(255))
    location: Mapped[str] = mapped_column(String(200))
    employees: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="Prospect")
    owner_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), index=True)
    pipeline_value: Mapped[float] = mapped_column(Float, default=0)
    score: Mapped[int] = mapped_column(Integer, default=0)
    last_activity: Mapped[str] = mapped_column(String(80), default="Never")
    description: Mapped[str] = mapped_column(Text, default="")
    owner: Mapped[User | None] = relationship()
    __table_args__ = (CheckConstraint("score >= 0 AND score <= 100", name="account_score_range"),)


class Contact(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "contacts"
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    job_title: Mapped[str] = mapped_column(String(160))
    email: Mapped[str] = mapped_column(String(254), index=True)
    phone: Mapped[str] = mapped_column(String(60))
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__ = (UniqueConstraint("organization_id", "email"),)


class Lead(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "leads"
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), index=True)
    phone: Mapped[str] = mapped_column(String(60))
    job_title: Mapped[str] = mapped_column(String(160))
    source: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(30), index=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    owner_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), index=True)
    last_activity: Mapped[str] = mapped_column(String(80), default="Never")
    location: Mapped[str] = mapped_column(String(200), default="")
    account: Mapped[Account] = relationship()
    owner: Mapped[User | None] = relationship()
    __table_args__ = (
        UniqueConstraint("organization_id", "email"),
        CheckConstraint("score >= 0 AND score <= 100", name="lead_score_range"),
        Index("ix_leads_org_status_owner", "organization_id", "status", "owner_id"),
    )


class Opportunity(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "opportunities"
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    stage: Mapped[str] = mapped_column(String(30), index=True)
    probability: Mapped[int] = mapped_column(Integer)
    expected_close: Mapped[date] = mapped_column(Date)
    owner_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), index=True)
    age: Mapped[int] = mapped_column(Integer, default=0)
    account: Mapped[Account] = relationship()
    owner: Mapped[User | None] = relationship()
    __table_args__ = (CheckConstraint("probability >= 0 AND probability <= 100", name="opportunity_probability_range"),)


class Activity(Base, IdMixin, TenantMixin):
    __tablename__ = "activities"
    account_id: Mapped[str | None] = mapped_column(ForeignKey("accounts.id"), index=True)
    lead_id: Mapped[str | None] = mapped_column(ForeignKey("leads.id"), index=True)
    opportunity_id: Mapped[str | None] = mapped_column(ForeignKey("opportunities.id"), index=True)
    type: Mapped[str] = mapped_column(String(30), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    metadata_json: Mapped[dict[str, object]] = mapped_column("metadata", JSON, default=dict)
    user: Mapped[User | None] = relationship()


class Task(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "tasks"
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    lead_id: Mapped[str | None] = mapped_column(ForeignKey("leads.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    priority: Mapped[str] = mapped_column(String(20))
    owner_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), index=True)
    due_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(30), index=True)
    category: Mapped[str] = mapped_column(String(80))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    account: Mapped[Account] = relationship()
    owner: Mapped[User | None] = relationship()


class AccountIntelligence(Base, IdMixin, TenantMixin):
    __tablename__ = "account_intelligence"
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    primary_contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"))
    summary: Mapped[str] = mapped_column(Text)
    main_interest: Mapped[str] = mapped_column(String(255))
    objections: Mapped[list[str]] = mapped_column(JSON, default=list)
    recommendation: Mapped[str] = mapped_column(Text)
    recommendation_reason: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float)
    email_subject: Mapped[str] = mapped_column(String(255))
    email_body: Mapped[str] = mapped_column(Text)
    evidence: Mapped[list[str]] = mapped_column(JSON, default=list)
    request_id: Mapped[str] = mapped_column(String(80), index=True)
    correlation_id: Mapped[str] = mapped_column(String(80), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AIRequest(Base, IdMixin, TenantMixin):
    __tablename__ = "ai_requests"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    request_id: Mapped[str] = mapped_column(String(80), index=True)
    correlation_id: Mapped[str] = mapped_column(String(80), index=True)
    feature: Mapped[str] = mapped_column(String(80))
    provider: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(30))
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost: Mapped[float] = mapped_column(Float, default=0)
    structured_output_valid: Mapped[bool] = mapped_column(Boolean, default=True)
    error_code: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ToolProposal(Base, IdMixin, TenantMixin):
    __tablename__ = "ai_tool_proposals"
    account_id: Mapped[str | None] = mapped_column(ForeignKey("accounts.id"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    resource_type: Mapped[str] = mapped_column(String(80), default="Lead")
    resource_id: Mapped[str] = mapped_column(String(64), index=True)
    request_id: Mapped[str] = mapped_column(String(80), index=True)
    correlation_id: Mapped[str] = mapped_column(String(80), index=True)
    agent: Mapped[str] = mapped_column(String(120))
    tool_name: Mapped[str] = mapped_column(String(120), index=True)
    arguments: Mapped[dict[str, object]] = mapped_column(JSON)
    risk_level: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float)
    policy_decision: Mapped[str] = mapped_column(String(30), default="PENDING", index=True)
    status: Mapped[str] = mapped_column(String(30), default="PROPOSED")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class ApprovalRequest(Base, IdMixin, TenantMixin):
    __tablename__ = "approval_requests"
    tool_proposal_id: Mapped[str | None] = mapped_column(ForeignKey("ai_tool_proposals.id"))
    resource_type: Mapped[str] = mapped_column(String(80))
    resource_id: Mapped[str] = mapped_column(String(64), index=True)
    resource_label: Mapped[str] = mapped_column(String(255))
    action_type: Mapped[str] = mapped_column(String(160))
    requested_by: Mapped[str] = mapped_column(String(160))
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    current_value: Mapped[str] = mapped_column(String(255))
    proposed_value: Mapped[str] = mapped_column(String(255))
    reason: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float)
    tool_name: Mapped[str] = mapped_column(String(120))
    tool_arguments: Mapped[dict[str, object]] = mapped_column(JSON)
    risk_level: Mapped[str] = mapped_column(String(20))
    policy_checks: Mapped[list[dict[str, object]]] = mapped_column(JSON)
    evidence: Mapped[list[str]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(30), default="PENDING", index=True)
    approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    request_id: Mapped[str] = mapped_column(String(80), index=True)
    correlation_id: Mapped[str] = mapped_column(String(80), index=True)
    execution_status: Mapped[str] = mapped_column(String(30), default="NOT_STARTED")
    execution_error: Mapped[str | None] = mapped_column(Text)


class AuditEvent(Base, IdMixin, TenantMixin):
    __tablename__ = "audit_events"
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    actor_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    actor_name: Mapped[str] = mapped_column(String(160))
    event: Mapped[str] = mapped_column(String(120), index=True)
    resource_type: Mapped[str] = mapped_column(String(80))
    resource_id: Mapped[str] = mapped_column(String(64))
    resource_label: Mapped[str] = mapped_column(String(255))
    action: Mapped[str] = mapped_column(String(200))
    before: Mapped[dict[str, object] | None] = mapped_column(JSON)
    after: Mapped[dict[str, object] | None] = mapped_column(JSON)
    request_id: Mapped[str] = mapped_column(String(80), index=True)
    correlation_id: Mapped[str] = mapped_column(String(80), index=True)
    status: Mapped[str] = mapped_column(String(30))
    metadata_json: Mapped[dict[str, object]] = mapped_column("metadata", JSON, default=dict)


class KnowledgeDocument(Base, IdMixin, TenantMixin):
    __tablename__ = "knowledge_documents"
    filename: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(120))
    size_bytes: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(30))
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    uploader_name: Mapped[str] = mapped_column(String(160))
    access_level: Mapped[str] = mapped_column(String(30), index=True)
    storage_path: Mapped[str] = mapped_column(String(500))
    checksum: Mapped[str] = mapped_column(String(64))
    content_text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)


class Integration(Base, IdMixin, TenantMixin):
    __tablename__ = "integrations"
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(40))
    environment: Mapped[str] = mapped_column(String(30))
    health: Mapped[str] = mapped_column(String(30))
    api_version: Mapped[str] = mapped_column(String(80))
    authentication: Mapped[str] = mapped_column(String(100))
    last_request: Mapped[str] = mapped_column(String(80))
    latency_ms: Mapped[int] = mapped_column(Integer)
    webhook_status: Mapped[str] = mapped_column(String(50))
    last_sync: Mapped[str] = mapped_column(String(80))
    permissions: Mapped[list[str]] = mapped_column(JSON)
    modules: Mapped[list[dict[str, object]]] = mapped_column(JSON, default=list)
    mappings: Mapped[list[dict[str, object]]] = mapped_column(JSON, default=list)
    access_policy: Mapped[list[dict[str, object]]] = mapped_column(JSON, default=list)
    __table_args__ = (UniqueConstraint("organization_id", "name"),)


class Automation(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "automations"
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    trigger: Mapped[str] = mapped_column(String(120), index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    version: Mapped[str] = mapped_column(String(30))
    owner_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    owner_name: Mapped[str] = mapped_column(String(160))
    steps: Mapped[list[str]] = mapped_column(JSON)
    executions: Mapped[int] = mapped_column(Integer, default=0)
    source: Mapped[str] = mapped_column(String(120))
    success_rate: Mapped[float] = mapped_column(Float, default=100)
    last_run: Mapped[str] = mapped_column(String(80))
    avg_duration: Mapped[str] = mapped_column(String(40))
    failures: Mapped[int] = mapped_column(Integer, default=0)


class AutomationRun(Base, IdMixin, TenantMixin):
    __tablename__ = "automation_runs"
    automation_id: Mapped[str] = mapped_column(ForeignKey("automations.id"), index=True)
    request_id: Mapped[str] = mapped_column(String(80), index=True)
    correlation_id: Mapped[str] = mapped_column(String(80), index=True)
    external_event_id: Mapped[str] = mapped_column(String(120), index=True)
    idempotency_key: Mapped[str] = mapped_column(String(200), unique=True)
    signature_status: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    trigger: Mapped[str] = mapped_column(String(120))
    error: Mapped[str | None] = mapped_column(Text)
    nodes: Mapped[list["AutomationNodeRun"]] = relationship(back_populates="run", cascade="all, delete-orphan", lazy="selectin")


class AutomationNodeRun(Base, IdMixin):
    __tablename__ = "automation_node_runs"
    automation_run_id: Mapped[str] = mapped_column(ForeignKey("automation_runs.id"), index=True)
    request_id: Mapped[str] = mapped_column(String(80), default="legacy", index=True)
    correlation_id: Mapped[str] = mapped_column(String(80), default="legacy", index=True)
    name: Mapped[str] = mapped_column(String(160))
    type: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30))
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    input: Mapped[dict[str, object]] = mapped_column(JSON, default=dict)
    output: Mapped[dict[str, object]] = mapped_column(JSON, default=dict)
    model: Mapped[str | None] = mapped_column(String(120))
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    estimated_cost: Mapped[float | None] = mapped_column(Float)
    confidence: Mapped[float | None] = mapped_column(Float)
    attempt: Mapped[int] = mapped_column(Integer, default=1)
    max_attempts: Mapped[int] = mapped_column(Integer, default=4)
    error: Mapped[str | None] = mapped_column(Text)
    run: Mapped[AutomationRun] = relationship(back_populates="nodes")


class Call(Base, IdMixin, TenantMixin):
    __tablename__ = "calls"
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"))
    sales_agent_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    duration_seconds: Mapped[int] = mapped_column(Integer)
    provider: Mapped[str] = mapped_column(String(40))
    sentiment: Mapped[str] = mapped_column(String(30))
    intent: Mapped[str] = mapped_column(String(20))
    disposition: Mapped[str] = mapped_column(String(120))
    follow_up_required: Mapped[bool] = mapped_column(Boolean)
    status: Mapped[str] = mapped_column(String(30))
    summary: Mapped[str] = mapped_column(Text)
    objections: Mapped[list[str]] = mapped_column(JSON)
    quality: Mapped[dict[str, int]] = mapped_column(JSON)
    confidence: Mapped[float] = mapped_column(Float)
    request_id: Mapped[str] = mapped_column(String(80), index=True)
    correlation_id: Mapped[str] = mapped_column(String(80), index=True)
    proposed_actions: Mapped[list[dict[str, str]]] = mapped_column(JSON)
    account: Mapped[Account] = relationship()
    contact: Mapped[Contact] = relationship()
    sales_agent: Mapped[User] = relationship()
    transcript: Mapped[list["CallTranscriptSegment"]] = relationship(back_populates="call", cascade="all, delete-orphan", lazy="selectin")


class CallTranscriptSegment(Base, IdMixin):
    __tablename__ = "call_transcript_segments"
    call_id: Mapped[str] = mapped_column(ForeignKey("calls.id"), index=True)
    start_seconds: Mapped[int] = mapped_column(Integer)
    speaker: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(Text)
    call: Mapped[Call] = relationship(back_populates="transcript")


class WebhookEvent(Base, IdMixin, TenantMixin):
    __tablename__ = "webhook_events"
    provider: Mapped[str] = mapped_column(String(40))
    external_event_id: Mapped[str] = mapped_column(String(120))
    event_type: Mapped[str] = mapped_column(String(120))
    idempotency_key: Mapped[str] = mapped_column(String(200), unique=True)
    signature_valid: Mapped[bool] = mapped_column(Boolean)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(30))
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)
    correlation_id: Mapped[str] = mapped_column(String(80), index=True)
    __table_args__ = (UniqueConstraint("organization_id", "provider", "external_event_id"),)


class OutboxEvent(Base, IdMixin, TenantMixin):
    __tablename__ = "outbox_events"
    event_type: Mapped[str] = mapped_column(String(120), index=True)
    aggregate_type: Mapped[str] = mapped_column(String(80))
    aggregate_id: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict[str, object]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(30), default="PENDING", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)


class LeadScoreSnapshot(Base, IdMixin, TenantMixin):
    __tablename__ = "lead_score_snapshots"
    lead_id: Mapped[str] = mapped_column(ForeignKey("leads.id"), index=True)
    previous_score: Mapped[int] = mapped_column(Integer)
    current_score: Mapped[int] = mapped_column(Integer)
    rule_score: Mapped[int] = mapped_column(Integer)
    engagement_score: Mapped[int] = mapped_column(Integer)
    semantic_score: Mapped[int] = mapped_column(Integer)
    factors: Mapped[list[dict[str, object]]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LeadScoreFactor(Base, IdMixin, TenantMixin):
    __tablename__ = "lead_score_factors"
    snapshot_id: Mapped[str] = mapped_column(ForeignKey("lead_score_snapshots.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(60))
    weight: Mapped[float] = mapped_column(Float)
    contribution: Mapped[int] = mapped_column(Integer)
    evidence: Mapped[str] = mapped_column(Text)


class Email(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "emails"
    account_id: Mapped[str | None] = mapped_column(ForeignKey("accounts.id"), index=True)
    lead_id: Mapped[str | None] = mapped_column(ForeignKey("leads.id"), index=True)
    provider_message_id: Mapped[str | None] = mapped_column(String(160), index=True)
    direction: Mapped[str] = mapped_column(String(20))
    sender: Mapped[str] = mapped_column(String(254))
    recipients: Mapped[list[str]] = mapped_column(JSON)
    subject: Mapped[str] = mapped_column(String(255))
    body_text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CallAnalysis(Base, IdMixin, TenantMixin):
    __tablename__ = "call_analyses"
    call_id: Mapped[str] = mapped_column(ForeignKey("calls.id"), index=True)
    provider: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(120))
    prompt_version: Mapped[str] = mapped_column(String(40), default="call-analysis-v1")
    summary: Mapped[str] = mapped_column(Text)
    sentiment: Mapped[str] = mapped_column(String(30))
    intent: Mapped[str] = mapped_column(String(30))
    objections: Mapped[list[str]] = mapped_column(JSON)
    follow_up_required: Mapped[bool] = mapped_column(Boolean)
    quality: Mapped[dict[str, int]] = mapped_column(JSON)
    recommended_action: Mapped[str] = mapped_column(Text)
    proposed_actions: Mapped[list[dict[str, str]]] = mapped_column(JSON)
    confidence: Mapped[float] = mapped_column(Float)
    request_id: Mapped[str] = mapped_column(String(80), index=True)
    correlation_id: Mapped[str] = mapped_column(String(80), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class KnowledgeChunk(Base, IdMixin, TenantMixin):
    __tablename__ = "knowledge_chunks"
    document_id: Mapped[str] = mapped_column(ForeignKey("knowledge_documents.id"), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    page: Mapped[int] = mapped_column(Integer)
    chunk_index: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    access_level: Mapped[str] = mapped_column(String(30), index=True)
    checksum: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    __table_args__ = (UniqueConstraint("document_id", "chunk_index"),)


class IntegrationModule(Base, IdMixin, TenantMixin):
    __tablename__ = "integration_modules"
    integration_id: Mapped[str] = mapped_column(ForeignKey("integrations.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    direction: Mapped[str] = mapped_column(String(30))
    __table_args__ = (UniqueConstraint("integration_id", "name"),)


class FieldMapping(Base, IdMixin, TenantMixin):
    __tablename__ = "field_mappings"
    integration_id: Mapped[str] = mapped_column(ForeignKey("integrations.id"), index=True)
    module: Mapped[str] = mapped_column(String(100))
    source_field: Mapped[str] = mapped_column(String(160))
    target_field: Mapped[str] = mapped_column(String(160))
    transform: Mapped[str | None] = mapped_column(String(200))
    required: Mapped[bool] = mapped_column(Boolean, default=False)


class DataAccessPolicy(Base, IdMixin, TenantMixin):
    __tablename__ = "data_access_policies"
    integration_id: Mapped[str | None] = mapped_column(ForeignKey("integrations.id"), index=True)
    role: Mapped[str] = mapped_column(String(30), index=True)
    resource: Mapped[str] = mapped_column(String(100))
    action: Mapped[str] = mapped_column(String(60))
    effect: Mapped[str] = mapped_column(String(20))
    conditions: Mapped[dict[str, object]] = mapped_column(JSON, default=dict)


class SyncRun(Base, IdMixin, TenantMixin):
    __tablename__ = "sync_runs"
    integration_id: Mapped[str] = mapped_column(ForeignKey("integrations.id"), index=True)
    direction: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30), index=True)
    records_read: Mapped[int] = mapped_column(Integer, default=0)
    records_written: Mapped[int] = mapped_column(Integer, default=0)
    records_created: Mapped[int] = mapped_column(Integer, default=0)
    records_updated: Mapped[int] = mapped_column(Integer, default=0)
    records_skipped: Mapped[int] = mapped_column(Integer, default=0)
    records_failed: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    request_id: Mapped[str] = mapped_column(String(80), index=True)
    correlation_id: Mapped[str] = mapped_column(String(80), index=True)
    error: Mapped[str | None] = mapped_column(Text)


class ExternalCRMMapping(Base, IdMixin, TimestampMixin, TenantMixin):
    __tablename__ = "external_crm_mappings"
    provider: Mapped[str] = mapped_column(String(50))
    resource_type: Mapped[str] = mapped_column(String(80))
    external_id: Mapped[str] = mapped_column(String(160))
    local_id: Mapped[str] = mapped_column(String(64), index=True)
    payload_checksum: Mapped[str] = mapped_column(String(64))
    __table_args__ = (UniqueConstraint("organization_id", "provider", "resource_type", "external_id"),)
