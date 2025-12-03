import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from api.routes import status, search, events, tools
from api.mcp_service import mcp_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for FastAPI application.
    Handles startup and shutdown operations.
    """
    # Startup: load plugins
    await mcp_service.load_plugins()
    yield
    # Shutdown: cleanup
    mcp_service.plugin_loader.cleanup_all()


app = FastAPI(
    title="OpsMind API",
    version="1.0.0",
    description="Management API for OpsMind MCP Server",
    lifespan=lifespan
)

# Environment-aware CORS configuration
allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in allowed_origins],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

# Include routers
app.include_router(status.router)
app.include_router(search.router)
app.include_router(events.router)
app.include_router(tools.router)


@app.get("/")
async def root():
    return {"message": "OpsMind API v1.0.0"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
