"""Individual result page routes."""

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import httpx
import os

router = APIRouter(tags=["results"])
templates = Jinja2Templates(directory="templates")

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_ANON_KEY")


async def get_submission(short_id: str) -> dict | None:
    """Fetch submission by short ID prefix."""
    url = f"{SUPABASE_URL}/rest/v1/submissions"
    params = {
        "id": f"like.{short_id}%",
        "select": "*"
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
        data = response.json()
        return data[0] if data else None


async def get_percentile(submission_id: str, suite: str) -> float:
    """Calculate percentile for this submission."""
    url = f"{SUPABASE_URL}/rest/v1/leaderboard_view"
    params = {
        "id": f"eq.{submission_id}",
        "select": "percentile"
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
        data = response.json()
        if data:
            # FIX (Codex): With CUME_DIST ORDER BY DESC, no inversion needed
            # Best scores get smallest fractions, so "Top X%" = percentile * 100
            return round(data[0]["percentile"] * 100, 1)
        return 50.0  # Default if not found


@router.get("/r/{short_id}", response_class=HTMLResponse)
async def result_page(request: Request, short_id: str):
    """Individual result page."""
    submission = await get_submission(short_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Result not found")

    percentile = await get_percentile(submission["id"], submission["suite"])

    # Parse behaviors from JSONB
    behaviors = submission.get("behaviors", [])

    return templates.TemplateResponse(
        "result.html",
        {
            "request": request,
            "submission": submission,
            "percentile": percentile,
            "behaviors": behaviors,
            "share_url": f"https://janus-labs.dev/r/{short_id}"
        }
    )
