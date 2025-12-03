"""
Infrastructure Monitoring Module

Provides comprehensive on-premise infrastructure monitoring capabilities:
- Disk usage monitoring per server type
- Network metrics (latency, bandwidth, packet loss)
- Disk IOPS monitoring
- CPU and Memory resource monitoring

Integrates with Prometheus for metrics collection and provides threshold-based alerting.
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import requests
import os

logger = logging.getLogger(__name__)

# Import SSH helper for remote command execution
try:
    from .ssh_helper import get_ssh_helper
    SSH_AVAILABLE = True
except ImportError:
    SSH_AVAILABLE = False
    logger.warning("SSH helper not available - only Prometheus mode supported")


class ServerType(Enum):
    """Server type classification"""
    DATABASE = "database"
    APPLICATION = "application"
    CLOB = "clob"
    ADAPTER = "adapter"
    HAPROXY = "haproxy"


class AlertLevel(Enum):
    """Alert severity levels"""
    OK = "OK"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


@dataclass
class DiskThreshold:
    """Disk usage thresholds per server type"""
    warning_percent: int
    critical_percent: int
    partition: str
    description: str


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


class PrometheusClient:
    """Client for querying Prometheus metrics"""

    def __init__(self, base_url: str = "http://localhost:9090"):
        self.base_url = base_url.rstrip("/")

    def query(self, query: str) -> Dict[str, Any]:
        """Execute a PromQL query"""
        try:
            response = requests.get(
                f"{self.base_url}/api/v1/query",
                params={"query": query},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Prometheus query failed: {e}")
            return {"status": "error", "data": {"result": []}}

    def query_range(self, query: str, start: str, end: str, step: str = "15s") -> Dict[str, Any]:
        """Execute a PromQL range query"""
        try:
            response = requests.get(
                f"{self.base_url}/api/v1/query_range",
                params={"query": query, "start": start, "end": end, "step": step},
                timeout=10
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Prometheus range query failed: {e}")
            return {"status": "error", "data": {"result": []}}


class InfrastructureMonitoring:
    """Main infrastructure monitoring class"""

    # Disk thresholds per server type
    DISK_THRESHOLDS = {
        ServerType.DATABASE: [
            DiskThreshold(30, 20, "/integral/data/mysql", "MySQL data directory"),
            DiskThreshold(40, 15, "/integral/logs/mysql", "MySQL log directory"),
            DiskThreshold(50, 20, "/integral/backup", "Backup directory"),
            DiskThreshold(25, 15, "/var/lib/mysql", "System tablespace"),
        ],
        ServerType.APPLICATION: [
            DiskThreshold(20, 10, "/integral/apps", "Application directory"),
            DiskThreshold(30, 15, "/integral/logs/jboss", "JBoss log directory"),
            DiskThreshold(40, 20, "/integral/tmp", "Temp directory"),
            DiskThreshold(25, 15, "/integral/deploy", "Deployment artifacts"),
        ],
        ServerType.CLOB: [
            DiskThreshold(25, 15, "/integral/clob/data", "CLOB data directory"),
            DiskThreshold(35, 20, "/integral/logs/clob", "CLOB log directory"),
            DiskThreshold(20, 10, "/integral/clob/cache", "CLOB cache directory"),
        ],
        ServerType.ADAPTER: [
            DiskThreshold(20, 10, "/integral/adapters", "Adapter directory"),
            DiskThreshold(30, 15, "/integral/logs/adapters", "Adapter log directory"),
        ],
    }

    # Network latency thresholds (in milliseconds)
    NETWORK_LATENCY_THRESHOLDS = {
        ("LDN", "NYC"): {"warning": 100, "critical": 120},
        ("LDN", "SG"): {"warning": 200, "critical": 220},
        ("LDN", "TYO"): {"warning": 250, "critical": 270},
        ("NYC", "SG"): {"warning": 250, "critical": 270},
        ("NYC", "TYO"): {"warning": 200, "critical": 220},
        ("SG", "TYO"): {"warning": 100, "critical": 120},
    }

    # IOPS thresholds per server type
    IOPS_THRESHOLDS = {
        ServerType.DATABASE: {
            "read_iops_baseline": (5000, 15000),
            "write_iops_baseline": (3000, 10000),
            "read_iops_critical": 25000,
            "write_iops_critical": 18000,
            "await_warning": 10,  # ms
            "await_critical": 20,  # ms
            "utilization_warning": 70,  # %
            "utilization_critical": 85,  # %
        },
        ServerType.APPLICATION: {
            "log_write_iops_baseline": (500, 2000),
            "log_write_iops_critical": 5000,
            "await_warning": 5,  # ms
            "await_critical": 15,  # ms
            "utilization_warning": 50,  # %
            "utilization_critical": 70,  # %
        },
        ServerType.CLOB: {
            "read_iops_baseline": (10000, 50000),
            "write_iops_baseline": (5000, 20000),
            "await_warning": 2,  # ms
            "await_critical": 5,  # ms
            "utilization_warning": 60,  # %
            "utilization_critical": 80,  # %
        },
    }

    # CPU thresholds per server type (%)
    CPU_THRESHOLDS = {
        ServerType.DATABASE: {"warning": 60, "critical": 85},
        ServerType.APPLICATION: {"warning": 70, "critical": 90},
        ServerType.CLOB: {"warning": 75, "critical": 90},
        ServerType.HAPROXY: {"warning": 50, "critical": 80},
    }

    # Memory thresholds per server type (%)
    MEMORY_THRESHOLDS = {
        ServerType.DATABASE: {"warning": 80, "critical": 85},
        ServerType.APPLICATION: {"warning": 85, "critical": 90},
        ServerType.CLOB: {"warning": 90, "critical": 95},
    }

    def __init__(self, prometheus_url: Optional[str] = None, use_ssh: bool = False):
        self.prometheus = PrometheusClient(prometheus_url or "http://localhost:9090")
        self.use_ssh = use_ssh or os.getenv("USE_SSH_MONITORING", "false").lower() == "true"
        self.ssh_helper = get_ssh_helper() if SSH_AVAILABLE and self.use_ssh else None

    def check_disk_usage(self, server: str, server_type: ServerType) -> List[MetricResult]:
        """Check disk usage for a server"""
        results = []
        thresholds = self.DISK_THRESHOLDS.get(server_type, [])

        for threshold in thresholds:
            # Query Prometheus for disk usage
            query = f'''
                (1 - (node_filesystem_avail_bytes{{instance=~"{server}.*",mountpoint="{threshold.partition}"}} /
                node_filesystem_size_bytes{{instance=~"{server}.*",mountpoint="{threshold.partition}"}})) * 100
            '''

            response = self.prometheus.query(query)

            if response.get("status") == "success" and response.get("data", {}).get("result"):
                result_data = response["data"]["result"][0]
                used_percent = float(result_data["value"][1])
                free_percent = 100 - used_percent

                # Determine alert level
                if free_percent < threshold.critical_percent:
                    status = AlertLevel.CRITICAL
                    message = f"🔴 CRITICAL: {threshold.description} has only {free_percent:.1f}% free (threshold: >{threshold.critical_percent}%)"
                elif free_percent < threshold.warning_percent:
                    status = AlertLevel.WARNING
                    message = f"🟡 WARNING: {threshold.description} has {free_percent:.1f}% free (threshold: >{threshold.warning_percent}%)"
                else:
                    status = AlertLevel.OK
                    message = f"✅ OK: {threshold.description} has {free_percent:.1f}% free"

                results.append(MetricResult(
                    metric_name=f"disk_usage_{threshold.partition}",
                    current_value=free_percent,
                    threshold_value=threshold.warning_percent,
                    unit="%",
                    status=status,
                    message=message,
                    server=server
                ))
            else:
                # No data available
                results.append(MetricResult(
                    metric_name=f"disk_usage_{threshold.partition}",
                    current_value=0,
                    threshold_value=threshold.warning_percent,
                    unit="%",
                    status=AlertLevel.WARNING,
                    message=f"⚠️  No Prometheus data for {threshold.description} on {server}",
                    server=server
                ))

        return results

    def check_disk_usage_ssh(self, server: str, server_type: ServerType) -> List[MetricResult]:
        """Check disk usage via SSH (fallback when Prometheus unavailable)"""
        results = []

        if not self.ssh_helper:
            logger.warning("SSH helper not available")
            return results

        thresholds = self.DISK_THRESHOLDS.get(server_type, [])

        for threshold in thresholds:
            disk_info = self.ssh_helper.check_disk_usage(server, threshold.partition)

            if disk_info:
                free_percent = 100 - disk_info["use_percent"]

                # Determine alert level
                if free_percent < threshold.critical_percent:
                    status = AlertLevel.CRITICAL
                    message = f"🔴 CRITICAL: {threshold.description} has only {free_percent:.1f}% free (threshold: >{threshold.critical_percent}%)"
                elif free_percent < threshold.warning_percent:
                    status = AlertLevel.WARNING
                    message = f"🟡 WARNING: {threshold.description} has {free_percent:.1f}% free (threshold: >{threshold.warning_percent}%)"
                else:
                    status = AlertLevel.OK
                    message = f"✅ OK: {threshold.description} has {free_percent:.1f}% free"

                results.append(MetricResult(
                    metric_name=f"disk_usage_{threshold.partition}",
                    current_value=free_percent,
                    threshold_value=threshold.warning_percent,
                    unit="%",
                    status=status,
                    message=message,
                    server=server
                ))
            else:
                results.append(MetricResult(
                    metric_name=f"disk_usage_{threshold.partition}",
                    current_value=0,
                    threshold_value=threshold.warning_percent,
                    unit="%",
                    status=AlertLevel.WARNING,
                    message=f"⚠️  Could not check {threshold.description} on {server} via SSH",
                    server=server
                ))

        return results

    def check_cpu_usage_ssh(self, server: str, server_type: ServerType) -> MetricResult:
        """Check CPU usage via SSH"""
        thresholds = self.CPU_THRESHOLDS.get(server_type, {"warning": 70, "critical": 85})

        if not self.ssh_helper:
            return MetricResult(
                metric_name="cpu_usage",
                current_value=0,
                threshold_value=thresholds["warning"],
                unit="%",
                status=AlertLevel.WARNING,
                message=f"⚠️  SSH helper not available for {server}",
                server=server
            )

        # Get CPU usage using top command
        command = "top -bn1 | grep 'Cpu(s)' | awk '{print $2}' | sed 's/%us,//'"
        result = self.ssh_helper.execute_command(server, command, timeout=10)

        if result["success"] and result["stdout"]:
            try:
                cpu_usage = float(result["stdout"].strip())

                if cpu_usage > thresholds["critical"]:
                    status = AlertLevel.CRITICAL
                    message = f"🔴 CRITICAL: CPU usage is {cpu_usage:.1f}% (threshold: <{thresholds['critical']}%)"
                elif cpu_usage > thresholds["warning"]:
                    status = AlertLevel.WARNING
                    message = f"🟡 WARNING: CPU usage is {cpu_usage:.1f}% (threshold: <{thresholds['warning']}%)"
                else:
                    status = AlertLevel.OK
                    message = f"✅ OK: CPU usage is {cpu_usage:.1f}%"

                return MetricResult(
                    metric_name="cpu_usage",
                    current_value=cpu_usage,
                    threshold_value=thresholds["warning"],
                    unit="%",
                    status=status,
                    message=message,
                    server=server
                )
            except ValueError:
                pass

        return MetricResult(
            metric_name="cpu_usage",
            current_value=0,
            threshold_value=thresholds["warning"],
            unit="%",
            status=AlertLevel.WARNING,
            message=f"⚠️  Could not get CPU data from {server}",
            server=server
        )

    def check_memory_usage_ssh(self, server: str, server_type: ServerType) -> MetricResult:
        """Check memory usage via SSH"""
        thresholds = self.MEMORY_THRESHOLDS.get(server_type, {"warning": 80, "critical": 90})

        if not self.ssh_helper:
            return MetricResult(
                metric_name="memory_usage",
                current_value=0,
                threshold_value=thresholds["warning"],
                unit="%",
                status=AlertLevel.WARNING,
                message=f"⚠️  SSH helper not available for {server}",
                server=server
            )

        mem_info = self.ssh_helper.get_memory_info(server)

        if mem_info:
            mem_usage = mem_info["used_percent"]

            if mem_usage > thresholds["critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Memory usage is {mem_usage:.1f}% (threshold: <{thresholds['critical']}%)"
            elif mem_usage > thresholds["warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: Memory usage is {mem_usage:.1f}% (threshold: <{thresholds['warning']}%)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: Memory usage is {mem_usage:.1f}%"

            return MetricResult(
                metric_name="memory_usage",
                current_value=mem_usage,
                threshold_value=thresholds["warning"],
                unit="%",
                status=status,
                message=message,
                server=server
            )

        return MetricResult(
            metric_name="memory_usage",
            current_value=0,
            threshold_value=thresholds["warning"],
            unit="%",
            status=AlertLevel.WARNING,
            message=f"⚠️  Could not get memory data from {server}",
            server=server
        )

    def check_network_latency(self, source_region: str, dest_region: str) -> MetricResult:
        """Check inter-region network latency"""
        threshold_key = tuple(sorted([source_region, dest_region]))
        thresholds = self.NETWORK_LATENCY_THRESHOLDS.get(threshold_key, {"warning": 100, "critical": 150})

        # Query Prometheus for ping latency
        query = f'ping_rtt_ms{{source="{source_region}",destination="{dest_region}"}}'
        response = self.prometheus.query(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            latency_ms = float(result_data["value"][1])

            if latency_ms > thresholds["critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: {source_region} ↔ {dest_region} latency is {latency_ms:.1f}ms (threshold: <{thresholds['critical']}ms)"
            elif latency_ms > thresholds["warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: {source_region} ↔ {dest_region} latency is {latency_ms:.1f}ms (threshold: <{thresholds['warning']}ms)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: {source_region} ↔ {dest_region} latency is {latency_ms:.1f}ms"

            return MetricResult(
                metric_name=f"network_latency_{source_region}_{dest_region}",
                current_value=latency_ms,
                threshold_value=thresholds["warning"],
                unit="ms",
                status=status,
                message=message
            )
        else:
            return MetricResult(
                metric_name=f"network_latency_{source_region}_{dest_region}",
                current_value=0,
                threshold_value=thresholds["warning"],
                unit="ms",
                status=AlertLevel.WARNING,
                message=f"⚠️  No latency data available for {source_region} ↔ {dest_region}",
            )

    def check_disk_iops(self, server: str, server_type: ServerType) -> List[MetricResult]:
        """Check disk IOPS for a server"""
        results = []
        thresholds = self.IOPS_THRESHOLDS.get(server_type, {})

        if not thresholds:
            return results

        # Check read IOPS
        query = f'rate(node_disk_reads_completed_total{{instance=~"{server}.*",device=~"sd.*"}}[5m])'
        response = self.prometheus.query(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            read_iops = float(result_data["value"][1])

            critical_threshold = thresholds.get("read_iops_critical", 0)
            baseline_min, baseline_max = thresholds.get("read_iops_baseline", (0, 0))

            if read_iops > critical_threshold:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Read IOPS is {read_iops:.0f} (threshold: <{critical_threshold})"
            elif read_iops > baseline_max:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: Read IOPS is {read_iops:.0f} (baseline: {baseline_min}-{baseline_max})"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: Read IOPS is {read_iops:.0f} (baseline: {baseline_min}-{baseline_max})"

            results.append(MetricResult(
                metric_name="disk_read_iops",
                current_value=read_iops,
                threshold_value=critical_threshold,
                unit="IOPS",
                status=status,
                message=message,
                server=server
            ))

        # Check await time
        query = f'rate(node_disk_io_time_weighted_seconds_total{{instance=~"{server}.*"}}[5m]) / rate(node_disk_reads_completed_total{{instance=~"{server}.*"}}[5m]) * 1000'
        response = self.prometheus.query(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            await_ms = float(result_data["value"][1])

            await_critical = thresholds.get("await_critical", 20)
            await_warning = thresholds.get("await_warning", 10)

            if await_ms > await_critical:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Disk await time is {await_ms:.1f}ms (threshold: <{await_critical}ms)"
            elif await_ms > await_warning:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: Disk await time is {await_ms:.1f}ms (threshold: <{await_warning}ms)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: Disk await time is {await_ms:.1f}ms"

            results.append(MetricResult(
                metric_name="disk_await_time",
                current_value=await_ms,
                threshold_value=await_warning,
                unit="ms",
                status=status,
                message=message,
                server=server
            ))

        # Check I/O utilization
        query = f'rate(node_disk_io_time_seconds_total{{instance=~"{server}.*"}}[5m]) * 100'
        response = self.prometheus.query(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            io_util = float(result_data["value"][1])

            util_critical = thresholds.get("utilization_critical", 85)
            util_warning = thresholds.get("utilization_warning", 70)

            if io_util > util_critical:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Disk I/O utilization is {io_util:.1f}% (threshold: <{util_critical}%)"
            elif io_util > util_warning:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: Disk I/O utilization is {io_util:.1f}% (threshold: <{util_warning}%)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: Disk I/O utilization is {io_util:.1f}%"

            results.append(MetricResult(
                metric_name="disk_io_utilization",
                current_value=io_util,
                threshold_value=util_warning,
                unit="%",
                status=status,
                message=message,
                server=server
            ))

        return results

    def check_cpu_usage(self, server: str, server_type: ServerType) -> MetricResult:
        """Check CPU usage for a server"""
        thresholds = self.CPU_THRESHOLDS.get(server_type, {"warning": 70, "critical": 85})

        # Query Prometheus for CPU usage
        query = f'100 - (avg by (instance) (irate(node_cpu_seconds_total{{mode="idle",instance=~"{server}.*"}}[5m])) * 100)'
        response = self.prometheus.query(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            cpu_usage = float(result_data["value"][1])

            if cpu_usage > thresholds["critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: CPU usage is {cpu_usage:.1f}% (threshold: <{thresholds['critical']}%)"
            elif cpu_usage > thresholds["warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: CPU usage is {cpu_usage:.1f}% (threshold: <{thresholds['warning']}%)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: CPU usage is {cpu_usage:.1f}%"

            return MetricResult(
                metric_name="cpu_usage",
                current_value=cpu_usage,
                threshold_value=thresholds["warning"],
                unit="%",
                status=status,
                message=message,
                server=server
            )
        else:
            return MetricResult(
                metric_name="cpu_usage",
                current_value=0,
                threshold_value=thresholds["warning"],
                unit="%",
                status=AlertLevel.WARNING,
                message=f"⚠️  No CPU data available for {server}",
                server=server
            )

    def check_memory_usage(self, server: str, server_type: ServerType) -> MetricResult:
        """Check memory usage for a server"""
        thresholds = self.MEMORY_THRESHOLDS.get(server_type, {"warning": 80, "critical": 90})

        # Query Prometheus for memory usage
        query = f'(1 - (node_memory_MemAvailable_bytes{{instance=~"{server}.*"}} / node_memory_MemTotal_bytes{{instance=~"{server}.*"}})) * 100'
        response = self.prometheus.query(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            mem_usage = float(result_data["value"][1])

            if mem_usage > thresholds["critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Memory usage is {mem_usage:.1f}% (threshold: <{thresholds['critical']}%)"
            elif mem_usage > thresholds["warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: Memory usage is {mem_usage:.1f}% (threshold: <{thresholds['warning']}%)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: Memory usage is {mem_usage:.1f}%"

            return MetricResult(
                metric_name="memory_usage",
                current_value=mem_usage,
                threshold_value=thresholds["warning"],
                unit="%",
                status=status,
                message=message,
                server=server
            )
        else:
            return MetricResult(
                metric_name="memory_usage",
                current_value=0,
                threshold_value=thresholds["warning"],
                unit="%",
                status=AlertLevel.WARNING,
                message=f"⚠️  No memory data available for {server}",
                server=server
            )

    def check_swap_usage(self, server: str) -> MetricResult:
        """Check swap usage (should always be 0 for production)"""
        query = f'node_memory_SwapTotal_bytes{{instance=~"{server}.*"}} - node_memory_SwapFree_bytes{{instance=~"{server}.*"}}'
        response = self.prometheus.query(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            swap_used_bytes = float(result_data["value"][1])
            swap_used_mb = swap_used_bytes / (1024 * 1024)

            if swap_used_mb > 0:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Server is swapping! {swap_used_mb:.1f}MB swap in use (threshold: 0 MB)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: No swapping (0 MB swap in use)"

            return MetricResult(
                metric_name="swap_usage",
                current_value=swap_used_mb,
                threshold_value=0,
                unit="MB",
                status=status,
                message=message,
                server=server
            )
        else:
            return MetricResult(
                metric_name="swap_usage",
                current_value=0,
                threshold_value=0,
                unit="MB",
                status=AlertLevel.WARNING,
                message=f"⚠️  No swap data available for {server}",
                server=server
            )

    def comprehensive_server_check(self, server: str, server_type: ServerType) -> Dict[str, Any]:
        """Perform comprehensive infrastructure check for a server"""
        results = {
            "server": server,
            "server_type": server_type.value,
            "checks": {
                "disk_usage": [],
                "disk_iops": [],
                "cpu": None,
                "memory": None,
                "swap": None,
            },
            "overall_status": AlertLevel.OK.value,
            "critical_count": 0,
            "warning_count": 0,
        }

        # Disk usage checks
        disk_results = self.check_disk_usage(server, server_type)
        results["checks"]["disk_usage"] = [
            {
                "metric": r.metric_name,
                "value": r.current_value,
                "threshold": r.threshold_value,
                "unit": r.unit,
                "status": r.status.value,
                "message": r.message
            }
            for r in disk_results
        ]

        # Disk IOPS checks
        iops_results = self.check_disk_iops(server, server_type)
        results["checks"]["disk_iops"] = [
            {
                "metric": r.metric_name,
                "value": r.current_value,
                "threshold": r.threshold_value,
                "unit": r.unit,
                "status": r.status.value,
                "message": r.message
            }
            for r in iops_results
        ]

        # CPU check
        cpu_result = self.check_cpu_usage(server, server_type)
        results["checks"]["cpu"] = {
            "value": cpu_result.current_value,
            "threshold": cpu_result.threshold_value,
            "unit": cpu_result.unit,
            "status": cpu_result.status.value,
            "message": cpu_result.message
        }

        # Memory check
        mem_result = self.check_memory_usage(server, server_type)
        results["checks"]["memory"] = {
            "value": mem_result.current_value,
            "threshold": mem_result.threshold_value,
            "unit": mem_result.unit,
            "status": mem_result.status.value,
            "message": mem_result.message
        }

        # Swap check
        swap_result = self.check_swap_usage(server)
        results["checks"]["swap"] = {
            "value": swap_result.current_value,
            "threshold": swap_result.threshold_value,
            "unit": swap_result.unit,
            "status": swap_result.status.value,
            "message": swap_result.message
        }

        # Count alerts
        all_results = (
            disk_results + iops_results +
            [cpu_result, mem_result, swap_result]
        )

        for result in all_results:
            if result.status == AlertLevel.CRITICAL:
                results["critical_count"] += 1
                results["overall_status"] = AlertLevel.CRITICAL.value
            elif result.status == AlertLevel.WARNING and results["overall_status"] != AlertLevel.CRITICAL.value:
                results["warning_count"] += 1
                results["overall_status"] = AlertLevel.WARNING.value

        return results
