"""Tool execution endpoints for TechOpsMind API"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from ..mcp_service import mcp_service

router = APIRouter(prefix="/api/tools", tags=["tools"])


# Request models
class ServerHealthRequest(BaseModel):
    """Request model for server health check"""
    hostname: str = Field(..., description="Hostname to check (e.g., ppfxiapp1)")


class AnalyzeAlertsRequest(BaseModel):
    """Request model for alert analysis"""
    region: str | None = Field(None, description="Filter by region (NY, LD4, TY3, SG, UAT, DR)")
    limit: int = Field(30, ge=1, le=500, description="Maximum number of alerts to analyze")


class PrometheusQueryRequest(BaseModel):
    """Request model for Prometheus query"""
    query: str = Field(..., description="PromQL query string")
    region: str = Field(..., description="Region (NY, LD4, TY3, SG, UAT)")


class KnowledgeSearchRequest(BaseModel):
    """Request model for knowledge base search"""
    query: str = Field(..., description="Search query")
    n_results: int = Field(10, ge=1, le=100, description="Number of results to return")


class ServerInfoRequest(BaseModel):
    """Request model for server info lookup"""
    hostname: str = Field(..., description="Hostname to lookup (e.g., ppfxiapp1)")


# Tool endpoints
@router.post("/check-server-health")
async def check_server_health(req: ServerHealthRequest):
    """
    Check health status of a server using Prometheus metrics or SSH commands.

    Args:
        req: ServerHealthRequest with hostname

    Returns:
        dict: Health status with metrics and issues
    """
    try:
        result = await mcp_service.call_tool(
            "check_server_health",
            {"hostname": req.hostname}
        )
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze-alerts")
async def analyze_alerts(req: AnalyzeAlertsRequest):
    """
    Analyze recent alerts with AI-powered pattern detection.

    Args:
        req: AnalyzeAlertsRequest with optional region filter and limit

    Returns:
        dict: Alert analysis with noise detection and recommendations
    """
    try:
        params = {"limit": req.limit}
        if req.region:
            params["region"] = req.region

        result = await mcp_service.call_tool(
            "analyze_alerts",
            params
        )
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/query-prometheus")
async def query_prometheus(req: PrometheusQueryRequest):
    """
    Execute a PromQL query against a regional Prometheus instance.

    Args:
        req: PrometheusQueryRequest with query and region

    Returns:
        dict: Query results from Prometheus
    """
    try:
        result = await mcp_service.call_tool(
            "query_prometheus",
            {"query": req.query, "region": req.region}
        )
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search-knowledge")
async def search_knowledge(req: KnowledgeSearchRequest):
    """
    Search the knowledge base (Confluence docs) using semantic search.

    Args:
        req: KnowledgeSearchRequest with query and result limit

    Returns:
        dict: Relevant documentation from knowledge base
    """
    try:
        result = await mcp_service.call_tool(
            "search_knowledge",
            {"query": req.query, "n_results": req.n_results}
        )
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/lookup-server-info")
async def lookup_server_info(req: ServerInfoRequest):
    """
    Get detailed information about a server from the inventory.

    Args:
        req: ServerInfoRequest with hostname

    Returns:
        dict: Server details including environment, service, location
    """
    try:
        result = await mcp_service.call_tool(
            "lookup_server_info",
            {"hostname": req.hostname}
        )
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
