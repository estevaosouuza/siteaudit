from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.config import settings
from app.database import init_db
from app.api.routes.audit import router as audit_router
from app.api.routes.export import router as export_router
from app.api.routes.history import router as history_router

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("siteaudit")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Inicializando banco de dados...")
    await init_db()
    logger.info(f"{settings.app_name} v{settings.app_version} pronto.")
    yield
    logger.info("Encerrando aplicação.")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Ferramenta profissional de auditoria técnica de sites",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(audit_router, prefix="/api/v1")
app.include_router(export_router, prefix="/api/v1")
app.include_router(history_router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "status": "online",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
