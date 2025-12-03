"""
{{COMPANY_NAME}} Plugin Template

Customize this file for your company's infrastructure monitoring.

Steps:
1. Replace {{COMPANY_NAME}} with your company name
2. Implement hostname parsing in hostname_parser.py
3. Define alert patterns in alert_patterns.py
4. Set thresholds in monitoring_config.py
5. Add custom tools in tools/ directory
"""
from typing import List, Dict, Any
from core.plugins.base import SREPlugin
from mcp.types import Tool

# Import your custom modules (uncomment and implement)
# from .hostname_parser import YourCompanyHostnameParser
# from .alert_patterns import YourCompanyAlertPatterns
# from .monitoring_config import YourCompanyMonitoringConfig


class YourCompanyPlugin(SREPlugin):
    """
    {{COMPANY_NAME}} SRE Plugin

    TODO: Customize this docstring
    """

    def __init__(self):
        # TODO: Initialize your parsers and configs
        # self.hostname_parser = YourCompanyHostnameParser()
        # self.alert_patterns = YourCompanyAlertPatterns()
        # self.monitoring_config = YourCompanyMonitoringConfig()
        self.config = {}

    @property
    def metadata(self) -> Dict[str, Any]:
        """Plugin metadata - customize this"""
        return {
            "name": "{{COMPANY_NAME}}",
            "version": "1.0.0",
            "author": "{{AUTHOR_NAME}}",
            "description": "{{COMPANY_NAME}} infrastructure monitoring",
            "tools_count": 0,  # Update as you add tools
        }

    def get_tools(self) -> List[Tool]:
        """
        Return MCP tools for your company

        TODO: Implement your tools
        Start with empty list, add tools incrementally

        Example:
            from .tools.infrastructure import get_infrastructure_tools
            tools = []
            tools.extend(get_infrastructure_tools())
            return tools
        """
        # TODO: Add your tools here
        return []

    def parse_hostname(self, hostname: str) -> Dict[str, Any]:
        """
        Parse hostname based on your naming conventions

        TODO: Implement your hostname parsing

        Example for "web-prod-us-01":
            return {
                "environment": "production",
                "location": "us-east",
                "server_type": "web_server",
                "number": 1,
                "full_description": "Production web server 1 in US East"
            }
        """
        # TODO: Implement hostname parsing
        # return self.hostname_parser.parse(hostname)

        # Temporary: return basic structure
        return {
            "environment": "unknown",
            "location": "unknown",
            "server_type": "unknown",
            "number": 0,
            "full_description": f"Server: {hostname}"
        }

    def get_alert_patterns(self) -> Dict[str, Any]:
        """
        Return your company's alert patterns

        TODO: Define your error codes and patterns
        """
        # TODO: Implement
        # return self.alert_patterns.get_patterns()

        # Temporary: return empty structure
        return {
            "error_families": {},
            "high_chatter_services": [],
            "noise_patterns": []
        }

    def get_monitoring_thresholds(self) -> Dict[str, float]:
        """
        Return your monitoring thresholds

        TODO: Set your company's thresholds
        """
        # TODO: Implement
        # return self.monitoring_config.get_thresholds()

        # Temporary: return default thresholds
        return {
            "cpu_warning": 80,
            "cpu_critical": 95,
            "memory_warning": 85,
            "memory_critical": 95,
            "disk_warning": 75,
            "disk_critical": 90,
        }

    def initialize(self, config: Dict) -> None:
        """
        Initialize plugin with configuration

        TODO: Load your company-specific data
        """
        self.config = config
        # TODO: Load data files, setup connections, etc.

    def cleanup(self) -> None:
        """Cleanup resources on shutdown"""
        pass

    def validate_config(self, config: Dict) -> bool:
        """
        Validate your configuration

        TODO: Add validation logic if needed
        """
        return True


# Export plugin class (required - don't change this)
Plugin = YourCompanyPlugin
