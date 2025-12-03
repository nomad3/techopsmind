from typing import Dict, Any, List, Optional
from mcp.types import Tool, TextContent
from core.plugins.base import SREPlugin
from .tools import get_datalake_tools
from .medallion import MedallionArchitecture, DatalakeClient
import logging
import json

logger = logging.getLogger(__name__)

class DatalakePlugin(SREPlugin):
    def __init__(self):
        self.medallion = None
        self.config = {}

    @property
    def metadata(self) -> Dict[str, Any]:
        return {
            "name": "datalake",
            "version": "1.0.0",
            "author": "OpsMind Team",
            "description": "Datalake integration with Medallion Architecture",
            "tools_count": 4
        }

    def initialize(self, config: Dict) -> None:
        self.config = config
        host = config.get("databricks_host", "")
        token = config.get("databricks_token", "")
        http_path = config.get("databricks_http_path", "")

        client = DatalakeClient(host, token, http_path)
        client.connect()
        self.medallion = MedallionArchitecture(client)
        logger.info("Datalake plugin initialized.")

    def get_tools(self) -> List[Tool]:
        if not self.medallion:
            return []
        return get_datalake_tools(self.medallion)

    def parse_hostname(self, hostname: str) -> Dict[str, Any]:
        # Not used for datalake, but required by interface
        return {}

    def get_alert_patterns(self) -> Dict[str, Any]:
        return {}

    def get_monitoring_thresholds(self) -> Dict[str, float]:
        return {}

    async def execute_tool(self, name: str, arguments: Any) -> Optional[List[TextContent]]:
        """
        Execute a tool provided by this plugin.
        Returns None if the tool is not handled by this plugin.
        """
        if not self.medallion:
            return [TextContent(type="text", text="Datalake plugin not initialized")]

        if name == "ingest_datalake_bronze":
            source = arguments.get("source")
            data = arguments.get("data")
            success = self.medallion.ingest_bronze(source, data)
            return [TextContent(type="text", text=f"Ingestion successful: {success}")]

        elif name == "process_datalake_silver":
            result = self.medallion.process_silver()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "aggregate_datalake_gold":
            result = self.medallion.aggregate_gold()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "query_datalake_metrics":
            layer = arguments.get("layer")
            filter_criteria = arguments.get("filter_criteria")
            metrics = self.medallion.get_metrics(layer, filter_criteria)
            return [TextContent(type="text", text=json.dumps(metrics, indent=2))]

        return None
