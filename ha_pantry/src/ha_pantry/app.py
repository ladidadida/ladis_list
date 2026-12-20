"""FastAPI application factory."""

from __future__ import annotations

import logging
import os
import stat
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, select
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp

from ._version import __version__
from .database import create_db_and_tables, get_engine
from .models.area import AreaDB
from .routers import areas, barcodes, importer, shopping, stock
from .settings import get_settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Ingress-path injection middleware
# ---------------------------------------------------------------------------
# Home Assistant Ingress passes the add-on's sub-path via the
# X-Ingress-Path request header (e.g. "/api/hassio_ingress/xxxx").
# The React SPA reads this value from <meta name="ingress-path">.
# We intercept index.html responses and patch the meta tag so the
# frontend API client can prepend the correct base path to every request.

_INGRESS_META_PLACEHOLDER = b'content=""'
_INGRESS_META_TEMPLATE = 'content="{path}"'


class _IngressPathMiddleware(BaseHTTPMiddleware):
    """Injects the X-Ingress-Path value into the index.html meta tag."""

    def __init__(self, app: ASGIApp, index_html: Path) -> None:
        super().__init__(app)
        self._index_html = index_html

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)

        # Only intercept the SPA fallback route's HTML — not /api/*, and not
        # FastAPI's own /docs, /redoc, /openapi.json (those are text/html too, and
        # without this check they'd get silently replaced with index.html).
        path = request.url.path
        if path.startswith(("/api", "/docs", "/redoc", "/openapi.json")):
            return response
        content_type = response.headers.get("content-type", "")
        if "text/html" not in content_type:
            return response

        # Re-read and re-patch on every request rather than caching: index.html is a
        # few hundred bytes, so the I/O cost is negligible, and caching previously
        # caused stale content to be served for the lifetime of the process whenever
        # the build output changed underneath a running server (e.g. during local dev).
        ingress_path = request.headers.get("X-Ingress-Path", "").rstrip("/")
        raw = self._index_html.read_bytes()
        replacement = _INGRESS_META_TEMPLATE.format(path=ingress_path).encode()
        patched = raw.replace(_INGRESS_META_PLACEHOLDER, replacement, 1)

        return HTMLResponse(content=patched.decode(), status_code=response.status_code)


_DEFAULT_AREAS: list[tuple[str, bool]] = [
    ("Gefrierschrank", True),
    ("Kühlschrank", False),
    ("Vorratsschrank", False),
]


def _seed_areas() -> None:
    with Session(get_engine()) as session:
        if session.exec(select(AreaDB)).first() is not None:
            return
        for order, (name, is_freezer) in enumerate(_DEFAULT_AREAS):
            session.add(AreaDB(name=name, is_freezer=is_freezer, sort_order=order))
        session.commit()
    logger.info("Seeded %d default areas.", len(_DEFAULT_AREAS))


def _ensure_db_permissions() -> None:
    db_path = str(get_settings().db_path)
    if os.path.exists(db_path):
        os.chmod(db_path, stat.S_IRUSR | stat.S_IWUSR)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncGenerator[None]:
    create_db_and_tables()
    _ensure_db_permissions()
    _seed_areas()
    logger.info("ha-pantry started.")
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="ha-pantry",
        version=__version__,
        lifespan=_lifespan,
    )

    @app.exception_handler(Exception)
    async def internal_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    app.include_router(areas.router, prefix="/api/v1")
    app.include_router(barcodes.router, prefix="/api/v1")
    app.include_router(importer.router, prefix="/api/v1")
    app.include_router(stock.router, prefix="/api/v1")
    app.include_router(shopping.router, prefix="/api/v1")

    # Serve the React SPA when the build artefact is present.
    # Non-editable installs (Docker): frontend is bundled inside the package.
    # Editable/dev installs: frontend is built at the project root.
    dist_dir = Path(__file__).parent / "frontend" / "dist"
    if not dist_dir.is_dir():
        dist_dir = Path(__file__).parent.parent.parent / "frontend" / "dist"
    index_html = dist_dir / "index.html"

    if dist_dir.is_dir() and index_html.is_file():
        # Serve static assets; mount under /assets to avoid colliding with /.
        app.mount("/assets", StaticFiles(directory=str(dist_dir / "assets")), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def spa_fallback(full_path: str, request: Request) -> FileResponse:
            return FileResponse(str(index_html))

        # Inject the HA Ingress path into every index.html response.
        app.add_middleware(_IngressPathMiddleware, index_html=index_html)
    else:
        # Frontend not built yet – return a helpful placeholder.
        @app.get("/", include_in_schema=False)
        async def root(request: Request) -> HTMLResponse:
            return HTMLResponse(
                "<html><body><h1>ha-pantry</h1>"
                "<p>Backend is running. Frontend not built yet.</p>"
                "<p>API docs: <a href='/docs'>/docs</a></p></body></html>"
            )

    return app
