"""Config detail routes for opt-in sharing."""

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import httpx
import os
import re

router = APIRouter(prefix="/config", tags=["config"])
templates = Jinja2Templates(directory="templates")

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_ANON_KEY")

# SECURITY: Config hash validation pattern (hex, 8-64 chars)
HASH_PATTERN = re.compile(r"^[a-fA-F0-9]{8,64}$")


async def get_config_by_hash(config_hash: str) -> list:
    """Get all submissions with same config hash."""
    url = f"{SUPABASE_URL}/rest/v1/submissions"
    params = {
        "config_hash": f"eq.{config_hash}",
        "select": "id,score,grade,suite,created_at,config_snippet",
        "order": "score.desc",
        "limit": "50"
    }

    async with httpx.AsyncClient() as client:
        response = await client.get(
            url,
            params=params,
            headers={
                "apikey": SUPABASE_KEY,
                "Authorization": f"Bearer {SUPABASE_KEY}"
            }
        )
        return response.json() if response.status_code == 200 else []


@router.get("/{config_hash}", response_class=HTMLResponse)
async def config_detail(request: Request, config_hash: str):
    """Config detail page showing all runs with this config."""
    # SECURITY: Validate config hash format before query
    if not HASH_PATTERN.match(config_hash):
        raise HTTPException(status_code=400, detail="Invalid config hash format")

    submissions = await get_config_by_hash(config_hash)
    if not submissions:
        raise HTTPException(status_code=404, detail="Config not found")

    # Get snippet from first submission that has one
    config_snippet = None
    for s in submissions:
        if s.get("config_snippet"):
            config_snippet = s["config_snippet"]
            break

    return templates.TemplateResponse(
        "config_detail.html",
        {
            "request": request,
            "config_hash": config_hash,
            "submissions": submissions,
            "config_snippet": config_snippet,
            "run_count": len(submissions)
        }
    )
