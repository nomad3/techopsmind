"""
Integral FX Trading Infrastructure Plugin

Provides 33 MCP tools for monitoring Integral's FX trading platform
across 6 datacenters (1,545 servers)

This plugin contains all Integral-specific logic:
- Hostname parsing (ppfxidb1, spfxiclob5, etc.)
- Alert patterns (CLB-XX-029, UA-XX-008, etc.)
- Monitoring thresholds (from production runbooks)
- 33 MCP tools for operations
"""
from typing import List, Dict, Any, Optional
from pathlib import Path
import yaml

from core.plugins.base import SREPlugin
from mcp.types import Tool

from .hostname_parser import IntegralHostnameParser
from .alert_patterns import IntegralAlertPatterns
from .monitoring_config import IntegralMonitoringConfig


class IntegralPlugin(SREPlugin):
    """
    Integral-specific SRE plugin

    Implements all 33 tools for Integral FX trading infrastructure
    """

    def __init__(self):
        self.hostname_parser = IntegralHostnameParser()
        self.alert_patterns = IntegralAlertPatterns()
        self.monitoring_config = IntegralMonitoringConfig()
        self.config = {}
        self._tools_cache = None

    @property
    def metadata(self) -> Dict[str, Any]:
        """Integral plugin metadata"""
        return {
            "name": "integral",
            "version": "1.0.0",
            "author": "Integral SRE Team",
            "description": "Integral FX trading infrastructure monitoring",
            "tools_count": 33,
            "infrastructure": {
                "servers": 1545,
                "datacenters": 6,
                "regions": ["NY", "LDN", "TYO", "SG", "UAT", "DR"]
            }
        }

    def get_tools(self) -> List[Tool]:
        """
        Get all 33 Integral MCP tools

        Tools are loaded from opsmind/ modules (still in refactor)
        Eventually these will be in plugins/integral/tools/

        Returns:
            List of 33 MCP tools
        """
        if self._tools_cache is not None:
            return self._tools_cache

        # Import tools from legacy_tools module
        # This avoids circular imports with mcp_server
        from opsmind.legacy_tools import get_legacy_tools

        tools = get_legacy_tools()
        self._tools_cache = tools
        return tools

    def parse_hostname(self, hostname: str) -> Dict[str, Any]:
        """
        Parse Integral hostname

        Examples:
            ppfxidb1 → Production Primary FX Integral Database 1 (London)
            spfxiclob5 → Singapore FX Integral CLOB 5

        Args:
            hostname: Integral server hostname

        Returns:
            Dict with parsed components
        """
        # Hostname parser now returns dict directly
        return self.hostname_parser.parse(hostname)

    def get_alert_patterns(self) -> Dict[str, Any]:
        """Get Integral alert patterns"""
        return self.alert_patterns.get_patterns()

    def get_monitoring_thresholds(self) -> Dict[str, float]:
        """Get Integral monitoring thresholds"""
        return self.monitoring_config.get_thresholds()

    def initialize(self, config: Dict) -> None:
        """
        Initialize Integral plugin

        Args:
            config: Plugin-specific configuration
        """
        self.config = config

        # Load alert patterns from data file
        data_dir = Path(__file__).parent / "data"
        alerts_file = data_dir / "alerts_context.yaml"

        if alerts_file.exists():
            self.alert_patterns.load_from_file(alerts_file)

        # Log initialization
        from opsmind.utils import logger
        logger.info("✅ Integral plugin initialized")
        logger.info(f"   Servers: {self.metadata['infrastructure']['servers']}")
        logger.info(f"   Datacenters: {self.metadata['infrastructure']['datacenters']}")
        logger.info(f"   Tools: {self.metadata['tools_count']}")

    def cleanup(self) -> None:
        """Cleanup Integral plugin resources"""
        self._tools_cache = None
        from opsmind.utils import logger
        logger.info("Integral plugin cleaned up")

    def validate_config(self, config: Dict) -> bool:
        """Validate Integral plugin configuration"""
        # Integral plugin works with minimal config
        # Just check for any obvious issues
        return True

    def get_vector_collections(self) -> List[str]:
        """Integral vector store collections"""
        return [
            "confluence_docs",
            "server_inventory",
            "slack_messages",
            "ops_channel_messages",
            "monitoring_urls",
            "alert_history"
        ]

    def get_prometheus_regions(self) -> Dict[str, str]:
        """Integral Prometheus regional URLs"""
        import os
        return {
            "NY": os.getenv("PROMETHEUS_URL", "http://data1.integral.com"),
            "LDN": os.getenv("PROMETHEUS_LD4_URL", "http://data4.integral.com"),
            "TYO": os.getenv("PROMETHEUS_TY3_URL", "http://data3.integral.com"),
            "SG": os.getenv("PROMETHEUS_SG_URL", "http://prometheus.sg.integral.com"),
            "UAT": os.getenv("PROMETHEUS_UAT_URL", "http://data2.integral.com")
        }

    def get_ssh_config(self) -> Dict[str, Any]:
        """Integral SSH multi-hop configuration"""
        import os
        return {
            "gateway_host": os.getenv("SSH_GATEWAY_HOST"),
            "gateway_port": int(os.getenv("SSH_GATEWAY_PORT", "2222")),
            "gateway_user": os.getenv("SSH_GATEWAY_USER"),
            "backup_host": os.getenv("SSH_BACKUP_HOST", "backup"),
            "use_ssh_keys": False,  # Currently password-based
            "timeout": 30
        }


# Plugin instance (exported for plugin loader)
Plugin = IntegralPlugin
