"""FastAPI web server for the Wordle Solver PWA."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator, List

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from wordle_solver.solver import GuessConstraint, solve
from wordle_solver.words import get_word_list

STATIC_DIR = Path(__file__).resolve().parents[2] / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Preload the 5-letter dictionary on startup."""
    get_word_list()
    yield


app = FastAPI(
    title="Wordle Solver",
    description="Interactive Wordle Solver with exact duplicate-letter logic and PWA UI.",
    version="1.0.0",
    lifespan=lifespan,
)


class GuessInput(BaseModel):
    word: str = Field(..., min_length=5, max_length=5)
    feedback: str = Field(..., min_length=5, max_length=5)


class SolveRequest(BaseModel):
    guesses: List[GuessInput] = Field(default_factory=list)
    top_n: int = Field(default=15, ge=1, le=50)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/solve")
def api_solve(payload: SolveRequest) -> dict:
    try:
        constraints = [
            GuessConstraint(word=g.word, feedback=g.feedback)
            for g in payload.guesses
        ]
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return solve(constraints, top_n=payload.top_n)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/manifest.json")
def manifest() -> FileResponse:
    return FileResponse(
        STATIC_DIR / "manifest.json",
        media_type="application/manifest+json",
    )


@app.get("/sw.js")
def service_worker() -> FileResponse:
    return FileResponse(
        STATIC_DIR / "sw.js",
        media_type="application/javascript",
    )


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots_txt(request: Request) -> str:
    base_url = str(request.base_url).rstrip("/")
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /api/\n"
        f"Sitemap: {base_url}/sitemap.xml\n"
    )


@app.get("/sitemap.xml")
def sitemap_xml(request: Request) -> Response:
    base_url = str(request.base_url).rstrip("/")
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n"
        f"    <loc>{base_url}/</loc>\n"
        "    <changefreq>weekly</changefreq>\n"
        "    <priority>1.0</priority>\n"
        "  </url>\n"
        "</urlset>\n"
    )
    return Response(content=xml, media_type="application/xml")


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="root_static")
