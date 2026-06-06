import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from app.routes.applications import router as applications_router
from app.routes.settings import router as settings_router
from app.services import dynamo
from app.config import settings

_DIST = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")


@asynccontextmanager
async def lifespan(app: FastAPI):
    dynamo.ensure_tables()
    yield


app = FastAPI(lifespan=lifespan,
    title="Lendable",
    description="AI-powered mortgage document analyzer for loan officers",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(applications_router)
app.include_router(settings_router)


@app.get("/health")
def health():
    return {"status": "ok"}


# Serve React SPA in production (only when frontend/dist exists)
if os.path.isdir(_DIST):
    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        file = os.path.join(_DIST, full_path)
        if full_path and os.path.isfile(file):
            return FileResponse(file)
        return FileResponse(os.path.join(_DIST, "index.html"))
