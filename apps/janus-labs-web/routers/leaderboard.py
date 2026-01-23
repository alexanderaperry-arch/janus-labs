"""Leaderboard routes with HTMX support."""

from fastapi import APIRouter, Request, Query
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import httpx
import os

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])
templates = Jinja2Templates(directory="templates")

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_ANON_KEY")

# SECURITY: Allowlists for input validation (Gemini validation fix)
VALID_SUITES = {"refactor-storm", "debug-detective", "greenfield-architect", "all"}
VALID_AGENTS = {"claude-code", "cursor", "aider", "windsurf", "all"}
VALID_RANGES = {"7d", "30d", "all"}


async def get_submissions(
    suite: str = None,
    agent: str = None,
    time_range: str = "30d",
    limit: int = 100,
    offset: int = 0
) -> list:
    """Fetch submissions from Supabase."""
    params = {
        "select": "id,score,grade,agent,model,suite,config_badge,github_handle,created_at,percentile,rank",
        "order": "score.desc",
        "limit": str(limit),
        "offset": str(offset)
    }

    # Build filters
    filters = []
    if suite and suite != "all":
        filters.append(f"suite=eq.{suite}")
    if agent and agent != "all":
        filters.append(f"agent=eq.{agent}")

    # Time range filter
    if time_range == "7d":
        filters.append("created_at=gte.now()-interval'7 days'")
    elif time_range == "30d":
        filters.append("created_at=gte.now()-interval'30 days'")
    # "all" = no time filter

    url = f"{SUPABASE_URL}/rest/v1/leaderboard_view"
    if filters:
        url += "?" + "&".join(filters)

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


@router.get("", response_class=HTMLResponse)
async def leaderboard_page(request: Request):
    """Main leaderboard page."""
    submissions = await get_submissions()
    return templates.TemplateResponse(
        "leaderboard.html",
        {"request": request, "submissions": submissions}
    )


@router.get("/table", response_class=HTMLResponse)
async def leaderboard_table(
    request: Request,
    suite: str = Query("all"),
    agent: str = Query("all"),
    time_range: str = Query("30d")
):
    """HTMX partial - just the table body."""
    # SECURITY: Validate inputs against allowlists (Gemini validation fix)
    if suite not in VALID_SUITES:
        suite = "all"
    if agent not in VALID_AGENTS:
        agent = "all"
    if time_range not in VALID_RANGES:
        time_range = "30d"

    submissions = await get_submissions(suite, agent, time_range)
    return templates.TemplateResponse(
        "partials/leaderboard_rows.html",
        {"request": request, "submissions": submissions}
    )


@router.get("/load-more", response_class=HTMLResponse)
async def load_more(
    request: Request,
    offset: int = Query(100),
    suite: str = Query("all"),
    agent: str = Query("all"),
    time_range: str = Query("30d")
):
    """HTMX infinite scroll - load next batch."""
    # SECURITY: Validate inputs against allowlists
    if suite not in VALID_SUITES:
        suite = "all"
    if agent not in VALID_AGENTS:
        agent = "all"
    if time_range not in VALID_RANGES:
        time_range = "30d"

    submissions = await get_submissions(suite, agent, time_range, offset=offset)
    return templates.TemplateResponse(
        "partials/leaderboard_rows.html",
        {"request": request, "submissions": submissions, "offset": offset}
    )
