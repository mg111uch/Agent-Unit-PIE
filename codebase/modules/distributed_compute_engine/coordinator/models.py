"""Pydantic request/response contracts for the DCE coordinator (§9)."""
from __future__ import annotations

import json
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

NODE_ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"
PRIORITIES = ("low", "normal", "high")


def _clean_capabilities(values: list[str]) -> list[str]:
    cleaned: list[str] = []
    for value in values:
        text = str(value).strip()
        if not text or len(text) > 64:
            raise ValueError("capabilities must be non-empty strings of at most 64 chars")
        if text not in cleaned:
            cleaned.append(text)
    if len(cleaned) > 64:
        raise ValueError("too many capabilities")
    return cleaned


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    node_id: str = Field(..., min_length=1, max_length=128, pattern=NODE_ID_PATTERN)
    platform: str = Field(..., min_length=1, max_length=64)
    architecture: str = Field(..., min_length=1, max_length=64)
    cpu_cores: int = Field(..., ge=1, le=1024)
    ram_total_mb: int = Field(..., ge=1, le=10_000_000)
    ram_available_mb: int = Field(..., ge=0, le=10_000_000)
    capabilities: list[str] = Field(default_factory=list)

    @field_validator("capabilities")
    @classmethod
    def validate_capabilities(cls, value: list[str]) -> list[str]:
        return _clean_capabilities(value)


class HeartbeatRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    node_id: Optional[str] = Field(default=None, min_length=1, max_length=128,
                                  pattern=NODE_ID_PATTERN)
    ram_available_mb: int = Field(..., ge=0, le=10_000_000)
    cpu_load: Optional[float] = Field(default=None, ge=0, le=100_000)
    load_avg: Optional[list[float]] = Field(default=None, max_length=3)
    status: str = Field(default="online", min_length=1, max_length=64)

    @field_validator("load_avg")
    @classmethod
    def validate_load_avg(cls, value: Optional[list[float]]) -> Optional[list[float]]:
        if value is not None and any(float(v) < 0 for v in value):
            raise ValueError("load_avg values must be non-negative")
        return value

    @property
    def effective_cpu_load(self) -> Optional[float]:
        if self.cpu_load is not None:
            return float(self.cpu_load)
        if self.load_avg:
            return float(self.load_avg[0])
        return None


class JobSubmitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_type: Literal["prime_count"]
    params: dict[str, Any]
    priority: Literal["low", "normal", "high"] = "normal"
    required_capabilities: list[str] = Field(default_factory=list)
    required_memory_mb: int = Field(default=32, ge=0, le=1_000_000)
    timeout_seconds: int = Field(default=30, ge=1, le=3600)
    max_attempts: int = Field(default=3, ge=1, le=10)
    target_node_id: Optional[str] = Field(default=None, min_length=1, max_length=128,
                                          pattern=NODE_ID_PATTERN)

    @field_validator("required_capabilities")
    @classmethod
    def validate_capabilities(cls, value: list[str]) -> list[str]:
        return _clean_capabilities(value)

    @model_validator(mode="after")
    def validate_prime_count(self) -> "JobSubmitRequest":
        if set(self.params) != {"limit"}:
            raise ValueError("prime_count params must contain exactly 'limit'")
        limit = self.params["limit"]
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ValueError("prime_count limit must be an integer")
        if not 2 <= limit <= 1_000_000:
            raise ValueError("prime_count limit must be between 2 and 1,000,000")
        return self


class ResultRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lease_token: str = Field(..., min_length=1, max_length=512)
    status: Literal["completed", "failed"]
    result: Optional[dict[str, Any]] = None
    error_code: Optional[str] = Field(default=None, min_length=1, max_length=64)
    error_message: Optional[str] = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validate_shape(self) -> "ResultRequest":
        if self.status == "completed":
            if self.result is None:
                raise ValueError("completed result requires a result object")
        else:
            if not self.error_code:
                raise ValueError("failed result requires error_code")
        payload = self.result if self.status == "completed" else {"error_code": self.error_code,
                                                                   "error_message": self.error_message}
        try:
            encoded = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        except (TypeError, ValueError):
            raise ValueError("result must be JSON serializable") from None
        if len(encoded.encode("utf-8")) > 65_536:
            raise ValueError("result payload exceeds 64 KiB")
        return self


class NodeRegisterResponse(BaseModel):
    node_id: str
    status: Literal["registered"] = "registered"
    last_seen_at: Optional[str] = None


class HeartbeatResponse(BaseModel):
    node_id: str
    status: Literal["ok"] = "ok"
    last_seen_at: str


class JobSubmitResponse(BaseModel):
    job_id: str
    status: Literal["PENDING"] = "PENDING"


class ClaimedJob(BaseModel):
    job_id: str
    task_type: str
    params: dict[str, Any]
    timeout_seconds: int
    lease_token: str


class ClaimResponse(BaseModel):
    job: Optional[ClaimedJob] = None


class ResultResponse(BaseModel):
    job_id: str
    status: Literal["COMPLETED", "PENDING", "FAILED"]


class NodeView(BaseModel):
    node_id: str
    platform: str
    architecture: str
    cpu_cores: int
    ram_total_mb: int
    ram_available_mb: int
    cpu_load: Optional[float] = None
    capabilities: list[str]
    enabled: bool
    status: Literal["online", "stale", "disabled", "never_seen"]
    worker_status: str
    last_seen_at: Optional[str] = None
    created_at: str
    updated_at: str


class NodeListResponse(BaseModel):
    nodes: list[NodeView]
    count: int


class JobView(BaseModel):
    job_id: str
    task_type: str
    params: dict[str, Any]
    required_capabilities: list[str]
    required_memory_mb: int
    priority: Literal["low", "normal", "high"]
    target_node_id: Optional[str] = None
    status: Literal["PENDING", "LEASED", "COMPLETED", "FAILED"]
    attempts: int
    max_attempts: int
    assigned_node_id: Optional[str] = None
    lease_expires_at: Optional[str] = None
    timeout_seconds: int
    result: Optional[dict[str, Any]] = None
    last_error: Optional[dict[str, Any]] = None
    created_at: str
    updated_at: str
    completed_at: Optional[str] = None


class JobListResponse(BaseModel):
    jobs: list[JobView]
    limit: int
    offset: int
    total: int
