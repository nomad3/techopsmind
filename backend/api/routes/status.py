"""Status and plugins endpoints for TechOpsMind API"""

from fastapi import APIRouter
from ..mcp_service import mcp_service
from opsmind.resource_monitor import get_resource_monitor
import psutil
import time

router = APIRouter(prefix="/api", tags=["status"])

# Track startup time for uptime calculation
_start_time = time.time()


@router.get("/status")
async def get_status():
    """
    Get system status including memory, CPU, uptime, and plugin information.

    Returns:
        dict: System status with health indicator, resource usage, and plugin counts
    """
    monitor = get_resource_monitor()
    stats = monitor.get_stats()

    # Calculate uptime in hours
    uptime_seconds = time.time() - _start_time
    uptime_hours = round(uptime_seconds / 3600, 2)

    # Count tools across all plugins
    tools_available = 0
    if mcp_service.plugins:
        for plugin in mcp_service.plugins.values():
            try:
                tools = plugin.get_tools()
                tools_available += len(tools) if tools else 0
            except Exception:
                # Skip plugins that don't have get_tools or error out
                pass

    # Determine health status based on memory usage
    memory_mb = stats.get("memory_mb", 0)
    health_status = "healthy" if memory_mb < 2000 else "warning"

    return {
        "status": health_status,
        "memory_mb": memory_mb,
        "cpu_percent": stats.get("cpu_percent", 0),
        "uptime_hours": uptime_hours,
        "plugins_loaded": len(mcp_service.plugins),
        "tools_available": tools_available
    }


@router.get("/plugins")
async def get_plugins():
    """
    List all loaded plugins with their metadata.

    Returns:
        list: List of plugin objects with name, version, tools count, and enabled status
    """
    plugins_list = []

    for name, plugin in mcp_service.plugins.items():
        # Get metadata safely
        metadata = {}
        if hasattr(plugin, "metadata"):
            metadata = plugin.metadata

        # Count tools
        tools_count = 0
        try:
            tools = plugin.get_tools()
            tools_count = len(tools) if tools else 0
        except Exception:
            # Default to metadata value if get_tools fails
            tools_count = metadata.get("tools_count", 0)

        plugins_list.append({
            "name": name,
            "version": metadata.get("version", "unknown"),
            "tools_count": tools_count,
            "enabled": True  # All loaded plugins are enabled
        })

    return plugins_list
