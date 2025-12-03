"""
Base plugin interface for OpsMind
All company-specific implementations must inherit from SREPlugin
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from mcp.types import Tool


class SREPlugin(ABC):
    """
    Base class for all SRE plugins

    Each company creates a plugin implementing this interface
    to provide company-specific monitoring, alerting, and operations.

    Example:
        class AcmePlugin(SREPlugin):
            def get_tools(self):
                return [Tool(...), Tool(...)]

            def parse_hostname(self, hostname):
                return {"environment": "prod", "location": "us-east"}
    """

    @property
    @abstractmethod
    def metadata(self) -> Dict[str, Any]:
        """
        Plugin metadata

        Returns:
            Dict with keys:
                - name: Plugin name (e.g., "integral", "acme")
                - version: Plugin version (e.g., "1.0.0")
                - author: Plugin author
                - description: Short description
                - tools_count: Number of tools provided

        Example:
            {
                "name": "acme",
                "version": "1.0.0",
                "author": "Acme Corp",
                "description": "Acme infrastructure monitoring",
                "tools_count": 25
            }
        """
        pass

    @abstractmethod
    def get_tools(self) -> List[Tool]:
        """
        Get MCP tools provided by this plugin

        Returns:
            List of MCP Tool objects

        Example:
            [
                Tool(name="check_server", description="...", inputSchema={...}),
                Tool(name="analyze_alerts", description="...", inputSchema={...}),
            ]
        """
        pass

    @abstractmethod
    def parse_hostname(self, hostname: str) -> Dict[str, Any]:
        """
        Parse hostname into components based on company conventions

        Args:
            hostname: Server hostname (e.g., "web-prod-us-01", "ppfxidb1")

        Returns:
            Dict with parsed components:
                - environment: Environment name (prod, staging, dev)
                - location: Geographic location (us-east, london, etc.)
                - server_type: Type of server (web, db, app, etc.)
                - number: Server number
                - full_description: Human-readable description

        Example for "web-prod-us-01":
            {
                "environment": "production",
                "location": "us-east",
                "server_type": "web_server",
                "number": 1,
                "full_description": "Production web server 1 in US East"
            }
        """
        pass

    @abstractmethod
    def get_alert_patterns(self) -> Dict[str, Any]:
        """
        Get company-specific alert patterns and error codes

        Returns:
            Dict with alert configuration:
                - error_families: Dict of error code patterns
                - high_chatter_services: Services with high alert volume
                - noise_patterns: Known noisy alerts to filter
                - severity_mapping: Alert severity levels

        Example:
            {
                "error_families": {
                    "DB-001": {"description": "Database connection", "severity": "high"},
                    "NET-002": {"description": "Network timeout", "severity": "medium"}
                },
                "high_chatter_services": ["cache-server", "log-processor"],
                "noise_patterns": ["DB-001.*timeout"],
            }
        """
        pass

    @abstractmethod
    def get_monitoring_thresholds(self) -> Dict[str, float]:
        """
        Get monitoring thresholds for health checks

        Returns:
            Dict with threshold values:
                - cpu_warning: CPU usage warning threshold (%)
                - cpu_critical: CPU usage critical threshold (%)
                - memory_warning: Memory usage warning (%)
                - memory_critical: Memory usage critical (%)
                - disk_warning: Disk usage warning (%)
                - disk_critical: Disk usage critical (%)
                - Custom thresholds specific to company

        Example:
            {
                "cpu_warning": 75,
                "cpu_critical": 90,
                "memory_warning": 80,
                "memory_critical": 95,
                "jvm_heap_warning": 80,
                "db_replication_lag_critical": 60
            }
        """
        pass

    def initialize(self, config: Dict) -> None:
        """
        Initialize plugin with configuration

        Args:
            config: Plugin-specific configuration dict loaded from config.yaml

        Called once at startup. Use this to:
        - Load plugin-specific data files
        - Initialize connections
        - Setup plugin state

        Example:
            def initialize(self, config):
                self.api_key = config.get("api_key")
                self.load_alert_patterns()
        """
        pass

    def cleanup(self) -> None:
        """
        Cleanup plugin resources

        Called on shutdown. Use this to:
        - Close connections
        - Release resources
        - Save state

        Example:
            def cleanup(self):
                if self.connection:
                    self.connection.close()
        """
        pass

    def validate_config(self, config: Dict) -> bool:
        """
        Validate plugin configuration

        Args:
            config: Configuration dict to validate

        Returns:
            True if valid

        Raises:
            ValueError: If configuration is invalid

        Example:
            def validate_config(self, config):
                if "prometheus_url" not in config:
                    raise ValueError("prometheus_url required")
                return True
        """
        return True

    def get_vector_collections(self) -> List[str]:
        """
        Get vector store collection names used by this plugin

        Returns:
            List of collection names

        Optional. Return empty list if not using vector store.

        Example:
            ["confluence_docs", "alerts", "server_inventory"]
        """
        return []

    def get_prometheus_regions(self) -> Dict[str, str]:
        """
        Get Prometheus regional endpoints

        Returns:
            Dict mapping region code → Prometheus URL

        Optional. Return empty dict if not using Prometheus.

        Example:
            {
                "us-east": "http://prometheus-us.example.com",
                "eu-west": "http://prometheus-eu.example.com"
            }
        """
        return {}

    def get_ssh_config(self) -> Optional[Dict[str, Any]]:
        """
        Get SSH configuration for multi-hop access

        Returns:
            Dict with SSH configuration or None if SSH not used

        Optional. Return None if plugin doesn't use SSH.

        Example:
            {
                "gateway_host": "bastion.example.com",
                "gateway_port": 22,
                "gateway_user": "admin",
                "use_ssh_keys": True
            }
        """
        return None
