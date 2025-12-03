"""
Monitoring URLs and Dashboard Access
Provides structured access to monitoring dashboards across all regions
"""
import requests
from typing import Dict, List, Optional
from .utils import logger


import os

class MonitoringURLs:
    """Manager for monitoring dashboard URLs across all regions"""

    # Static URL mappings from data.integral.com
    URLS = {
        "NY4": {
            "region_name": "New York - Production",
            "prometheus": os.getenv("PROMETHEUS_URL", "http://data1.integral.com/graph"),
            "consul": os.getenv("CONSUL_URL", "http://data1.integral.com/ui"),
            "kong_admin": "http://data6.integral.com/",
            "grafana": "http://grafana.nyc.integral.com",
            "fxcloudwatch": "http://fxcloudwatch.integral.com",
            "nagios": "http://nynagios.integral.com/nagios/",
            "jenkins": "http://nyjenkin.integral.com/",
        },
        "UAT": {
            "region_name": "User Acceptance Testing",
            "prometheus": os.getenv("PROMETHEUS_UAT_URL", "http://data2.integral.com/graph"),
            "consul": "http://data2.integral.com/ui",
            "kong_admin": "http://data5.integral.com/",
            "konga": "http://uatkonga.integral.com/",
            "kong_350_manager": "http://uatkong350.integral.com/",
            "grafana": "http://grafana.uat.integral.com",
            "fxcloudwatch": "http://fxcloudwatch.uat.integral.com",
            "jenkins": "http://uatjenkin.integral.com/",
        },
        "TY3": {
            "region_name": "Tokyo - Production",
            "prometheus": os.getenv("PROMETHEUS_TY3_URL", "http://data3.integral.com/graph"),
            "consul": "http://data3.integral.com/ui",
            "kong_admin": "http://data9.integral.com/",
            "grafana": "http://grafana.tyo.integral.com",
            "fxcloudwatch": "http://fxcloudwatch.tok.integral.com",
            "jenkins": "http://tyojenkin.integral.com/",
        },
        "LD4": {
            "region_name": "London - Production",
            "prometheus": os.getenv("PROMETHEUS_LD4_URL", "http://data4.integral.com/graph"),
            "consul": "http://data4.integral.com/ui",
            "kong_admin": "http://data8.integral.com/",
            "grafana": "http://grafana.ldn.integral.com",
            "fxcloudwatch": "http://fxcloudwatch.ldn.integral.com",
            "nagios": "http://lpnagios.integral.com/nagios/",
            "jenkins": "http://ldnjenkin.integral.com/",
        },
        "SG": {
            "region_name": "Singapore - Production",
            "prometheus": os.getenv("PROMETHEUS_SG_URL", "http://prometheus.sg.integral.com/graph"),
            "kong_admin": "http://data7.integral.com/",
            "grafana": "http://grafana.sg.integral.com",
            "fxcloudwatch": "http://fxcloudwatch.sg.integral.com",
            "jenkins": "http://sgjenkin.integral.com/",
        },
        "DR": {
            "region_name": "Disaster Recovery",
            "kong_admin": "http://data10.integral.com/",
        },
    }

    # Additional operational tools
    OPERATIONS_TOOLS = {
        "data_server": "http://data.integral.com/",
        "docker_services": "http://data.integral.com/docker.html",
        "support_utilities": "http://data.integral.com/support.html",
        "fxlog_viewer": "http://data/domainMonitor/index.jsp",
        "app_inventory": "http://data.integral.com/appsinventory.html",
        "capacity_metrics": "http://data.integral.com/capacity/index.html",
        "solarwinds": os.getenv("SOLARWINDS_URL", "http://YOUR_SOLARWINDS_IP:8787/Orion/Login.aspx"),
        "packet_capture": "http://capture.ops.integral.com:8005",
        "wazuh": os.getenv("WAZUH_URL", "https://YOUR_WAZUH_IP/app/login"),
    }

    @classmethod
    def get_region_urls(cls, region: str) -> Dict[str, str]:
        """
        Get all monitoring URLs for a specific region

        Args:
            region: Region code (NY4, UAT, TY3, LD4, SG, DR)

        Returns:
            Dictionary of service names to URLs
        """
        region_upper = region.upper()
        if region_upper not in cls.URLS:
            raise ValueError(f"Unknown region: {region}. Valid regions: {', '.join(cls.URLS.keys())}")

        return cls.URLS[region_upper]

    @classmethod
    def get_all_urls(cls) -> Dict[str, Dict[str, str]]:
        """Get all monitoring URLs for all regions"""
        return cls.URLS

    @classmethod
    def get_operations_tools(cls) -> Dict[str, str]:
        """Get URLs for operational tools and utilities"""
        return cls.OPERATIONS_TOOLS

    @classmethod
    def get_service_url(cls, region: str, service: str) -> Optional[str]:
        """
        Get URL for a specific service in a region

        Args:
            region: Region code (NY4, UAT, TY3, LD4, SG, DR)
            service: Service name (prometheus, consul, grafana, etc.)

        Returns:
            URL string or None if not found
        """
        region_upper = region.upper()
        service_lower = service.lower()

        if region_upper not in cls.URLS:
            return None

        return cls.URLS[region_upper].get(service_lower)

    @classmethod
    def check_url_accessibility(cls, url: str, timeout: int = 5) -> Dict[str, any]:
        """
        Check if a monitoring URL is accessible

        Args:
            url: URL to check
            timeout: Request timeout in seconds

        Returns:
            Dictionary with accessibility status
        """
        try:
            response = requests.get(url, timeout=timeout, allow_redirects=True)
            return {
                "url": url,
                "accessible": response.status_code == 200,
                "status_code": response.status_code,
                "response_time_ms": int(response.elapsed.total_seconds() * 1000),
            }
        except requests.exceptions.Timeout:
            return {
                "url": url,
                "accessible": False,
                "error": "Timeout",
            }
        except requests.exceptions.ConnectionError:
            return {
                "url": url,
                "accessible": False,
                "error": "Connection error - VPN required",
            }
        except Exception as e:
            return {
                "url": url,
                "accessible": False,
                "error": str(e),
            }

    @classmethod
    def format_urls_for_display(cls, region: Optional[str] = None) -> str:
        """
        Format monitoring URLs for display

        Args:
            region: Optional region filter

        Returns:
            Formatted string with all URLs
        """
        output = ["# Monitoring Dashboard URLs", ""]
        output.append("**Note**: VPN connection required for all URLs")
        output.append("")

        if region:
            region_upper = region.upper()
            if region_upper not in cls.URLS:
                return f"Unknown region: {region}"

            urls = {region_upper: cls.URLS[region_upper]}
        else:
            urls = cls.URLS

        for reg, services in urls.items():
            region_name = services.get("region_name", reg)
            output.append(f"## {reg} - {region_name}")
            output.append("")

            for service, url in services.items():
                if service == "region_name":
                    continue
                service_display = service.replace("_", " ").title()
                output.append(f"- **{service_display}**: {url}")

            output.append("")

        # Add operations tools
        if not region:
            output.append("## Operations Tools")
            output.append("")
            for tool, url in cls.OPERATIONS_TOOLS.items():
                tool_display = tool.replace("_", " ").title()
                output.append(f"- **{tool_display}**: {url}")
            output.append("")

        return "\n".join(output)

    @classmethod
    def get_quick_health_check_workflow(cls) -> str:
        """Get recommended workflow for health checks"""
        return """
# Quick Health Check Workflow

1. **Prometheus** - Check for firing alerts and metrics gaps
   - Look for red/firing alerts
   - Verify metrics are being collected (no gaps)

2. **Consul** - Ensure all services registered and healthy
   - Check service count matches expected
   - Look for failing health checks

3. **Kong Admin** - API gateway health
   - Verify upstream services are healthy
   - Check error rates and response times

4. **Grafana** - Review custom dashboards
   - Application-specific metrics
   - Business metrics and SLIs

5. **FXCloudWatch** - FXI Grid specific monitoring
   - Trading system health
   - Order flow and execution metrics
"""


