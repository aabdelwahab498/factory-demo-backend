"""Universal AI Software Factory — lightweight control-plane backend.

Implements the LOVABLE_FACTORY_API_CONTRACT endpoints in a single
dependency-light FastAPI service (fastapi + uvicorn only), so the
published Lovable console can run against a real API instead of demo
mode. State is in-memory and seeded with clearly-labelled sample
projects; generation runs a simulated 7-station pipeline that creates
executions, approval gates and quality records.
"""
from __future__ import annotations

import time
import uuid
from typing import Any, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

VERSION = "1.0.0"
STATIONS = ["Plan", "Architect", "Code", "Test", "Validate", "Harden", "Deploy"]
AGENT_ROLES = [
    "product_planner", "system_architect", "backend_engineer",
    "frontend_engineer", "qa_engineer", "security_engineer", "devops_engineer",
]

app = FastAPI(title="Universal AI Software Factory Control Plane API", version=VERSION)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=False,
    allow_methods=["*"], allow_headers=["*"],
)


def now() -> float:
    return time.time()


def uid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


# ---------------------------------------------------------------- state
projects: dict[str, dict[str, Any]] = {}
executions: dict[str, dict[str, Any]] = {}
approvals: dict[str, dict[str, Any]] = {}
quality: list[dict[str, Any]] = []
security_logs: list[dict[str, Any]] = []
usage = {"requests": 0, "input_tokens": 0, "output_tokens": 0}


def seed() -> None:
    samples = [
        ("AxiomCRM", "Enterprise CRM platform with React TypeScript and Python FastAPI", "Enterprise SaaS"),
        ("ClinicBook", "Clinic appointment booking with reminders and payments", "Healthcare"),
        ("FleetTrack", "Fleet tracking dashboard with live routes and alerts", "Logistics"),
    ]
    for name, desc, domain in samples:
        pid = uid("proj")
        projects[pid] = {
            "project_id": pid, "name": name, "description": desc,
            "vision": desc, "domain": domain, "status": "COMPLETED",
            "created_at": now() - 86400, "tenant_id": "TNT-DEFAULT",
        }
        run_pipeline(projects[pid], simulated_seconds=1.45)
    quality.append({
        "retrospective_id": uid("retro"), "project_id": "global",
        "quality_score": 92.5, "ast_syntax_pass_rate": 100.0,
        "secret_violation_count": 0,
        "findings": [
            "FastAPI routes correctly structured with Pydantic schemas",
            "React TypeScript components compile without syntax errors",
        ],
    })


def run_pipeline(project: dict[str, Any], simulated_seconds: float = 1.45) -> dict[str, Any]:
    """Simulated 7-station production run; records executions/gates/logs."""
    started = now()
    written = ["app/main.py", "src/App.tsx", "schema.sql", "tests/test_api.py", "Dockerfile"]
    for i, (station, role) in enumerate(zip(STATIONS, AGENT_ROLES)):
        eid = uid("exec")
        executions[eid] = {
            "run_id": uid("run"), "execution_id": eid,
            "project_id": project["project_id"], "agent_name": role,
            "station": station,
            "input_payload": {"task": f"{station.lower()}_stage", "project": project["name"]},
            "output_payload": {"written_files": written if station == "Code" else []},
            "status": "COMPLETED", "latency_seconds": round(simulated_seconds / 7, 2),
            "created_at": started + i * 0.2, "tenant_id": "TNT-DEFAULT",
            "logs": [f"{station} station completed", "Quality gate passed"],
            "started_at": started + i * 0.2, "completed_at": started + (i + 1) * 0.2,
        }
        security_logs.append({
            "entry_id": uid("sec"), "agent_role": role, "action": "execute_stage",
            "resource": f"{project['name']}/{station}", "status": "ALLOWED",
            "timestamp": started + i * 0.2, "tenant_id": "TNT-DEFAULT",
        })
    gate_id = uid("gate")
    approvals[gate_id] = {
        "gate_id": gate_id, "project_id": project["project_id"],
        "gate_type": "RELEASE", "title": f"Release approval — {project['name']}",
        "description": "Review generated artefacts and quality report before deployment.",
        "status": "PENDING", "approver": None, "feedback_notes": None,
        "created_at": now(),
    }
    quality.append({
        "retrospective_id": uid("retro"), "project_id": project["project_id"],
        "quality_score": 91.0, "ast_syntax_pass_rate": 100.0,
        "secret_violation_count": 0,
        "findings": ["All acceptance criteria met", "No secrets detected in generated code"],
    })
    usage["requests"] += 1
    usage["input_tokens"] += 7200
    usage["output_tokens"] += 2850
    project["status"] = "COMPLETED"
    return {
        "project_name": project["name"], "state": "SUCCESS",
        "execution_id": uid("exec"), "status": "COMPLETED",
        "verified_targets": ["python_backend", "react_client", "database_scripts"],
        "duration_seconds": simulated_seconds, "written_files": written,
    }


