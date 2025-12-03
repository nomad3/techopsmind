"""Real-time event streaming endpoints using Server-Sent Events (SSE)"""

from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse
import asyncio
import json
import time
from ..mcp_service import mcp_service
from opsmind.resource_monitor import get_resource_monitor

router = APIRouter(prefix="/api/events", tags=["events"])

# Track startup time for uptime calculation
_start_time = time.time()


@router.get("/stream")
async def event_stream():
    """
    Server-Sent Events stream for real-time system updates.

    Streams events every 10 seconds including:
    - System status (memory, CPU, uptime, plugins)
    - Resource monitoring updates

    Returns:
        EventSourceResponse: SSE stream with periodic status updates
    """
    async def generate():
        while True:
            try:
                # Get resource monitor stats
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

                # Build status payload
                status_data = {
                    "status": health_status,
                    "memory_mb": memory_mb,
                    "cpu_percent": stats.get("cpu_percent", 0),
                    "uptime_hours": uptime_hours,
                    "plugins_loaded": len(mcp_service.plugins),
                    "tools_available": tools_available,
                    "timestamp": time.time()
                }

                # Yield status event
                yield {
                    "event": "status",
                    "data": json.dumps(status_data)
                }

                # TODO: Future enhancement - check for new alerts
                # This would query the slack_messages collection for recent additions
                # and emit "alert" events when new critical alerts are detected

            except Exception as e:
                # Log error but continue streaming
                error_data = {
                    "error": str(e),
                    "timestamp": time.time()
                }
                yield {
                    "event": "error",
                    "data": json.dumps(error_data)
                }

            # Wait 10 seconds before next update
            await asyncio.sleep(10)

    return EventSourceResponse(generate())
