from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator


class FaultType(str, Enum):
    POD_KILL = "pod_kill"
    LATENCY = "latency"
    PACKET_LOSS = "packet_loss"
    CPU_PRESSURE = "cpu_pressure"
    DISK_PRESSURE = "disk_pressure"
    DNS_FAILURE = "dns_failure"
    CLOCK_SKEW = "clock_skew"
    GRAY_NODE = "gray_node"


class ExperimentState(str, Enum):
    PENDING = "pending"
    VALIDATING = "validating"
    ARMED = "armed"
    RUNNING = "running"
    ABORTING = "aborting"
    CLEANING = "cleaning"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    REJECTED = "rejected"
    FAILED_SAFE = "failed_safe"


class Comparison(str, Enum):
    LT = "lt"
    LTE = "lte"
    GT = "gt"
    GTE = "gte"


class HypothesisCheck(BaseModel):
    metric: str = Field(min_length=1)
    comparison: Comparison
    threshold: float
    query: str = Field(min_length=1)


class BlastRadius(BaseModel):
    maximum_user_percentage: float = Field(default=5, gt=0, le=5)
    measured_user_percentage: float = Field(ge=0, le=5)
    selector: dict[str, str] = Field(default_factory=dict)


class FaultSpec(BaseModel):
    type: FaultType
    duration_seconds: int = Field(ge=1, le=300)
    targets: list[str] = Field(min_length=1, max_length=20)
    parameters: dict[str, Any] = Field(default_factory=dict)


class AbortPolicy(BaseModel):
    slo_target: float = Field(default=0.999, gt=0, lt=1)
    burn_rate_threshold: float = Field(default=14.4, gt=0)
    error_rate_query: str = "sum(rate(http_requests_total{status=~\"5..\"}[30s])) / sum(rate(http_requests_total[30s]))"
    poll_interval_seconds: float = Field(default=1, ge=0.25, le=2)
    cleanup_timeout_seconds: int = Field(default=8, ge=1, le=8)


class ExperimentSpec(BaseModel):
    name: str = Field(min_length=1)
    hypothesis: list[HypothesisCheck] = Field(min_length=1)
    blast_radius: BlastRadius
    fault: FaultSpec
    abort: AbortPolicy = Field(default_factory=AbortPolicy)

    @model_validator(mode="after")
    def require_eligibility_selector(self):
        if self.blast_radius.selector.get("chaos.epochry.io/eligible") != "true":
            raise ValueError("targets must carry chaos.epochry.io/eligible=true")
        return self


class ExperimentRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    spec: ExperimentSpec
    state: ExperimentState = ExperimentState.PENDING
    reason: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    alarm_at: datetime | None = None
    cleaned_at: datetime | None = None
    events: list[dict[str, Any]] = Field(default_factory=list)

    def transition(self, state: ExperimentState, reason: str | None = None) -> None:
        self.state = state
        self.reason = reason
        self.updated_at = datetime.now(timezone.utc)
        self.events.append({"at": self.updated_at.isoformat(), "state": state, "reason": reason})

