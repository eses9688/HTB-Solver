from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import Base, engine, SessionLocal
from .routers.api import router as api_router
from .collector.parser import sync_all

Base.metadata.create_all(bind=engine)

app = FastAPI(title="HTB-Solver Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.on_event("startup")
def initial_sync():
    db = SessionLocal()
    try:
        sync_all(db)
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "ok"}
