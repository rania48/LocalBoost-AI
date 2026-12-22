"""Point d'entrée FastAPI de LocalBoost AI."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s : %(message)s")
# Les bibliothèques HTTP journalisent les URL complètes : ramenées au niveau WARNING pour ne rien exposer.
for _noisy in ("httpx", "httpx2", "httpcore", "httpcore2", "urllib3"):
    logging.getLogger(_noisy).setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(_: FastAPI):
    get_settings().validate()
    init_db()
    yield


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title="LocalBoost AI — API", version="1.0.0", lifespan=lifespan, docs_url=None, redoc_url=None,
                  description="Agence marketing automatique multi-agents pour petits commerces. "
                              "Authentification : jeton Bearer (15 min) + cookie de rafraîchissement HttpOnly.")
    app.add_middleware(CORSMiddleware, allow_origins=[s.frontend_url], allow_credentials=True,
                       allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"])

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        if int(request.headers.get("content-length") or 0) > 1_000_000:
            return JSONResponse({"detail": "Requête trop volumineuse."}, status_code=413)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if s.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    from app.api import admin, auth, routes
    app.include_router(auth.router)
    app.include_router(routes.router)
    app.include_router(admin.router)

    # Swagger servi en local (fonctionne sans accès à un CDN)
    app.mount("/static/swagger", StaticFiles(directory=Path(__file__).parent / "assets" / "swagger"), name="swagger")

    @app.get("/docs", include_in_schema=False)
    def swagger_ui():
        return get_swagger_ui_html(openapi_url="/openapi.json", title="LocalBoost AI — Swagger",
                                   swagger_js_url="/static/swagger/swagger-ui-bundle.js", swagger_css_url="/static/swagger/swagger-ui.css",
                                   swagger_favicon_url="/static/swagger/swagger-ui.css")

    @app.get("/api/health", tags=["Système"])
    def health() -> dict:
        return {"status": "ok", "mode": s.mode}

    return app


app = create_app()
