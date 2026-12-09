"""FastAPI web server for the Wordle Solver PWA."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator, List

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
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


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