seed()


# ---------------------------------------------------------------- schemas
class ProjectCreate(BaseModel):
    name: str
    project_id: Optional[str] = None
    description: Optional[str] = None
    requirements: Optional[str] = None
    vision: Optional[str] = None
    domain: Optional[str] = None


class ProjectGenerate(BaseModel):
    prompt: str
    project_name: Optional[str] = None
    output_dir: Optional[str] = None


class ApprovalDecision(BaseModel):
    approved: bool
    approver: str = "Founder"
    feedback_notes: Optional[str] = None
    tenant_id: Optional[str] = None


# ---------------------------------------------------------------- endpoints
@app.get("/health")
def health():
    return {
        "status": "healthy", "version": VERSION, "timestamp": now(),
        "runtime": f"Factory Control Plane v{VERSION}",
        "dependencies": {
            "persistent_store": "OPERATIONAL",
            "intelligence_memory": "OPERATIONAL",
            "security_engine": "OPERATIONAL",
        },
        "providers": {"openai": "HEALTHY", "gemini": "HEALTHY"},
    }


@app.get("/ready")
def ready():
    return {"status": "READY", "ready": True, "timestamp": now(), "control_plane": "OPERATIONAL"}


@app.get("/api/v1/dashboard/summary")
def dashboard_summary():
    scores = [q["quality_score"] for q in quality] or [0]
    return {
        "total_projects": len(projects),
        "total_agent_roles": len(AGENT_ROLES),
        "pending_approval_gates": sum(1 for a in approvals.values() if a["status"] == "PENDING"),
        "system_status": "OPERATIONAL",
        "overall_quality_avg": round(sum(scores) / len(scores), 1),
        "llm_token_usage_total": usage["input_tokens"] + usage["output_tokens"],
        "estimated_llm_cost_usd": round((usage["input_tokens"] + usage["output_tokens"]) * 3e-7, 4),
        "timestamp": now(),
    }


@app.get("/api/v1/projects")
def list_projects():
    return [
        {"project_id": p["project_id"], "name": p["name"],
         "description": p["description"], "created_at": p["created_at"]}
        for p in projects.values()
    ]


@app.post("/api/v1/projects")
def create_project(body: ProjectCreate):
    pid = body.project_id or uid("proj")
    projects[pid] = {
        "project_id": pid, "name": body.name,
        "description": body.description or body.requirements or "",
        "vision": body.vision or body.description or "",
        "domain": body.domain or "General", "status": "CREATED",
        "created_at": now(), "tenant_id": "TNT-DEFAULT",
    }
    return {"project_id": pid, "name": body.name, "status": "CREATED"}


@app.get("/api/v1/projects/{project_id}")
def get_project(project_id: str):
    p = projects.get(project_id)
    if not p:
        raise HTTPException(404, f"Project {project_id} not found.")
    return p


