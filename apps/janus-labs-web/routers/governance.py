"""Governance feature routes - placeholder for post-MVP."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

router = APIRouter(prefix="/governance", tags=["governance"])
templates = Jinja2Templates(directory="templates")


@router.get("", response_class=HTMLResponse)
async def governance_dashboard(request: Request):
    """Governance dashboard overview."""
    return templates.TemplateResponse(
        "governance/index.html",
        {"request": request}
    )


@router.get("/bundles", response_class=HTMLResponse)
async def bundle_viewer(request: Request):
    """F000: Bundle viewer - transcript, traces, diff, tests."""
    # TODO: Integrate with Phoenix traces
    return templates.TemplateResponse(
        "governance/bundles.html",
        {"request": request, "bundles": []}
    )


@router.get("/rollout", response_class=HTMLResponse)
async def rollout_history(request: Request):
    """F001: Rollout history with Trust-Elasticity visualization."""
    # TODO: Pull from governance contract
    return templates.TemplateResponse(
        "governance/rollout.html",
        {"request": request, "history": []}
    )


@router.get("/clusters", response_class=HTMLResponse)
async def failure_clusters(request: Request):
    """F002: Failure cluster explorer."""
    # TODO: Requires E2-S4 cluster analysis
    return templates.TemplateResponse(
        "governance/clusters.html",
        {"request": request, "clusters": []}
    )


@router.get("/escalations", response_class=HTMLResponse)
async def escalation_timeline(request: Request):
    """F003: Escalation timeline with semantic similarity."""
    # TODO: Pull confidence history
    return templates.TemplateResponse(
        "governance/escalations.html",
        {"request": request, "escalations": []}
    )


@router.get("/compare", response_class=HTMLResponse)
async def ab_comparison(request: Request):
    """F004: A/B config comparison view."""
    # TODO: Baseline management
    return templates.TemplateResponse(
        "governance/compare.html",
        {"request": request}
    )
