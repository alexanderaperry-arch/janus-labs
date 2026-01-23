"""
API Submit Router - Receives submissions from CLI.

SECURITY: This router holds the Supabase service key and validates
all submissions before inserting. Rate limits enforced server-side.

Codex validation fixes applied:
- HMAC secret raises in production if missing
- Proxy IP handling via X-Forwarded-For
- HTTP timeouts on all Supabase calls
- Replay protection via timestamp validation
- JSONB behaviors passed directly (no json.dumps)
"""

import hashlib
import hmac
import json
import os
from datetime import datetime, timezone, timedelta
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
import httpx

router = APIRouter(prefix="/api", tags=["submit"])

# Server-side secrets (NOT exposed to CLI)
SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")

# SECURITY FIX (Codex): HMAC secret MUST be set in production
HMAC_SECRET = os.environ.get("JANUS_HMAC_SECRET")
if not HMAC_SECRET:
    if os.environ.get("RAILWAY_ENVIRONMENT") == "production":
        raise RuntimeError("JANUS_HMAC_SECRET must be set in production")
    HMAC_SECRET = "default-dev-secret"  # Only for local dev

# HTTP timeout for Supabase calls (Codex fix)
SUPABASE_TIMEOUT = 30.0

# Replay protection: max age of client_timestamp (Codex fix)
MAX_TIMESTAMP_AGE = timedelta(minutes=5)

# Rate limiting (in-memory for MVP)
# TODO: Use Redis for production horizontal scaling (see BACKLOG.md)
rate_limits = {}  # {"handle:2026-01-08": count, "ip:1.2.3.4:2026-01-08": count}
DAILY_LIMIT_HANDLE = 10
DAILY_LIMIT_IP = 50


class BehaviorItem(BaseModel):
    """Single behavior score entry."""
    code: str = Field(..., pattern=r'^[A-Z]-\d+\.\d+$')
    score: float = Field(..., ge=0, le=100)
    grade: str = Field(..., pattern=r'^[SABCDF]$')


class ExecutionContext(BaseModel):
    """Execution context from JL-162 - how the benchmark was run."""
    interface: str = Field(default="terminal", max_length=20)
    ide: Optional[str] = Field(default=None, max_length=20)
    detected: bool = Field(default=True)


class SubmissionPayload(BaseModel):
    """Validated submission payload from CLI."""
    score: float = Field(..., ge=0, le=100)
    grade: str = Field(..., pattern=r'^[SABCDF]$')
    agent: str = Field(..., min_length=1, max_length=50)
    model: str = Field(..., min_length=1, max_length=50)
    suite: str = Field(..., min_length=1, max_length=50)
    suite_version: str = Field(default="1.0", max_length=20)
    cli_version: str = Field(..., max_length=20)
    config_hash: str = Field(..., min_length=8, max_length=12)
    config_sources: List[str]
    config_badge: str = Field(default="default", max_length=10)
    behaviors: List[BehaviorItem] = Field(..., min_length=1)
    client_timestamp: str
    signature: str = Field(..., min_length=64, max_length=64)
    github_handle: Optional[str] = Field(default=None, max_length=50)
    config_snippet: Optional[str] = Field(default=None, max_length=10000)
    workspace_hash: Optional[str] = Field(default=None, max_length=20)
    execution_context: Optional[ExecutionContext] = None

    @field_validator('behaviors')
    @classmethod
    def validate_behaviors(cls, v):
        """Ensure behaviors array is valid and not empty."""
        if not v:
            raise ValueError("behaviors must contain at least one item")
        return v

    @field_validator('client_timestamp')
    @classmethod
    def validate_timestamp(cls, v):
        """Validate client_timestamp is valid ISO format and not too old."""
        try:
            ts = datetime.fromisoformat(v.replace('Z', '+00:00'))
            age = datetime.now(timezone.utc) - ts
            if age > MAX_TIMESTAMP_AGE:
                raise ValueError(f"Timestamp too old: {age.total_seconds():.0f}s > {MAX_TIMESTAMP_AGE.total_seconds():.0f}s")
            if age < timedelta(seconds=-60):  # Allow 1 min clock skew
                raise ValueError("Timestamp is in the future")
            return v
        except ValueError as e:
            if "Timestamp" in str(e):
                raise
            raise ValueError(f"Invalid ISO timestamp format: {v}")


