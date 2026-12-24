"""FastAPI routes for DCE Alpha 0.1 (§9)."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request

from coordinator.auth import (authenticate_node_token, parse_bearer_token,
                               verify_admin_token)
from coordinator.database import connect
from coordinator.models import (ClaimResponse, ClaimedJob, HeartbeatRequest,
                                HeartbeatResponse, JobListResponse,
                                JobSubmitRequest, JobSubmitResponse, JobView,
                                NodeListResponse, NodeRegisterResponse,
                                NodeView, RegisterRequest, ResultRequest,
                                ResultResponse)
from coordinator.services.jobs import (JobNotFoundError, LeaseError,
                                       ResultForbiddenError)
from coordinator.services.registry import NodeNotFoundError

router = APIRouter()
_UNAUTHORIZED = {"WWW-Authenticate": "Bearer"}


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status_code=401, detail=detail, headers=_UNAUTHORIZED)


def require_admin(request: Request,
                  authorization: Optional[str] = Header(default=None)) -> None:
    token = parse_bearer_token(authorization)
    if not verify_admin_token(token, request.app.state.config.admin_token):
        raise _unauthorized("Invalid or missing admin token")


def require_node(request: Request,
                 authorization: Optional[str] = Header(default=None)) -> str:
    token = parse_bearer_token(authorization)
    if not token:
        raise _unauthorized("Invalid or missing node token")
    con = connect(request.app.state.db_path)
    try:
        row = authenticate_node_token(con, token)
    finally:
        con.close()
    if row is None:
        raise _unauthorized("Invalid or disabled node token")
    return str(row["node_id"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "pie-dce-coordinator"}


@router.post("/v1/nodes/register", response_model=NodeRegisterResponse)
def register(payload: RegisterRequest, request: Request,
             auth_node_id: str = Depends(require_node)) -> NodeRegisterResponse:
    if payload.node_id != auth_node_id:
        raise _unauthorized("Node identity mismatch")
    try:
        node = request.app.state.registry.register_node(payload)
    except NodeNotFoundError:
        raise _unauthorized("Invalid or disabled node token") from None
    return NodeRegisterResponse(node_id=node["node_id"], status="registered",
                                last_seen_at=node["last_seen_at"])


@router.post("/v1/nodes/heartbeat", response_model=HeartbeatResponse)
def heartbeat(payload: HeartbeatRequest, request: Request,
              auth_node_id: str = Depends(require_node)) -> HeartbeatResponse:
    if payload.node_id is not None and payload.node_id != auth_node_id:
        raise _unauthorized("Node identity mismatch")
    try:
        node = request.app.state.registry.heartbeat(auth_node_id, payload)
    except NodeNotFoundError:
        raise _unauthorized("Invalid or disabled node token") from None
    return HeartbeatResponse(node_id=auth_node_id,
                             last_seen_at=node["last_seen_at"])


@router.post("/v1/jobs", response_model=JobSubmitResponse)
def submit_job(payload: JobSubmitRequest, request: Request,
               _: None = Depends(require_admin)) -> JobSubmitResponse:
    try:
        job = request.app.state.jobs.submit_job(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    return JobSubmitResponse(job_id=job["job_id"], status="PENDING")


@router.post("/v1/worker/jobs/claim", response_model=ClaimResponse)
def claim_job(request: Request,
              auth_node_id: str = Depends(require_node)) -> ClaimResponse:
    claimed = request.app.state.jobs.claim_job(auth_node_id)
    if claimed is None:
        return ClaimResponse(job=None)
    return ClaimResponse(job=ClaimedJob(**claimed))


@router.post("/v1/worker/jobs/{job_id}/result", response_model=ResultResponse)
def submit_result(job_id: str, payload: ResultRequest, request: Request,
                  auth_node_id: str = Depends(require_node)) -> ResultResponse:
    try:
        job = request.app.state.jobs.submit_result(auth_node_id, job_id, payload)
    except JobNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found") from None
    except ResultForbiddenError:
        raise HTTPException(status_code=403, detail="Job is leased to a different node") from None
    except LeaseError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    return ResultResponse(job_id=job["job_id"], status=job["status"])


@router.get("/v1/nodes", response_model=NodeListResponse)
def list_nodes(request: Request,
               _: None = Depends(require_admin)) -> NodeListResponse:
    nodes = [NodeView(**node) for node in request.app.state.registry.list_nodes()]
    return NodeListResponse(nodes=nodes, count=len(nodes))


@router.get("/v1/jobs/{job_id}", response_model=JobView)
def get_job(job_id: str, request: Request,
            _: None = Depends(require_admin)) -> JobView:
    job = request.app.state.jobs.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobView(**job)


@router.get("/v1/jobs", response_model=JobListResponse)
def list_jobs(request: Request,
              limit: int = Query(default=50, ge=1, le=200),
              offset: int = Query(default=0, ge=0),
              _: None = Depends(require_admin)) -> JobListResponse:
    jobs = [JobView(**job) for job in request.app.state.jobs.list_jobs(limit, offset)]
    total = request.app.state.jobs.count_jobs()
    return JobListResponse(jobs=jobs, limit=limit, offset=offset, total=total)