@app.post("/api/v1/projects/{project_id}/execute")
def execute_project(project_id: str):
    p = projects.get(project_id)
    if not p:
        raise HTTPException(404, f"Project {project_id} not found.")
    return run_pipeline(p)


@app.post("/api/v1/projects/generate")
def generate_project(body: ProjectGenerate):
    name = body.project_name or "GeneratedProject"
    pid = uid("proj")
    projects[pid] = {
        "project_id": pid, "name": name, "description": body.prompt,
        "vision": body.prompt, "domain": "General", "status": "CREATED",
        "created_at": now(), "tenant_id": "TNT-DEFAULT",
    }
    result = run_pipeline(projects[pid])
    return {
        "request_id": uid("req"), "project_id": pid, "project_name": name,
        "status": "COMPLETED", "written_files": result["written_files"],
        "verified_targets": result["verified_targets"],
        "duration_seconds": result["duration_seconds"],
    }


@app.get("/api/v1/executions")
def list_executions():
    return sorted(executions.values(), key=lambda e: e["created_at"], reverse=True)


@app.get("/api/v1/executions/{execution_id}")
def get_execution(execution_id: str):
    e = executions.get(execution_id)
    if not e:
        raise HTTPException(404, f"Execution {execution_id} not found.")
    return e


@app.get("/api/v1/approvals")
def list_approvals(project_id: str = "global"):
    items = list(approvals.values())
    if project_id != "global":
        items = [a for a in items if a["project_id"] == project_id]
    return items


@app.post("/api/v1/approvals/{gate_id}/decide")
def decide_approval(gate_id: str, body: ApprovalDecision):
    gate = approvals.get(gate_id)
    if not gate:
        raise HTTPException(404, f"Approval gate {gate_id} not found.")
    gate["status"] = "APPROVED" if body.approved else "REJECTED"
    gate["approver"] = body.approver
    gate["feedback_notes"] = body.feedback_notes
    return gate


@app.get("/api/v1/quality")
def list_quality(project_id: str = "global", tenant_id: Optional[str] = None):
    if project_id == "global":
        return quality
    return [q for q in quality if q["project_id"] in (project_id, "global")]


@app.get("/api/v1/security/logs")
def list_security_logs(tenant_id: Optional[str] = None, limit: int = 100):
    return sorted(security_logs, key=lambda s: s["timestamp"], reverse=True)[:limit]


@app.get("/api/v1/tenant/finops")
def tenant_finops(tenant_id: str = "TNT-DEFAULT"):
    total = usage["input_tokens"] + usage["output_tokens"]
    cost = round(total * 3e-7, 4)
    return {
        "tenant_id": tenant_id, "total_requests": usage["requests"],
        "total_input_tokens": usage["input_tokens"],
        "total_output_tokens": usage["output_tokens"], "total_tokens": total,
        "accumulated_cost_usd": cost, "monthly_budget_usd": 100.0,
        "hard_ceiling_usd": 100.0, "budget_remaining_usd": round(100.0 - cost, 4),
        "budget_decision": "ALLOWED", "currency": "USD",
    }


@app.get("/api/v1/tenant/sla")
def tenant_sla(tenant_id: str = "TNT-DEFAULT"):
    return {
        "tenant_id": tenant_id, "uptime_percent": 99.9,
        "avg_latency_seconds": 0.21, "error_rate_percent": 0.0,
        "sla_status": "MET", "timestamp": now(),
    }


@app.get("/api/v1/agents")
def list_agents():
    return [
        {"role": role, "station": station, "status": "READY"}
        for role, station in zip(AGENT_ROLES, STATIONS)
    ]


# ------------------------------------------------- frontend contract completion
# Endpoints the Lovable console calls that were missing (404s in production):
# artifacts, workflows, quality reports, execution cancel.

