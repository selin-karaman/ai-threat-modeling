from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.requirement import Requirement
from app.schemas.security_test import SecurityTest
from app.schemas.system_model import SystemModel
from app.schemas.threat import NotApplicable, Stride, Threat


class AnalysisStatus(str, Enum):
    COMPLETED = "completed"
    NEEDS_INFO = "needs_info"
    OFF_TOPIC = "off_topic"
    FAILED = "failed"


class CoverageGap(BaseModel):
    component_id: str
    stride: Stride


class RejectedReference(BaseModel):
    source_id: str
    kind: Literal["cwe", "asvs"]
    value: str


TraceIssueKind = Literal[
    "broken_reference",
    "threat_without_requirement",
    "threat_without_test",
    "requirement_without_test",
]


class TraceIssue(BaseModel):
    kind: TraceIssueKind
    ref: str
    message: str


class Validation(BaseModel):
    coverage_gaps: list[CoverageGap] = Field(default_factory=list)
    not_applicable: list[NotApplicable] = Field(default_factory=list)
    rejected_references: list[RejectedReference] = Field(default_factory=list)
    trace_issues: list[TraceIssue] = Field(default_factory=list)


class RunStats(BaseModel):
    model: str
    duration_seconds: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    calls: int = 0
    retries: int = 0


class AnalysisResult(BaseModel):
    status: AnalysisStatus
    description: str
    questions: list[str] = Field(default_factory=list)
    message: str | None = None
    error: str | None = None
    failed_stage: str | None = None
    system: SystemModel | None = None
    threats: list[Threat] = Field(default_factory=list)
    requirements: list[Requirement] = Field(default_factory=list)
    tests: list[SecurityTest] = Field(default_factory=list)
    validation: Validation = Field(default_factory=Validation)
    summary: str = ""
    stats: RunStats


class Analysis(AnalysisResult):
    id: int
    title: str
    created_at: datetime


class AnalysisListItem(BaseModel):
    id: int
    title: str
    status: AnalysisStatus
    created_at: datetime


class AnalysisRequest(BaseModel):
    description: str = Field(min_length=5, max_length=8000)
