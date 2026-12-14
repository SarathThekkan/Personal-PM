"""ORM models (SRS Section 6). Layer rule: no business logic here."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base, CommonFields, utcnow


class Project(CommonFields, Base):
    __tablename__ = "projects"

    business_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    track: Mapped[str] = mapped_column(String(20), default="Personal")
    data_classification: Mapped[str] = mapped_column(String(40), default="Personal")
    name: Mapped[str] = mapped_column(String(200))
    goal: Mapped[str | None] = mapped_column(Text, default=None)
    definition_of_done: Mapped[str | None] = mapped_column(Text, default=None)
    category: Mapped[str | None] = mapped_column(String(80), default=None)
    priority: Mapped[str] = mapped_column(String(20), default="Medium")
    status: Mapped[str] = mapped_column(String(20), default="Idea", index=True)
    next_action: Mapped[str | None] = mapped_column(Text, default=None)
    start_date: Mapped[date | None] = mapped_column(Date, default=None)
    target_date: Mapped[date | None] = mapped_column(Date, default=None)
    manual_activity_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)

    settings: Mapped[ProjectSettings | None] = relationship(
        back_populates="project", uselist=False, cascade="all, delete-orphan"
    )


class ProjectSettings(CommonFields, Base):
    __tablename__ = "project_settings"
    __table_args__ = (UniqueConstraint("project_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    enabled_modules: Mapped[list[str]] = mapped_column(JSON, default=list)

    project: Mapped[Project] = relationship(back_populates="settings")


class ProjectNote(Base):
    """The sticky note on a project cockpit: one per project. Private: never exported."""

    __tablename__ = "project_notes"

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), primary_key=True)
    text: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AuditLog(Base):
    """Trace of changes to statuses, dates and other important fields (SRS 17.1 #3)."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), index=True)
    entity_type: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[int | None] = mapped_column(default=None)
    field: Mapped[str] = mapped_column(String(60))
    old_value: Mapped[str | None] = mapped_column(Text, default=None)
    new_value: Mapped[str | None] = mapped_column(Text, default=None)
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    changed_by: Mapped[str | None] = mapped_column(String(80), default=None)


class ProvenanceFields:
    """Set on records created from an AI update file (PAI-029)."""

    source_update_id: Mapped[str | None] = mapped_column(String(120), default=None, index=True)
    source_tool: Mapped[str | None] = mapped_column(String(80), default=None)
    source_model: Mapped[str | None] = mapped_column(String(80), default=None)

    @property
    def ai_generated(self) -> bool:
        return self.source_update_id is not None


class _ProjectRecord(CommonFields):
    """Base for per-project registers with a business ID unique within the project."""

    __abstract__ = True
    business_id: Mapped[str] = mapped_column(String(32))


class Action(_ProjectRecord, ProvenanceFields, Base):
    __tablename__ = "actions"
    __table_args__ = (UniqueConstraint("project_id", "business_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    board_status: Mapped[str] = mapped_column(String(20), default="Backlog")
    owner: Mapped[str | None] = mapped_column(String(80), default=None)
    due_date: Mapped[date | None] = mapped_column(Date, default=None)
    priority: Mapped[str | None] = mapped_column(String(20), default=None)
    closure_evidence: Mapped[str | None] = mapped_column(Text, default=None)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)


class Decision(_ProjectRecord, ProvenanceFields, Base):
    __tablename__ = "decisions"
    __table_args__ = (UniqueConstraint("project_id", "business_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    decision: Mapped[str] = mapped_column(Text)
    rationale: Mapped[str | None] = mapped_column(Text, default=None)
    ai_input: Mapped[bool] = mapped_column(default=False)
    decided_on: Mapped[date | None] = mapped_column(Date, default=None)


class LessonLearned(_ProjectRecord, ProvenanceFields, Base):
    __tablename__ = "lessons_learned"
    __table_args__ = (UniqueConstraint("project_id", "business_id"),)

    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), index=True)
    lesson: Mapped[str] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(80), default=None)
    recorded_on: Mapped[date | None] = mapped_column(Date, default=None)


class AITool(CommonFields, Base):
    """Tool register (PAI-005). Never holds keys, passwords or tokens (PAI-018)."""

    __tablename__ = "ai_tools"

    name: Mapped[str] = mapped_column(String(120), unique=True)
    vendor: Mapped[str | None] = mapped_column(String(120), default=None)
    tool_type: Mapped[str | None] = mapped_column(String(40), default=None)
    plan_tier: Mapped[str | None] = mapped_column(String(80), default=None)
    monthly_cost: Mapped[float | None] = mapped_column(default=None)
    renewal_date: Mapped[date | None] = mapped_column(Date, default=None)
    data_handling_notes: Mapped[str | None] = mapped_column(Text, default=None)


class ProjectAITool(CommonFields, Base):
    __tablename__ = "project_ai_tools"
    __table_args__ = (UniqueConstraint("project_id", "tool_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    tool_id: Mapped[int] = mapped_column(ForeignKey("ai_tools.id"))
    role: Mapped[str | None] = mapped_column(String(200), default=None)

    tool: Mapped[AITool] = relationship()


class AISession(_ProjectRecord, ProvenanceFields, Base):
    __tablename__ = "ai_sessions"
    __table_args__ = (UniqueConstraint("project_id", "business_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    tool_id: Mapped[int] = mapped_column(ForeignKey("ai_tools.id"))
    session_date: Mapped[date] = mapped_column(Date)
    model: Mapped[str | None] = mapped_column(String(80), default=None)
    objective: Mapped[str | None] = mapped_column(Text, default=None)
    outcome_summary: Mapped[str] = mapped_column(Text)
    duration_minutes: Mapped[int | None] = mapped_column(default=None)  # None = unknown
    duration_basis: Mapped[str] = mapped_column(String(20), default="unknown")
    follow_up: Mapped[str | None] = mapped_column(Text, default=None)
    conversation_ref: Mapped[str | None] = mapped_column(String(500), default=None)

    tool: Mapped[AITool] = relationship()


class ExternalLink(CommonFields, ProvenanceFields, Base):
    __tablename__ = "external_links"
    __table_args__ = (UniqueConstraint("project_id", "link_type", "target"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    link_type: Mapped[str] = mapped_column(String(30), default="other")
    target: Mapped[str] = mapped_column(String(1000))
    description: Mapped[str | None] = mapped_column(String(500), default=None)


class AIOutput(_ProjectRecord, ProvenanceFields, Base):
    __tablename__ = "ai_outputs"
    __table_args__ = (UniqueConstraint("project_id", "business_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    tool_id: Mapped[int | None] = mapped_column(ForeignKey("ai_tools.id"), default=None)
    title: Mapped[str] = mapped_column(String(300))
    output_type: Mapped[str] = mapped_column(String(20), default="other")
    location: Mapped[str | None] = mapped_column(String(1000), default=None)
    verification_status: Mapped[str] = mapped_column(String(20), default="Not reviewed")
    verification_note: Mapped[str | None] = mapped_column(Text, default=None)


class AIUpdateImport(CommonFields, Base):
    """One row per update file seen; update_id makes import idempotent (PAI-027)."""

    __tablename__ = "ai_update_imports"

    update_id: Mapped[str] = mapped_column(String(160), unique=True)
    file_name: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(20), default="Applied")
    project_ref: Mapped[str | None] = mapped_column(String(32), default=None)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), default=None)
    source_tool: Mapped[str | None] = mapped_column(String(80), default=None)
    source_model: Mapped[str | None] = mapped_column(String(80), default=None)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    error_report: Mapped[str | None] = mapped_column(Text, default=None)
    payload: Mapped[dict | None] = mapped_column(JSON, default=None)


class AIUpdateReviewItem(CommonFields, Base):
    __tablename__ = "ai_update_review_items"

    import_id: Mapped[int] = mapped_column(ForeignKey("ai_update_imports.id"), index=True)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), default=None)
    kind: Mapped[str] = mapped_column(String(30))
    summary: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict | None] = mapped_column(JSON, default=None)
    status: Mapped[str] = mapped_column(String(12), default="Pending")
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)


class AIUsageCost(CommonFields, ProvenanceFields, Base):
    """Usage-based AI cost (e.g. API) for a project in one month (PAI-015)."""

    __tablename__ = "ai_usage_costs"

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    tool_id: Mapped[int | None] = mapped_column(ForeignKey("ai_tools.id"), default=None)
    month: Mapped[str] = mapped_column(String(7), index=True)  # "YYYY-MM"
    amount: Mapped[float] = mapped_column()
    currency: Mapped[str | None] = mapped_column(String(8), default=None)
    note: Mapped[str | None] = mapped_column(String(300), default=None)


class SubscriptionAllocation(CommonFields, Base):
    """Share (percent) of a tool's monthly subscription charged to a project (OD-013)."""

    __tablename__ = "subscription_allocations"
    __table_args__ = (UniqueConstraint("tool_id", "project_id"),)

    tool_id: Mapped[int] = mapped_column(ForeignKey("ai_tools.id"))
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    share_percent: Mapped[float] = mapped_column()


class SpendBudget(CommonFields, Base):
    """Optional monthly AI spend budget; project_id NULL means the overall budget (PAI-016)."""

    __tablename__ = "spend_budgets"

    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), default=None)
    monthly_amount: Mapped[float] = mapped_column()


