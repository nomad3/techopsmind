"""
Test Plugin - Minimal plugin for validation
"""
from typing import List, Dict, Any
from core.plugins.base import SREPlugin
from mcp.types import Tool


class TestPlugin(SREPlugin):
    """Minimal test plugin"""

    @property
    def metadata(self) -> Dict[str, Any]:
        return {
            "name": "test_plugin",
            "version": "0.1.0",
            "author": "OpsMind Team",
            "description": "Test plugin for validation",
            "tools_count": 2
        }

    def get_tools(self) -> List[Tool]:
        """Return 2 simple test tools"""
        return [
            Tool(
                name="test_echo",
                description="Echo test - returns input",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "message": {
                            "type": "string",
                            "description": "Message to echo"
                        }
                    },
                    "required": ["message"]
                }
            ),
            Tool(
                name="test_health",
                description="Health check - returns OK",
                inputSchema={
                    "type": "object",
                    "properties": {}
                }
            ),
        ]

    def parse_hostname(self, hostname: str) -> Dict[str, Any]:
        """Simple hostname parser for testing"""
        return {
            "environment": "test",
            "location": "local",
            "server_type": "test_server",
            "number": 1,
            "full_description": f"Test server: {hostname}"
        }

    def get_alert_patterns(self) -> Dict[str, Any]:
        """Test alert patterns"""
        return {
            "error_families": {
                "TEST-001": {"description": "Test error", "severity": "low"}
            },
            "high_chatter_services": [],
            "noise_patterns": []
        }

    def get_monitoring_thresholds(self) -> Dict[str, float]:
        """Test thresholds"""
        return {
            "cpu_warning": 80,
            "cpu_critical": 95,
            "memory_warning": 85,
            "memory_critical": 95
        }
