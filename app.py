import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from uuid import UUID, uuid4

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from agent import inventory_lookup, policy_answer
from store import db, initialize


PERSONAS = {
    "ALICE": ("alice", "north", "employee"),
    "AVERY": ("avery", "north", "employee"),
    "REVIEWER": ("rita", "north", "reviewer"),
    "SOUTH_REVIEWER": ("sam", "south", "reviewer"),
}


def demo_mode():
    return not os.getenv("N8N_URL")


@asynccontextmanager
async def lifespan(_):
    if not demo_mode() and (
        not os.getenv("DATABASE_URL")
        or not os.getenv("WORKFLOW_TOKEN")
        or any(not os.getenv(f"TOKEN_{key}") for key in PERSONAS)
    ):
        raise RuntimeError("Configure PostgreSQL and distinct demo persona and workflow tokens")
    configured = [token for key in (*PERSONAS, "WORKFLOW")
                  if (token := os.getenv("WORKFLOW_TOKEN" if key == "WORKFLOW" else f"TOKEN_{key}"))]
    if len(set(configured)) != len(configured):
        raise RuntimeError("Tokens must be distinct")
    initialize()
    yield


app = FastAPI(title="Enterprise AI Agent Platform", lifespan=lifespan)


def identity(authorization: str = Header(default="")):
    for key, actor in PERSONAS.items():
        token = os.getenv(f"TOKEN_{key}", key.lower() + "-demo" if demo_mode() else "")
        if token and secrets.compare_digest(authorization.encode(), f"Bearer {token}".encode()):
            return actor
    raise HTTPException(401, "Invalid credentials")


class StrictInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Question(StrictInput):
    question: str = Field(min_length=3, max_length=500)


class Proposal(StrictInput):
    asset: str = Field(pattern=r"^DEVICE-[0-9]{3}$")
    issue: str = Field(min_length=8, max_length=500)


def audit(sql, request_id, actor, event):
    sql.execute(
        "INSERT INTO audit VALUES (?, ?, ?, ?, ?)",
        (str(uuid4()), request_id, actor, event, datetime.now(timezone.utc).isoformat()),
    )


def load(sql, request_id):
    row = sql.execute("SELECT * FROM requests WHERE id = ?", (request_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Request unavailable")
    return dict(row)


def visible(row, actor):
    name, tenant, role = actor
    if row["tenant"] != tenant or (row["owner"] != name and role != "reviewer"):
        raise HTTPException(404, "Request unavailable")


def reviewer(row, actor):
    visible(row, actor)
    if actor[2] != "reviewer" or row["owner"] == actor[0]:
        raise HTTPException(403, "Independent reviewer required")


@app.post("/ask")
def ask(data: Question, actor=Depends(identity)):
    try:
        return policy_answer(data.question, actor[1], actor[2])
    except Exception:
        return {"status": "escalate", "reason": "model_or_retrieval_failure"}


@app.post("/requests", status_code=201)
async def propose(data: Proposal, actor=Depends(identity)):
    try:
        authorized = await inventory_lookup(data.asset, actor[1], actor[0])
    except Exception:
        raise HTTPException(503, "Inventory unavailable")
    if not authorized:
        raise HTTPException(404, "Asset unavailable")
    request_id = str(uuid4())
    with db() as sql:
        sql.execute(
            "INSERT INTO requests (id, tenant, owner, asset, issue, status) VALUES (?, ?, ?, ?, ?, 'pending')",
            (request_id, actor[1], actor[0], data.asset, data.issue),
        )
        audit(sql, request_id, actor[0], "proposed")
        return load(sql, request_id)


@app.get("/requests/{request_id}")
def status(request_id: UUID, actor=Depends(identity)):
    key = str(request_id)
    with db() as sql:
        row = load(sql, key)
        visible(row, actor)
        events = sql.execute(
            "SELECT actor, event, occurred_at FROM audit WHERE request_id = ? ORDER BY occurred_at, id",
            (key,),
        ).fetchall()
        return {**row, "audit": [dict(event) for event in events]}


@app.post("/requests/{request_id}/decision/{decision}")
def decide(request_id: UUID, decision: str, actor=Depends(identity)):
    if decision not in ("approve", "reject"):
        raise HTTPException(422, "Use approve or reject")
    key = str(request_id)
    state = "approved" if decision == "approve" else "rejected"
    with db() as sql:
        reviewer(load(sql, key), actor)
        updated = sql.execute(
            "UPDATE requests SET status = ?, reviewer = ? WHERE id = ? AND status = 'pending'",
            (state, actor[0], key),
        )
        if updated.rowcount != 1:
            raise HTTPException(409, "Decision already recorded")
        audit(sql, key, actor[0], state)
        return load(sql, key)


def create_ticket(key):
    # The simulated service desk owns the unique receipt for this delivery key.
    with db() as sql:
        ticket = f"IT-{key}"
        updated = sql.execute(
            "UPDATE requests SET status = 'completed', ticket = ? WHERE id = ? AND status = 'approved'",
            (ticket, key),
        )
        if updated.rowcount == 1:
            audit(sql, key, "workflow", "ticket_created")
        row = load(sql, key)
        if row["status"] != "completed":
            raise HTTPException(409, "Request is not approved")
        return row


@app.post("/internal/tickets/{request_id}")
def workflow_callback(request_id: UUID, x_workflow_token: str = Header(default="")):
    token = os.getenv("WORKFLOW_TOKEN")
    if not token or not secrets.compare_digest(token.encode(), x_workflow_token.encode()):
        raise HTTPException(401, "Invalid workflow credentials")
    row = create_ticket(str(request_id))
    return {"ticket": row["ticket"]}


@app.post("/requests/{request_id}/dispatch")
def dispatch(request_id: UUID, simulate_lost_reply: bool = False, actor=Depends(identity)):
    key = str(request_id)
    if simulate_lost_reply and not demo_mode():
        raise HTTPException(422, "Failure injection requires local demo mode")
    with db() as sql:
        row = load(sql, key)
        reviewer(row, actor)
        if row["status"] == "completed":
            return row
        if row["status"] != "approved":
            raise HTTPException(409, "Request is not approved")
        audit(sql, key, actor[0], "dispatch_attempted")

    try:
        if demo_mode():
            create_ticket(key)
            if simulate_lost_reply:
                raise httpx.ReadTimeout("Simulated lost response after commit")
        else:
            response = httpx.post(
                os.environ["N8N_URL"],
                headers={"X-Workflow-Token": os.environ["WORKFLOW_TOKEN"]},
                json={"request_id": key},
                timeout=10,
            )
            response.raise_for_status()
    except httpx.HTTPError:
        with db() as sql:
            audit(sql, key, actor[0], "dispatch_outcome_unknown")
        raise HTTPException(503, "Check request status and retry dispatch if still approved")

    with db() as sql:
        row = load(sql, key)
        if row["status"] != "completed":
            audit(sql, key, actor[0], "dispatch_unconfirmed")
        else:
            return row
    raise HTTPException(503, "Ticket receipt unavailable. Retry dispatch with the same request ID")
