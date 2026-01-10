"""Janus Labs Web - FastAPI + HTMX Application."""

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import os

from routers.submit import router as submit_router
from routers.leaderboard import router as leaderboard_router
from routers.results import router as results_router
from routers.config import router as config_router
from routers.governance import router as governance_router

app = FastAPI(title="Janus Labs", version="0.1.0")

templates = Jinja2Templates(directory="templates")

# Include routers
app.include_router(submit_router)
app.include_router(leaderboard_router)
app.include_router(results_router)
app.include_router(config_router)
app.include_router(governance_router)


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "version": "0.1.0"}


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Landing page."""
    return templates.TemplateResponse("index.html", {"request": request})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
