"""ClauseFlow Review: FastAPI application.

Run locally:   .venv/bin/uvicorn app.main:app --app-dir backend --reload
API docs:      http://127.0.0.1:8000/docs
Web app:       http://127.0.0.1:8000 once the frontend is built (cd frontend && npm run build),
               or http://localhost:5173 with `npm run dev` during frontend development.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import APP_VERSION, Settings
from .context import AppContext
from .routers import contracts, insights, playbook, reviews, system
from .services.reviews import resume_interrupted

DESCRIPTION = """
AI-assisted first-pass review of supplier contracts against Northfield Components' clause playbook.

**Sign in for the Swagger UI:** click *Authorize* and enter a demo persona email in `X-Demo-User`
(for example `priya@northfield.example`). See `/api/demo-users` for the list.
"""


def _mount_frontend(app: FastAPI, dist: Path) -> None:
    index = dist / "index.html"
    if not index.is_file():

        @app.get("/", include_in_schema=False)
        def root() -> dict:
            return {
                "service": "ClauseFlow Review API",
                "docs": "/docs",
                "frontend": "Not built. Run `npm run build` in frontend/ (or `npm run dev` for development).",
            }

        return

    dist = dist.resolve()
    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str) -> FileResponse:
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(404, "Not found.")
        candidate = (dist / full_path).resolve()
        if full_path and candidate.is_file() and dist in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(index)  # client-side routes (/contracts/..., /reviews/...)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    ctx = AppContext(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        ctx.startup()
        resume_interrupted(ctx)
        yield
        ctx.shutdown()

    app = FastAPI(title="ClauseFlow Review API", version=APP_VERSION, description=DESCRIPTION, lifespan=lifespan)
    app.state.ctx = ctx

    if settings.app_env != "prod" and settings.cors_origin_list:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origin_list,
            allow_methods=["*"],
            allow_headers=["*"],
            expose_headers=["Content-Disposition"],
        )

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-Frame-Options", "DENY")
        return response

    for module in (system, contracts, reviews, playbook, insights):
        app.include_router(module.router)
    _mount_frontend(app, settings.frontend_dist)
    return app


app = create_app()
