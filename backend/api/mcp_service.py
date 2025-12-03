"""MCP Service wrapper for TechOpsMind backend"""

import sys
import logging
from pathlib import Path

# Add parent directory to path to import opsmind
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from opsmind import mcp_server
from opsmind.knowledge_base import KnowledgeBase
from core.plugins.loader import PluginLoader

logger = logging.getLogger(__name__)


class MCPService:
    """Wrapper for MCP server operations"""

    def __init__(self):
        # Get the project root directory (parent of backend/)
        project_root = Path(__file__).parent.parent.parent

        self.kb = KnowledgeBase(persist_directory=str(project_root / "opsmind" / "data" / "knowledge_base"))
        self.plugin_loader = PluginLoader(str(project_root / "plugins"))
        self.plugins = {}

    async def load_plugins(self):
        """Load plugins on startup"""
        self.plugins = self.plugin_loader.load_all_plugins(["integral", "datalake"])

    async def call_tool(self, tool_name: str, params: dict):
        """Call any MCP tool with proper error handling"""
        handler_name = f"handle_{tool_name}"
        handler = getattr(mcp_server, handler_name, None)

        if not handler:
            logger.error(f"Tool not found: {tool_name}")
            raise ValueError(f"Tool {tool_name} not found")

        try:
            logger.info(f"Calling tool: {tool_name} with params: {params}")
            result = await handler(params)

            # Validate result structure
            if not result:
                logger.warning(f"Tool {tool_name} returned empty result")
                return None

            if not isinstance(result, list) or len(result) == 0:
                logger.error(f"Tool {tool_name} returned invalid result structure: {type(result)}")
                raise RuntimeError(f"Tool {tool_name} returned invalid result structure")

            # Check if result[0] has text attribute
            if not hasattr(result[0], 'text'):
                logger.error(f"Tool {tool_name} result[0] missing 'text' attribute: {type(result[0])}")
                raise RuntimeError(f"Tool {tool_name} returned result without 'text' attribute")

            logger.info(f"Tool {tool_name} executed successfully")
            return result[0].text

        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {str(e)}", exc_info=True)
            raise RuntimeError(f"Failed to execute tool {tool_name}: {str(e)}") from e


# Global instance
mcp_service = MCPService()
