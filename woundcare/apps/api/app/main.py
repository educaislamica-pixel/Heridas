from contextlib import asynccontextmanager
import os, hmac
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .core import Base, engine, ENV
from . import models  # noqa: F401
from .routers import r

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)  # MVP; se sustituye por Alembic
    yield

app = FastAPI(title="Wound Care API", version="0.1.0", lifespan=lifespan,
              docs_url="/docs" if ENV == "dev" else None, redoc_url=None, openapi_url="/openapi.json" if ENV == "dev" else None)
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])

@app.middleware("http")
async def require_web_worker(request, call_next):
    if request.url.path.startswith("/api/v1/"):
        expected = os.getenv("API_SHARED_SECRET", "")
        supplied = request.headers.get("x-internal-api-key", "")
        if not expected:
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "API_SHARED_SECRET no está configurado"}, status_code=503)
        if not hmac.compare_digest(supplied, expected):
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "No autorizado"}, status_code=403)
    return await call_next(request)
app.include_router(r)

@app.get("/health")
def health(): return {"ok": True}
