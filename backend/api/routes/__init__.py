"""API routes module for TechOpsMind backend"""

from .status import router as status_router
from .search import router as search_router

__all__ = ["status_router", "search_router"]