def get_monitoring_urls(region: Optional[str] = None, service: Optional[str] = None,
                       check_accessibility: bool = False) -> str:
    """
    Get monitoring URLs with optional filtering and accessibility checks

    Args:
        region: Optional region filter (NY4, UAT, TY3, LD4, SG, DR)
        service: Optional service filter (prometheus, consul, grafana, etc.)
        check_accessibility: Whether to check if URLs are accessible

    Returns:
        Formatted string with monitoring URLs
    """
    url_manager = MonitoringURLs()

    if service and region:
        # Get specific service URL
        url = url_manager.get_service_url(region, service)
        if not url:
            return f"Service '{service}' not found in region '{region}'"

        if check_accessibility:
            status = url_manager.check_url_accessibility(url)
            accessible = "✅ Accessible" if status.get("accessible") else f"❌ Not accessible: {status.get('error', 'Unknown')}"
            return f"**{service.upper()}** in **{region.upper()}**:\n{url}\n\nStatus: {accessible}"

        return f"**{service.upper()}** in **{region.upper()}**:\n{url}"

    elif region:
        # Get all URLs for a region
        try:
            urls = url_manager.get_region_urls(region)
            output = url_manager.format_urls_for_display(region)

            if check_accessibility:
                output += "\n## Accessibility Check\n\n"
                for service_name, url in urls.items():
                    if service_name == "region_name":
                        continue
                    status = url_manager.check_url_accessibility(url)
                    accessible = "✅" if status.get("accessible") else "❌"
                    output += f"{accessible} **{service_name}**: {status.get('status_code', 'N/A')}\n"

            return output
        except ValueError as e:
            return str(e)

    else:
        # Get all URLs
        output = url_manager.format_urls_for_display()
        output += "\n" + url_manager.get_quick_health_check_workflow()
        return output
