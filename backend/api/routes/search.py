"""Search endpoints for TechOpsMind API"""

from fastapi import APIRouter
from pydantic import BaseModel
from ..mcp_service import mcp_service

router = APIRouter(prefix="/api/search", tags=["search"])


class SearchRequest(BaseModel):
    """Request model for server search"""
    query: str
    region: str | None = None
    limit: int = 100


@router.post("/servers")
async def search_servers(req: SearchRequest):
    """
    Search server inventory using semantic search.

    Args:
        req: SearchRequest with query, optional region filter, and result limit

    Returns:
        dict: Search results with status, results array, and total count
    """
    results = mcp_service.kb.search_inventory(
        req.query,
        region=req.region,
        n_results=req.limit
    )

    return {
        "status": "success",
        "results": results,
        "total": len(results)
    }
