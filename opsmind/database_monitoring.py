"""
Database Monitoring Module (MySQL/MariaDB)

Provides comprehensive database monitoring:
- Replication health and lag
- Query performance
- Connection pool health
- InnoDB metrics
- Lock contention

Integrates with Prometheus mysqld_exporter.
"""

import logging
from typing import Dict, List, Optional, Any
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
    server: Optional[str] = None


class DatabaseMonitoring:
    """MySQL/MariaDB monitoring class"""

    # Replication lag thresholds (seconds)
    REPLICATION_LAG_THRESHOLDS = {
        "local": {"warning": 5, "critical": 30},  # LDN → LDN replicas
        "cross_region": {"warning": 90, "critical": 300},  # LDN → NYC/SG/TYO
    }

    # Query performance thresholds
    QUERY_THRESHOLDS = {
        "slow_queries_per_hour_warning": 10,
        "slow_queries_per_hour_critical": 100,
        "long_running_queries_warning": 5,
        "long_running_queries_critical": 10,
        "qps_master_baseline": (500, 2000),
        "qps_master_critical": 5000,
        "qps_replica_baseline": (1000, 3000),
        "qps_replica_critical": 8000,
    }

    # Connection thresholds
    CONNECTION_THRESHOLDS = {
        "max_connections": 500,
        "connections_warning": 300,
        "connections_critical": 450,
        "threads_running_warning": 50,
        "threads_running_critical": 100,
    }

    # InnoDB thresholds
    INNODB_THRESHOLDS = {
        "buffer_pool_hit_ratio_warning": 95,
        "buffer_pool_hit_ratio_critical": 99,
        "row_lock_waits_warning": 10,  # per second
        "row_lock_waits_critical": 100,  # per second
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

    def check_replication_lag(self, server: str, replica_type: str = "cross_region") -> MetricResult:
        """Check replication lag"""
        thresholds = self.REPLICATION_LAG_THRESHOLDS[replica_type]

        query = f'mysql_slave_status_seconds_behind_master{{instance=~"{server}.*"}}'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            lag_seconds = float(result_data["value"][1])

            if lag_seconds > thresholds["critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Replication lag is {lag_seconds:.0f}s (threshold: <{thresholds['critical']}s)"
            elif lag_seconds > thresholds["warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: Replication lag is {lag_seconds:.0f}s (threshold: <{thresholds['warning']}s)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: Replication lag is {lag_seconds:.0f}s"

            return MetricResult(
                metric_name="replication_lag",
                current_value=lag_seconds,
                threshold_value=thresholds["warning"],
                unit="seconds",
                status=status,
                message=message,
                server=server
            )
        else:
            return MetricResult(
                metric_name="replication_lag",
                current_value=0,
                threshold_value=thresholds["warning"],
                unit="seconds",
                status=AlertLevel.WARNING,
                message=f"⚠️  No replication data for {server} (may be master or not configured)",
                server=server
            )

    def check_query_performance(self, server: str, is_master: bool = True) -> List[MetricResult]:
        """Check query performance metrics"""
        results = []

        # Slow queries
        query = f'rate(mysql_global_status_slow_queries{{instance=~"{server}.*"}}[1h]) * 3600'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            slow_queries_per_hour = float(result_data["value"][1])

            if slow_queries_per_hour > self.QUERY_THRESHOLDS["slow_queries_per_hour_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: {slow_queries_per_hour:.0f} slow queries/hour (threshold: <{self.QUERY_THRESHOLDS['slow_queries_per_hour_critical']})"
            elif slow_queries_per_hour > self.QUERY_THRESHOLDS["slow_queries_per_hour_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: {slow_queries_per_hour:.0f} slow queries/hour (threshold: <{self.QUERY_THRESHOLDS['slow_queries_per_hour_warning']})"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: {slow_queries_per_hour:.0f} slow queries/hour"

            results.append(MetricResult(
                metric_name="slow_queries_per_hour",
                current_value=slow_queries_per_hour,
                threshold_value=self.QUERY_THRESHOLDS["slow_queries_per_hour_warning"],
                unit="queries/hour",
                status=status,
                message=message,
                server=server
            ))

        # QPS (Queries per second)
        query = f'rate(mysql_global_status_queries{{instance=~"{server}.*"}}[5m])'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            qps = float(result_data["value"][1])

            baseline_min, baseline_max = (
                self.QUERY_THRESHOLDS["qps_master_baseline"] if is_master
                else self.QUERY_THRESHOLDS["qps_replica_baseline"]
            )
            critical_threshold = (
                self.QUERY_THRESHOLDS["qps_master_critical"] if is_master
                else self.QUERY_THRESHOLDS["qps_replica_critical"]
            )

            if qps > critical_threshold:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: QPS is {qps:.0f} (threshold: <{critical_threshold})"
            elif qps > baseline_max:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: QPS is {qps:.0f} (baseline: {baseline_min}-{baseline_max})"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: QPS is {qps:.0f} (baseline: {baseline_min}-{baseline_max})"

            results.append(MetricResult(
                metric_name="queries_per_second",
                current_value=qps,
                threshold_value=baseline_max,
                unit="QPS",
                status=status,
                message=message,
                server=server
            ))

        return results

    def check_connections(self, server: str) -> List[MetricResult]:
        """Check connection pool health"""
        results = []

        # Active connections
        query = f'mysql_global_status_threads_connected{{instance=~"{server}.*"}}'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            connections = float(result_data["value"][1])

            if connections > self.CONNECTION_THRESHOLDS["connections_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: {connections:.0f}/{self.CONNECTION_THRESHOLDS['max_connections']} connections (threshold: <{self.CONNECTION_THRESHOLDS['connections_critical']})"
            elif connections > self.CONNECTION_THRESHOLDS["connections_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: {connections:.0f}/{self.CONNECTION_THRESHOLDS['max_connections']} connections (threshold: <{self.CONNECTION_THRESHOLDS['connections_warning']})"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: {connections:.0f}/{self.CONNECTION_THRESHOLDS['max_connections']} connections"

            results.append(MetricResult(
                metric_name="active_connections",
                current_value=connections,
                threshold_value=self.CONNECTION_THRESHOLDS["connections_warning"],
                unit="connections",
                status=status,
                message=message,
                server=server
            ))

        # Threads running
        query = f'mysql_global_status_threads_running{{instance=~"{server}.*"}}'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            threads_running = float(result_data["value"][1])

            if threads_running > self.CONNECTION_THRESHOLDS["threads_running_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: {threads_running:.0f} threads running (threshold: <{self.CONNECTION_THRESHOLDS['threads_running_critical']}) - query bottleneck"
            elif threads_running > self.CONNECTION_THRESHOLDS["threads_running_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: {threads_running:.0f} threads running (threshold: <{self.CONNECTION_THRESHOLDS['threads_running_warning']})"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: {threads_running:.0f} threads running"

            results.append(MetricResult(
                metric_name="threads_running",
                current_value=threads_running,
                threshold_value=self.CONNECTION_THRESHOLDS["threads_running_warning"],
                unit="threads",
                status=status,
                message=message,
                server=server
            ))

        return results

    def check_innodb_performance(self, server: str) -> List[MetricResult]:
        """Check InnoDB performance metrics"""
        results = []

        # Buffer pool hit ratio
        query = f'(mysql_global_status_innodb_buffer_pool_read_requests{{instance=~"{server}.*"}} / (mysql_global_status_innodb_buffer_pool_read_requests{{instance=~"{server}.*"}} + mysql_global_status_innodb_buffer_pool_reads{{instance=~"{server}.*"}})) * 100'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            hit_ratio = float(result_data["value"][1])

            if hit_ratio < self.INNODB_THRESHOLDS["buffer_pool_hit_ratio_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: InnoDB buffer pool hit ratio is {hit_ratio:.1f}% (threshold: >{self.INNODB_THRESHOLDS['buffer_pool_hit_ratio_critical']}%)"
            elif hit_ratio < self.INNODB_THRESHOLDS["buffer_pool_hit_ratio_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: InnoDB buffer pool hit ratio is {hit_ratio:.1f}% (threshold: >{self.INNODB_THRESHOLDS['buffer_pool_hit_ratio_warning']}%)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: InnoDB buffer pool hit ratio is {hit_ratio:.1f}%"

            results.append(MetricResult(
                metric_name="innodb_buffer_pool_hit_ratio",
                current_value=hit_ratio,
                threshold_value=self.INNODB_THRESHOLDS["buffer_pool_hit_ratio_warning"],
                unit="%",
                status=status,
                message=message,
                server=server
            ))

        # Row lock waits
        query = f'rate(mysql_global_status_innodb_row_lock_waits{{instance=~"{server}.*"}}[5m])'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            lock_waits_per_sec = float(result_data["value"][1])

            if lock_waits_per_sec > self.INNODB_THRESHOLDS["row_lock_waits_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: {lock_waits_per_sec:.1f} row lock waits/sec (threshold: <{self.INNODB_THRESHOLDS['row_lock_waits_critical']})"
            elif lock_waits_per_sec > self.INNODB_THRESHOLDS["row_lock_waits_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: {lock_waits_per_sec:.1f} row lock waits/sec (threshold: <{self.INNODB_THRESHOLDS['row_lock_waits_warning']})"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: {lock_waits_per_sec:.1f} row lock waits/sec"

            results.append(MetricResult(
                metric_name="innodb_row_lock_waits",
                current_value=lock_waits_per_sec,
                threshold_value=self.INNODB_THRESHOLDS["row_lock_waits_warning"],
                unit="waits/sec",
                status=status,
                message=message,
                server=server
            ))

        return results

    def comprehensive_database_check(self, server: str, is_master: bool = True, replica_type: str = "cross_region") -> Dict[str, Any]:
        """Perform comprehensive database health check"""
        results = {
            "server": server,
            "is_master": is_master,
            "checks": {
                "replication": None if is_master else {},
                "query_performance": [],
                "connections": [],
                "innodb": [],
            },
            "overall_status": AlertLevel.OK.value,
            "critical_count": 0,
            "warning_count": 0,
        }

        all_results = []

        # Replication check (only for replicas)
        if not is_master:
            repl_result = self.check_replication_lag(server, replica_type)
            results["checks"]["replication"] = {
                "value": repl_result.current_value,
                "threshold": repl_result.threshold_value,
                "unit": repl_result.unit,
                "status": repl_result.status.value,
                "message": repl_result.message
            }
            all_results.append(repl_result)

        # Query performance checks
        query_results = self.check_query_performance(server, is_master)
        results["checks"]["query_performance"] = [
            {
                "metric": r.metric_name,
                "value": r.current_value,
                "threshold": r.threshold_value,
                "unit": r.unit,
                "status": r.status.value,
                "message": r.message
            }
            for r in query_results
        ]
        all_results.extend(query_results)

        # Connection checks
        conn_results = self.check_connections(server)
        results["checks"]["connections"] = [
            {
                "metric": r.metric_name,
                "value": r.current_value,
                "threshold": r.threshold_value,
                "unit": r.unit,
                "status": r.status.value,
                "message": r.message
            }
            for r in conn_results
        ]
        all_results.extend(conn_results)

        # InnoDB checks
        innodb_results = self.check_innodb_performance(server)
        results["checks"]["innodb"] = [
            {
                "metric": r.metric_name,
                "value": r.current_value,
                "threshold": r.threshold_value,
                "unit": r.unit,
                "status": r.status.value,
                "message": r.message
            }
            for r in innodb_results
        ]
        all_results.extend(innodb_results)

        # Count alerts
        for result in all_results:
            if result.status == AlertLevel.CRITICAL:
                results["critical_count"] += 1
                results["overall_status"] = AlertLevel.CRITICAL.value
            elif result.status == AlertLevel.WARNING and results["overall_status"] != AlertLevel.CRITICAL.value:
                results["warning_count"] += 1
                results["overall_status"] = AlertLevel.WARNING.value

        return results