class PromptItem(CommonFields, Base):
    """Prompt and context library entry (PAI-010). One row per version; never holds secrets."""

    __tablename__ = "prompt_items"
    __table_args__ = (UniqueConstraint("name", "version"),)

    business_id: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    kind: Mapped[str] = mapped_column(String(30), default="prompt")
    version: Mapped[str] = mapped_column(String(20), default="1")
    body: Mapped[str] = mapped_column(Text)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    effectiveness_notes: Mapped[str | None] = mapped_column(Text, default=None)


class PromptProjectLink(CommonFields, Base):
    __tablename__ = "prompt_project_links"
    __table_args__ = (UniqueConstraint("prompt_id", "project_id"),)

    prompt_id: Mapped[int] = mapped_column(ForeignKey("prompt_items.id"))
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)


class Milestone(_ProjectRecord, ProvenanceFields, Base):
    """Lightweight milestone without a schedule baseline (PAI-012)."""

    __tablename__ = "milestones"
    __table_args__ = (UniqueConstraint("project_id", "business_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    name: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(20), default="Planned")
    start_date: Mapped[date | None] = mapped_column(Date, default=None)
    target_date: Mapped[date | None] = mapped_column(Date, default=None)
    achieved_on: Mapped[date | None] = mapped_column(Date, default=None)


class EngineeringDetails(CommonFields, Base):
    """Identity, contract and calendar settings of an Engineering project (PRJ-003/005)."""

    __tablename__ = "engineering_details"
    __table_args__ = (UniqueConstraint("project_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    project_code: Mapped[str | None] = mapped_column(String(10), unique=True, default=None)
    client: Mapped[str | None] = mapped_column(String(200), default=None)
    location: Mapped[str | None] = mapped_column(String(200), default=None)
    project_manager: Mapped[str | None] = mapped_column(String(200), default=None)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    currency: Mapped[str | None] = mapped_column(String(3), default=None)
    unit_system: Mapped[str] = mapped_column(String(10), default="metric")
    working_days: Mapped[list[int]] = mapped_column(JSON, default=list)  # 0 = Monday
    holidays: Mapped[list[str]] = mapped_column(JSON, default=list)  # ISO dates
    weights_approved_by: Mapped[str | None] = mapped_column(String(200), default=None)
    weights_approved_on: Mapped[date | None] = mapped_column(Date, default=None)


class ProjectPhase(CommonFields, Base):
    __tablename__ = "project_phases"
    __table_args__ = (UniqueConstraint("project_id", "name"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    sequence: Mapped[int] = mapped_column(default=0)


class ProjectDiscipline(CommonFields, Base):
    __tablename__ = "project_disciplines"
    __table_args__ = (UniqueConstraint("project_id", "code"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    code: Mapped[str] = mapped_column(String(6))
    name: Mapped[str] = mapped_column(String(100))
    sequence: Mapped[int] = mapped_column(default=0)


class WBSElement(CommonFields, Base):
    """Work breakdown structure element (WBS-001..003). The code is unique within a project,
    including archived elements, so old references stay traceable."""

    __tablename__ = "wbs_elements"
    __table_args__ = (UniqueConstraint("project_id", "code"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("wbs_elements.id"), default=None)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(300))
    owner: Mapped[str | None] = mapped_column(String(200), default=None)
    description: Mapped[str | None] = mapped_column(Text, default=None)

    parent: Mapped[WBSElement | None] = relationship(remote_side="WBSElement.id")


class Activity(_ProjectRecord, Base):
    """Schedule activity or milestone linked to a WBS element (SCH-001..006, SCH-009)."""

    __tablename__ = "activities"
    __table_args__ = (UniqueConstraint("project_id", "business_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    wbs_id: Mapped[int | None] = mapped_column(ForeignKey("wbs_elements.id"), default=None, index=True)
    name: Mapped[str] = mapped_column(String(300))
    is_milestone: Mapped[bool] = mapped_column(default=False)
    planned_start: Mapped[date | None] = mapped_column(Date, default=None)
    planned_finish: Mapped[date | None] = mapped_column(Date, default=None)
    duration_days: Mapped[int | None] = mapped_column(default=None)  # working days; None = unknown
    actual_start: Mapped[date | None] = mapped_column(Date, default=None)
    actual_finish: Mapped[date | None] = mapped_column(Date, default=None)
    progress: Mapped[float | None] = mapped_column(default=None)  # percent; None = unknown
    status: Mapped[str] = mapped_column(String(20), default="Not started")
    owner: Mapped[str | None] = mapped_column(String(200), default=None)
    priority: Mapped[str | None] = mapped_column(String(20), default=None)


class ActivityDependency(CommonFields, Base):
    """Predecessor/successor relationship with lag in working days (SCH-007, SCH-008)."""

    __tablename__ = "activity_dependencies"
    __table_args__ = (UniqueConstraint("predecessor_id", "successor_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    predecessor_id: Mapped[int] = mapped_column(ForeignKey("activities.id"), index=True)
    successor_id: Mapped[int] = mapped_column(ForeignKey("activities.id"), index=True)
    dep_type: Mapped[str] = mapped_column(String(2), default="FS")
    lag_days: Mapped[int] = mapped_column(default=0)  # working days; negative = lead


class ScheduleBaseline(CommonFields, Base):
    """Saved copy of the planned dates (SCH-010). Items never change; approving freezes it."""

    __tablename__ = "schedule_baselines"
    __table_args__ = (UniqueConstraint("project_id", "number"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    number: Mapped[int] = mapped_column()
    name: Mapped[str] = mapped_column(String(200))
    note: Mapped[str | None] = mapped_column(Text, default=None)
    approved_on: Mapped[date | None] = mapped_column(Date, default=None)
    approved_by: Mapped[str | None] = mapped_column(String(200), default=None)


class BaselineItem(CommonFields, Base):
    __tablename__ = "baseline_items"
    __table_args__ = (UniqueConstraint("baseline_id", "activity_id"),)

    baseline_id: Mapped[int] = mapped_column(ForeignKey("schedule_baselines.id"), index=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id"))
    activity_code: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String(300))
    planned_start: Mapped[date | None] = mapped_column(Date, default=None)
    planned_finish: Mapped[date | None] = mapped_column(Date, default=None)
    duration_days: Mapped[int | None] = mapped_column(default=None)


class Deliverable(_ProjectRecord, Base):
    """Engineering Deliverables Register entry (ENG-001..003, 005, 006, 009, 010).
    May exist before its document does; link the document once it is created."""

    __tablename__ = "deliverables"
    __table_args__ = (UniqueConstraint("project_id", "business_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id"), default=None,
                                                    unique=True)
    activity_id: Mapped[int | None] = mapped_column(ForeignKey("activities.id"), default=None)
    wbs_element_id: Mapped[int | None] = mapped_column(ForeignKey("wbs_elements.id"), default=None)
    title: Mapped[str] = mapped_column(String(300))
    discipline_code: Mapped[str | None] = mapped_column(String(6), default=None)
    doc_type: Mapped[str | None] = mapped_column(String(8), default=None)
    owner: Mapped[str | None] = mapped_column(String(200), default=None)
    planned_submission: Mapped[date | None] = mapped_column(Date, default=None)
    actual_submission: Mapped[date | None] = mapped_column(Date, default=None)
    internal_review: Mapped[str] = mapped_column(String(30), default="Not started")
    client_review: Mapped[str] = mapped_column(String(30), default="Not submitted")
    client_comments: Mapped[str | None] = mapped_column(Text, default=None)
    weight: Mapped[float | None] = mapped_column(default=None)  # relative effort; None = unknown


class Vendor(_ProjectRecord, Base):
    """Vendor register entry (PRC-001, PRC-009)."""

    __tablename__ = "vendors"
    __table_args__ = (UniqueConstraint("project_id", "business_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str | None] = mapped_column(String(100), default=None)
    contact_name: Mapped[str | None] = mapped_column(String(200), default=None)
    contact_email: Mapped[str | None] = mapped_column(String(200), default=None)
    contact_phone: Mapped[str | None] = mapped_column(String(60), default=None)
    status: Mapped[str] = mapped_column(String(20), default="Prospective")
    performance_notes: Mapped[str | None] = mapped_column(Text, default=None)
    rating: Mapped[int | None] = mapped_column(default=None)  # 1-5; None = not evaluated


class ProcurementPackage(_ProjectRecord, Base):
    """Procurement package (PRC-002, PRC-003, PRC-006, PRC-008)."""

    __tablename__ = "procurement_packages"
    __table_args__ = (UniqueConstraint("project_id", "business_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    scope: Mapped[str | None] = mapped_column(Text, default=None)
    owner: Mapped[str | None] = mapped_column(String(200), default=None)
    vendor_id: Mapped[int | None] = mapped_column(ForeignKey("vendors.id"), default=None)
    wbs_element_id: Mapped[int | None] = mapped_column(ForeignKey("wbs_elements.id"), default=None)
    activity_id: Mapped[int | None] = mapped_column(ForeignKey("activities.id"), default=None)
    stage: Mapped[str] = mapped_column(String(30), default="RFQ")
    required_delivery: Mapped[date | None] = mapped_column(Date, default=None)
    forecast_delivery: Mapped[date | None] = mapped_column(Date, default=None)
    actual_delivery: Mapped[date | None] = mapped_column(Date, default=None)


class PurchaseOrder(_ProjectRecord, Base):
    """Purchase order of a package (PRC-004). business_id is the PO number."""

    __tablename__ = "purchase_orders"
    __table_args__ = (UniqueConstraint("project_id", "business_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    package_id: Mapped[int] = mapped_column(ForeignKey("procurement_packages.id"), index=True)
    vendor_id: Mapped[int | None] = mapped_column(ForeignKey("vendors.id"), default=None)
    value: Mapped[float | None] = mapped_column(default=None)  # None = value not known
    currency: Mapped[str | None] = mapped_column(String(3), default=None)
    issue_date: Mapped[date | None] = mapped_column(Date, default=None)
    promised_delivery: Mapped[date | None] = mapped_column(Date, default=None)
    status: Mapped[str] = mapped_column(String(12), default="Draft")
    note: Mapped[str | None] = mapped_column(Text, default=None)


class VendorDocument(_ProjectRecord, Base):
    """Vendor document submission and review (PRC-005)."""

    __tablename__ = "vendor_documents"
    __table_args__ = (UniqueConstraint("project_id", "business_id"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    package_id: Mapped[int] = mapped_column(ForeignKey("procurement_packages.id"), index=True)
    document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id"), default=None)
    title: Mapped[str] = mapped_column(String(300))
    vendor_reference: Mapped[str | None] = mapped_column(String(100), default=None)
    required_date: Mapped[date | None] = mapped_column(Date, default=None)
    received_date: Mapped[date | None] = mapped_column(Date, default=None)
    status: Mapped[str] = mapped_column(String(30), default="Expected")
    reviewed_on: Mapped[date | None] = mapped_column(Date, default=None)
    review_comments: Mapped[str | None] = mapped_column(Text, default=None)


class PackageStageEntry(CommonFields, Base):
    """Append-only stage history of a package (PRC-003)."""

    __tablename__ = "package_stage_entries"

    package_id: Mapped[int] = mapped_column(ForeignKey("procurement_packages.id"), index=True)
    stage: Mapped[str] = mapped_column(String(30))
    entered_on: Mapped[date | None] = mapped_column(Date, default=None)  # None = date not recorded
    changed_by: Mapped[str | None] = mapped_column(String(200), default=None)
    note: Mapped[str | None] = mapped_column(Text, default=None)


class PackageDeliverable(CommonFields, Base):
    """Link between a package and an engineering deliverable (PRC-008)."""

    __tablename__ = "package_deliverables"
    __table_args__ = (UniqueConstraint("package_id", "deliverable_id"),)

    package_id: Mapped[int] = mapped_column(ForeignKey("procurement_packages.id"), index=True)
    deliverable_id: Mapped[int] = mapped_column(ForeignKey("deliverables.id"), index=True)


class Document(CommonFields, Base):
    """Controlled document (DOC-001..007). Revisions live in `DocumentRevision`."""

    __tablename__ = "documents"
    __table_args__ = (UniqueConstraint("project_id", "number"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    number: Mapped[str] = mapped_column(String(80))  # without revision, e.g. ACC01-EL-DRW-001
    title: Mapped[str] = mapped_column(String(300))
    doc_type: Mapped[str] = mapped_column(String(8))
    discipline_code: Mapped[str | None] = mapped_column(String(6), default=None)
    owner: Mapped[str | None] = mapped_column(String(200), default=None)
    wbs_element_id: Mapped[int | None] = mapped_column(ForeignKey("wbs_elements.id"), default=None)
    status: Mapped[str] = mapped_column(String(60), default="Draft")
    classification: Mapped[str | None] = mapped_column(String(40), default=None)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)

    revisions: Mapped[list[DocumentRevision]] = relationship(
        back_populates="document", order_by="DocumentRevision.sequence")


class DocumentRevision(CommonFields, Base):
    """One revision of a document. Append-only: a revision is never replaced (DOC-009)."""

    __tablename__ = "document_revisions"
    __table_args__ = (UniqueConstraint("document_id", "revision"),
                      UniqueConstraint("document_id", "sequence"))

    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"), index=True)
    revision: Mapped[str] = mapped_column(String(20))
    sequence: Mapped[int] = mapped_column(default=0)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    file_path: Mapped[str | None] = mapped_column(String(1000), default=None)
    prepared_by: Mapped[str | None] = mapped_column(String(200), default=None)
    checked_by: Mapped[str | None] = mapped_column(String(200), default=None)
    approved_by: Mapped[str | None] = mapped_column(String(200), default=None)
    issue_date: Mapped[date | None] = mapped_column(Date, default=None)
    transmittal_ref: Mapped[str | None] = mapped_column(String(100), default=None)
    issued_to: Mapped[str | None] = mapped_column(String(200), default=None)

    document: Mapped[Document] = relationship(back_populates="revisions")


class DocumentStage(CommonFields, Base):
    """Stage of a project's configurable document workflow (OD-004)."""

    __tablename__ = "document_stages"
    __table_args__ = (UniqueConstraint("project_id", "name"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    name: Mapped[str] = mapped_column(String(60))
    sequence: Mapped[int] = mapped_column(default=0)
    progress_weight: Mapped[float | None] = mapped_column(default=None)  # cumulative percent
    progress_excluded: Mapped[bool] = mapped_column(default=False)  # e.g. Cancelled
