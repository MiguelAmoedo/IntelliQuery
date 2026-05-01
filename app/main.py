"""
IntelliQuery - RAG Application with Local LLMs
Main FastAPI application entry point.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from app.core.config.settings import get_settings
from app.core.logging.logger import configure_logging, get_logger
from app.infrastructure.database.database import init_db, close_db
from app.infrastructure.cache.redis_cache import cache
from app.interfaces.api.document_controller import router as document_router
from app.interfaces.api.chat_controller import router as chat_router
from app.interfaces.websocket.chat_websocket import chat_websocket_endpoint

configure_logging()
logger = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gerencia ciclo de vida da aplicação."""
    # Startup
    logger.info(
        "Starting IntelliQuery",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
    )

    # Inicializa banco de dados
    await init_db()

    # Conecta ao Redis
    await cache.connect()

    logger.info("Application startup complete")

    yield

    # Shutdown
    logger.info("Shutting down application")

    # Fecha conexões
    await close_db()
    await cache.disconnect()

    logger.info("Application shutdown complete")


# Cria aplicação FastAPI
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="RAG Application with Local LLMs via Ollama",
    lifespan=lifespan,
)

# Configura CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Ajuste para produção
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registra routers
app.include_router(document_router)
app.include_router(chat_router)


# WebSocket endpoint
@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await chat_websocket_endpoint(websocket, client_id)


# Health check
@app.get("/health")
async def health_check():
    """Endpoint de health check."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


# Root endpoint
@app.get("/")
async def root():
    """Endpoint raiz."""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        workers=1 if settings.DEBUG else 4,
    )
