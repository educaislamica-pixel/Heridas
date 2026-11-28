from contextlib import asynccontextmanager
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .core import Base, engine
from . import models  # noqa: F401
from .routers import r

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)  # MVP; se sustituye por Alembic
    yield

app = FastAPI(title="Wound Care API", version="0.1.0", lifespan=lifespan)
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])
app.include_router(r)

@app.get("/health")
def health(): return {"ok": True}
