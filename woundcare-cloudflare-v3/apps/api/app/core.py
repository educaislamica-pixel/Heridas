import os, datetime as dt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./woundcare.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgres://"):]
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgresql://"):]
SECRET = os.getenv("AUTH_SECRET", "dev-secret-change-me")  # firma de los tokens API (HS256)
ENV = os.getenv("ENV", "prod")
if ENV != "dev" and SECRET == "dev-secret-change-me":
    raise RuntimeError("Define AUTH_SECRET como secreto aleatorio antes de ejecutar fuera de ENV=dev")
if ENV != "dev" and not os.getenv("API_SHARED_SECRET"):
    raise RuntimeError("Define API_SHARED_SECRET antes de ejecutar fuera de ENV=dev")
if ENV != "dev" and not all(os.getenv(k) for k in ("PILOT_EMAIL", "PILOT_PASSWORD_HASH")):
    raise RuntimeError("Define PILOT_EMAIL y PILOT_PASSWORD_HASH antes de ejecutar fuera de ENV=dev")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    with SessionLocal() as s:
        yield s

def make_token(user_id, role):
    exp = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)
    return jwt.encode({"sub": str(user_id), "role": role, "exp": exp}, SECRET, "HS256")

def current_user(cred=Depends(HTTPBearer())):
    try:
        return jwt.decode(cred.credentials, SECRET, ["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Token inválido")