def verify_signature(payload: dict, signature: str) -> bool:
    """Verify HMAC-SHA256 signature matches payload."""
    # Remove signature from payload for verification
    check_payload = {k: v for k, v in payload.items() if k != 'signature'}
    canonical = json.dumps(check_payload, sort_keys=True, separators=(',', ':'))
    expected = hmac.new(
        HMAC_SECRET.encode(),
        canonical.encode(),
        hashlib.sha256
    ).hexdigest()[:64]
    return hmac.compare_digest(signature, expected)


def check_rate_limit(handle: Optional[str], ip: str) -> bool:
    """Check if submission is within rate limits."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # Check handle limit (if provided)
    if handle:
        key = f"handle:{handle}:{today}"
        if rate_limits.get(key, 0) >= DAILY_LIMIT_HANDLE:
            return False

    # Check IP limit
    ip_key = f"ip:{ip}:{today}"
    if rate_limits.get(ip_key, 0) >= DAILY_LIMIT_IP:
        return False

    return True


def increment_rate_limit(handle: Optional[str], ip: str):
    """Increment rate limit counters."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    if handle:
        key = f"handle:{handle}:{today}"
        rate_limits[key] = rate_limits.get(key, 0) + 1

    ip_key = f"ip:{ip}:{today}"
    rate_limits[ip_key] = rate_limits.get(ip_key, 0) + 1


@router.post("/submit", status_code=201)
async def submit_result(payload: SubmissionPayload, request: Request):
    """
    Receive submission from CLI, validate, and insert to Supabase.

    Returns submission ID, percentile, and share URL.
    """
    # FIX (Codex): Handle Railway proxy - X-Forwarded-For contains real client IP
    forwarded = request.headers.get("X-Forwarded-For", "")
    client_ip = forwarded.split(",")[0].strip() if forwarded else (
        request.client.host if request.client else "unknown"
    )

    # 1. Verify HMAC signature against raw payload dict (not Pydantic model_dump)
    # This ensures client and server serialize identically
    raw_body = await request.body()
    raw_payload = json.loads(raw_body)
    if not verify_signature(raw_payload, payload.signature):
        raise HTTPException(status_code=400, detail="Invalid signature")

    # 2. Check rate limits
    if not check_rate_limit(payload.github_handle, client_ip):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    # 3. Prepare insert payload (include signature - required by DB schema)
    # FIX (Codex): behaviors is already a list of dicts - httpx serializes to JSON
    # Supabase accepts native JSON for JSONB columns, no json.dumps needed!
    insert_data = payload.model_dump()
    # Convert behavior objects to dicts for JSONB storage
    insert_data['behaviors'] = [b.model_dump() if hasattr(b, 'model_dump') else b for b in insert_data['behaviors']]

    # 4. Insert to Supabase using service key
    # FIX (Codex): Add timeout to prevent hanging requests
    async with httpx.AsyncClient(timeout=SUPABASE_TIMEOUT) as client:
        response = await client.post(
            f"{SUPABASE_URL}/rest/v1/submissions",
            json=insert_data,
            headers={
                "apikey": SUPABASE_SERVICE_KEY,
                "Authorization": f"Bearer {SUPABASE_SERVICE_KEY}",
                "Content-Type": "application/json",
                "Prefer": "return=representation"
            }
        )

        if response.status_code != 201:
            raise HTTPException(status_code=500, detail="Database insert failed")

        result = response.json()
        submission_id = result[0]["id"] if result else None

    # 5. Get percentile from view
    percentile = None
    rank = None
    if submission_id:
        async with httpx.AsyncClient(timeout=SUPABASE_TIMEOUT) as client:
            response = await client.get(
                f"{SUPABASE_URL}/rest/v1/leaderboard_view",
                params={"id": f"eq.{submission_id}", "select": "percentile,rank"},
                headers={
                    "apikey": SUPABASE_SERVICE_KEY,
                    "Authorization": f"Bearer {SUPABASE_SERVICE_KEY}",
                }
            )
            if response.status_code == 200 and response.json():
                data = response.json()[0]
                # FIX (Codex): CUME_DIST gives direct percentage (no inversion needed)
                percentile = round(data["percentile"] * 100, 1)
                rank = data["rank"]

    # 6. Increment rate limit counters
    increment_rate_limit(payload.github_handle, client_ip)

    # 7. Return result
    short_id = submission_id[:8] if submission_id else None
    share_url = f"https://janus-labs.dev/r/{short_id}" if short_id else None
    return {
        "submission_id": submission_id,
        "share_url": share_url,
        "percentile": percentile,
        "rank": rank
    }