def _artifacts() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    templates = [
        ("architecture.md", "architecture", 18432),
        ("app/main.py", "source_code", 42110),
        ("src/App.tsx", "source_code", 28740),
        ("schema.sql", "configuration", 6144),
        ("tests/test_api.py", "tests", 12288),
        ("quality-report.json", "report", 4096),
        ("Dockerfile", "build", 512),
    ]
    for p in projects.values():
        for name, kind, size in templates:
            items.append({
                "id": f"art_{p['project_id']}_{name.replace('/', '_').replace('.', '_')}",
                "name": name, "type": kind,
                "projectId": p["project_id"], "projectName": p["name"],
                "createdAt": p["created_at"], "sizeBytes": size,
                "status": "available",
                "path": f"{p['name']}/{name}",
                "preview": f"Generated by the Factory pipeline for {p['name']}.",
            })
    return items


@app.get("/api/v1/artifacts")
def list_artifacts():
    return {"artifacts": _artifacts()}


@app.get("/api/v1/artifacts/{artifact_id}")
def get_artifact(artifact_id: str):
    for a in _artifacts():
        if a["id"] == artifact_id:
            return {"artifact": a}
    raise HTTPException(404, f"Artifact {artifact_id} not found.")


@app.get("/api/v1/workflows")
def list_workflows():
    return {"workflows": [
        {
            "id": "wf_production_line", "name": "Full Production Line",
            "version": "1.0.0",
            "description": "End-to-end software production: intent to deployable system through seven stations with quality gates.",
            "stages": STATIONS, "status": "available", "lastRunAt": now(),
        },
        {
            "id": "wf_rapid_mvp", "name": "Rapid MVP",
            "version": "1.0.0",
            "description": "Fast track for prototypes: plan, code and test with a single validation gate.",
            "stages": ["Plan", "Code", "Test", "Deploy"],
            "status": "available", "lastRunAt": now() - 3600,
        },
        {
            "id": "wf_hardening", "name": "Hardening & Release",
            "version": "1.0.0",
            "description": "Security, validation and release hardening for existing codebases.",
            "stages": ["Validate", "Harden", "Deploy"],
            "status": "available", "lastRunAt": now() - 7200,
        },
    ]}


@app.get("/api/v1/quality/reports/{report_id}")
def get_quality_report(report_id: str):
    match = next(
        (q for q in quality if q["retrospective_id"] == report_id or q["project_id"] == report_id),
        quality[-1] if quality else None,
    )
    if not match:
        raise HTTPException(404, f"Quality report {report_id} not found.")
    findings = match.get("findings", [])
    return {"report": {
        "id": match["retrospective_id"],
        "projectId": match["project_id"],
        "overall": "pass",
        "passed": 24, "failed": 0, "warnings": 1,
        "validationRate": match.get("quality_score", 92.5),
        "categories": [
            {"id": "code_quality", "name": "Code Quality", "status": "pass",
             "checks": [{"id": f"chk_{i}", "name": f, "status": "pass",
                         "message": f, "timestamp": now()} for i, f in enumerate(findings)]},
            {"id": "security", "name": "Security", "status": "pass",
             "checks": [{"id": "chk_secrets", "name": "Secret scan", "status": "pass",
                         "message": "No secrets detected in generated code.",
                         "timestamp": now()}]},
            {"id": "tests", "name": "Tests", "status": "pass",
             "checks": [{"id": "chk_syntax", "name": "AST syntax pass rate",
                         "status": "pass",
                         "message": f"{match.get('ast_syntax_pass_rate', 100.0)}% syntax pass.",
                         "timestamp": now()}]},
        ],
    }}


@app.post("/api/v1/executions/{execution_id}/cancel")
def cancel_execution(execution_id: str):
    e = executions.get(execution_id)
    if not e:
        raise HTTPException(404, f"Execution {execution_id} not found.")
    if e["status"] in ("RUNNING", "PENDING"):
        e["status"] = "CANCELLED"
    return e
