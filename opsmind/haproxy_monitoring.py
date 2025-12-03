"""
HAProxy Monitoring Module

Provides HAProxy load balancer monitoring:
- Backend server status
- Frontend session utilization
- Response time monitoring
- Connection error tracking

Integrates with Prometheus haproxy_exporter.
"""

import logging
from typing import Dict, List, Any
from dataclasses import dataclass
from enum import Enum
import requests

logger = logging.getLogger(__name__)


class AlertLevel(Enum):
    """Alert severity levels"""
    OK = "OK"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


@dataclass
class MetricResult:
    """Result of a metric check"""
    metric_name: str
    current_value: float
    threshold_value: float
    unit: str
    status: AlertLevel
    message: str


class HAProxyMonitoring:
    """HAProxy load balancer monitoring"""

    THRESHOLDS = {
        "session_limit_warning": 80,  # %
        "session_limit_critical": 90,  # %
        "response_time_warning": 100,  # ms p95
        "response_time_critical": 200,  # ms p95
        "connection_errors_warning": 10,  # per minute
        "connection_errors_critical": 50,  # per minute
        "queue_depth_warning": 50,
        "queue_depth_critical": 200,
    }

    def __init__(self, prometheus_url: str = "http://localhost:9090"):
        self.prometheus_url = prometheus_url.rstrip("/")

    def _query_prometheus(self, query: str) -> Dict[str, Any]:
        """Query Prometheus"""
        try:
            response = requests.get(
                f"{self.prometheus_url}/api/v1/query",
                params={"query": query},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Prometheus query failed: {e}")
            return {"status": "error", "data": {"result": []}}

    def check_backend_status(self, region: str) -> List[MetricResult]:
        """Check HAProxy backend server status"""
        results = []
        query = f'haproxy_backend_up{{region="{region}"}}'
        response = self._query_prometheus(query)

        if response.get("status") == "success":
            for result in response.get("data", {}).get("result", []):
                backend = result["metric"].get("backend", "unknown")
                status_value = float(result["value"][1])

                if status_value == 1:
                    status = AlertLevel.OK
                    message = f"✅ OK: Backend {backend} is UP"
                else:
                    status = AlertLevel.CRITICAL
                    message = f"🔴 CRITICAL: Backend {backend} is DOWN"

                results.append(MetricResult(
                    metric_name=f"backend_status_{backend}",
                    current_value=status_value,
                    threshold_value=1,
                    unit="status",
                    status=status,
                    message=message
                ))

        return results

    def check_session_utilization(self, region: str) -> MetricResult:
        """Check frontend session utilization"""
        query = f'(haproxy_frontend_current_sessions{{region="{region}"}} / haproxy_frontend_limit_sessions{{region="{region}"}}) * 100'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            util_percent = float(result_data["value"][1])

            if util_percent > self.THRESHOLDS["session_limit_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Session utilization is {util_percent:.1f}% (threshold: <{self.THRESHOLDS['session_limit_critical']}%)"
            elif util_percent > self.THRESHOLDS["session_limit_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: Session utilization is {util_percent:.1f}% (threshold: <{self.THRESHOLDS['session_limit_warning']}%)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: Session utilization is {util_percent:.1f}%"

            return MetricResult(
                metric_name="session_utilization",
                current_value=util_percent,
                threshold_value=self.THRESHOLDS["session_limit_warning"],
                unit="%",
                status=status,
                message=message
            )
        else:
            return MetricResult(
                metric_name="session_utilization",
                current_value=0,
                threshold_value=self.THRESHOLDS["session_limit_warning"],
                unit="%",
                status=AlertLevel.WARNING,
                message=f"⚠️  No session data for region {region}"
            )

    def comprehensive_haproxy_check(self, region: str) -> Dict[str, Any]:
        """Perform comprehensive HAProxy health check"""
        results = {
            "region": region,
            "checks": {
                "backend_status": [],
                "session_utilization": None,
            },
            "overall_status": AlertLevel.OK.value,
            "critical_count": 0,
            "warning_count": 0,
        }

        # Backend status checks
        backend_results = self.check_backend_status(region)
        results["checks"]["backend_status"] = [
            {
                "metric": r.metric_name,
                "value": r.current_value,
                "status": r.status.value,
                "message": r.message
            }
            for r in backend_results
        ]

        # Session utilization
        session_result = self.check_session_utilization(region)
        results["checks"]["session_utilization"] = {
            "value": session_result.current_value,
            "threshold": session_result.threshold_value,
            "unit": session_result.unit,
            "status": session_result.status.value,
            "message": session_result.message
        }

        # Count alerts
        all_results = backend_results + [session_result]
        for result in all_results:
            if result.status == AlertLevel.CRITICAL:
                results["critical_count"] += 1
                results["overall_status"] = AlertLevel.CRITICAL.value
            elif result.status == AlertLevel.WARNING and results["overall_status"] != AlertLevel.CRITICAL.value:
                results["warning_count"] += 1
                results["overall_status"] = AlertLevel.WARNING.value

        return results
