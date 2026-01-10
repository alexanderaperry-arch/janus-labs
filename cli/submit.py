#!/usr/bin/env python3
"""
CLI Submit Command - Posts benchmark results to FastAPI backend.

SECURITY: CLI does NOT have Supabase credentials. It POSTs to the
FastAPI backend which handles validation, rate limiting, and DB insert.

Usage:
    python -m cli submit result.json
    python -m cli submit result.json --dry-run
    python -m cli submit result.json --github myhandle
"""

import hashlib
import hmac
import json
import os
import sys
from datetime import datetime, timezone
from typing import Optional

import httpx

# Backend URL (no Supabase credentials needed!)
API_URL = os.environ.get("JANUS_LABS_API", "https://fulfilling-courtesy-production-9c2c.up.railway.app")
HMAC_SECRET = os.environ.get("JANUS_HMAC_SECRET", "default-dev-secret")


def generate_signature(payload: dict) -> str:
    """Generate HMAC-SHA256 signature for payload."""
    # Canonical JSON (sorted keys, no spaces)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    sig = hmac.new(
        HMAC_SECRET.encode(), canonical.encode(), hashlib.sha256
    ).hexdigest()[:64]
    return sig


def submit_result(
    result_file: str, github_handle: Optional[str] = None, dry_run: bool = False
) -> dict:
    """Submit benchmark result to FastAPI backend."""

    with open(result_file) as f:
        result = json.load(f)

    # Build submission payload
    payload = {
        "score": result["headline_score"],
        "grade": result["grade"],
        "agent": result.get("agent", "claude-code"),
        "model": result.get("model", "opus-4.5"),
        "suite": result["suite_id"],
        "suite_version": result.get("suite_version", "1.0"),
        "cli_version": result.get("cli_version", "0.2.0"),
        "config_hash": result.get("config_fingerprint", "unknown")[:12],
        "config_sources": result.get("config_sources", ["CLAUDE.md"]),
        "config_badge": result.get("config_badge", "default"),
        "behaviors": [
            {"code": b["behavior_id"], "score": b["score"], "grade": b["grade"]}
            for b in result.get("behavior_scores", [])
        ],
        "client_timestamp": datetime.now(timezone.utc).isoformat(),
    }

    if github_handle:
        payload["github_handle"] = github_handle

    # Generate signature (backend will verify)
    payload["signature"] = generate_signature(payload)

    if dry_run:
        print("DRY RUN - Would submit:")
        print(json.dumps(payload, indent=2))
        return {"status": "dry_run", "payload": payload}

    # Submit to FastAPI backend (NOT directly to Supabase)
    response = httpx.post(
        f"{API_URL}/api/submit",
        json=payload,
        headers={"Content-Type": "application/json"},
        timeout=30.0,
    )

    if response.status_code == 201:
        data = response.json()

        print(f"\n{'='*50}")
        print("  SUBMITTED SUCCESSFULLY!")
        print(f"{'='*50}")
        print(f"  Score: {payload['score']} (Grade {payload['grade']})")
        print(f"  Rank: #{data.get('rank', '?')} on {payload['suite']}")
        print(f"  Percentile: Top {data.get('percentile', '?')}%")
        print(f"  Share: {data['share_url']}")
        print(f"{'='*50}\n")

        return {
            "status": "success",
            "submission_id": data["submission_id"],
            "share_url": data["share_url"],
            "percentile": data.get("percentile"),
            "rank": data.get("rank"),
            "score": payload["score"],
        }
    elif response.status_code == 429:
        raise RuntimeError("Rate limit exceeded. Try again later.")
    elif response.status_code == 400:
        raise RuntimeError(
            f"Validation error: {response.json().get('detail', response.text)}"
        )
    else:
        raise RuntimeError(f"Submit failed: {response.status_code} - {response.text}")


def cmd_submit(args) -> int:
    """Handle submit subcommand."""
    try:
        result = submit_result(args.result_file, args.github, args.dry_run)
        return 0
    except FileNotFoundError:
        print(f"ERROR: File not found: {args.result_file}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON: {e}", file=sys.stderr)
        return 1
    except RuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
