from fastapi import FastAPI

from app.api.candidate_routes import router as candidate_router
from app.core.config import settings

app = FastAPI(title=settings.app_name, version="0.1.0")
app.include_router(candidate_router)


@app.get("/")
def root():
    return {"service": settings.app_name, "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok", "mode": settings.evaluation_mode}
