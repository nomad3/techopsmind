"""
JBoss/JVM Monitoring Module

Provides comprehensive JBoss application server and JVM monitoring:
- JVM heap memory monitoring
- Garbage collection statistics
- Thread pool health
- Connection pool monitoring
- Cache performance (Infinispan/EHCache)
- Deployment status

Integrates with Prometheus JVM exporter and JBoss metrics.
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
class JVMConfig:
    """Expected JVM configuration"""
    xms_gb: int = 8
    xmx_gb: int = 16
    max_metaspace_mb: int = 512
    new_ratio: int = 2  # Young:Old = 1:2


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


class JBossMonitoring:
    """JBoss and JVM monitoring class"""

    # Heap usage thresholds (% of Xmx)
    HEAP_THRESHOLDS = {
        "heap_warning": 80,
        "heap_critical": 90,
        "old_gen_warning": 70,
        "old_gen_critical": 85,
        "young_gen_warning": 80,
        "young_gen_critical": 90,
        "metaspace_warning": 80,
        "metaspace_critical": 95,
    }

    # GC thresholds
    GC_THRESHOLDS = {
        "minor_gc_freq_warning": 10,  # per minute
        "minor_gc_freq_critical": 30,  # per minute
        "minor_gc_duration_warning": 100,  # ms p95
        "minor_gc_duration_critical": 200,  # ms p95
        "full_gc_freq_warning": 1,  # per hour
        "full_gc_freq_critical": 5,  # per hour
        "full_gc_duration_warning": 2000,  # ms p95
        "full_gc_duration_critical": 5000,  # ms p95
        "gc_time_ratio_warning": 5,  # %
        "gc_time_ratio_critical": 10,  # %
    }

    # Thread pool thresholds
    THREAD_POOL_THRESHOLDS = {
        "http-executor": {
            "max_threads": 300,
            "active_warning": 200,
            "active_critical": 280,
            "queue_warning": 50,
            "queue_critical": 200,
        },
        "default": {
            "max_threads": 100,
            "active_warning": 80,
            "active_critical": 95,
            "queue_warning": 20,
            "queue_critical": 80,
        },
        "ejb": {
            "max_threads": 200,
            "active_warning": 150,
            "active_critical": 190,
            "queue_warning": 30,
            "queue_critical": 100,
        },
    }

    # Connection pool thresholds
    CONNECTION_POOL_THRESHOLDS = {
        "FXI-DB": {
            "max_connections": 100,
            "active_warning": 80,
            "active_critical": 95,
            "wait_time_warning": 50,  # ms
            "wait_time_critical": 200,  # ms
        },
        "Adapter": {
            "max_connections": 50,
            "active_warning": 40,
            "active_critical": 48,
        },
    }

    # Cache hit ratio thresholds (%)
    CACHE_THRESHOLDS = {
        "rate_cache": {"warning": 90, "critical": 70},
        "quote_cache": {"warning": 85, "critical": 60},
        "reference_data_cache": {"warning": 95, "critical": 80},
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

    def check_heap_usage(self, server: str) -> List[MetricResult]:
        """Check JVM heap memory usage"""
        results = []

        # Overall heap usage
        query = f'(jvm_memory_used_bytes{{area="heap",instance=~"{server}.*"}} / jvm_memory_max_bytes{{area="heap",instance=~"{server}.*"}}) * 100'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            heap_usage = float(result_data["value"][1])

            if heap_usage > self.HEAP_THRESHOLDS["heap_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Heap usage is {heap_usage:.1f}% (threshold: <{self.HEAP_THRESHOLDS['heap_critical']}%)"
            elif heap_usage > self.HEAP_THRESHOLDS["heap_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: Heap usage is {heap_usage:.1f}% (threshold: <{self.HEAP_THRESHOLDS['heap_warning']}%)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: Heap usage is {heap_usage:.1f}%"

            results.append(MetricResult(
                metric_name="jvm_heap_usage",
                current_value=heap_usage,
                threshold_value=self.HEAP_THRESHOLDS["heap_warning"],
                unit="%",
                status=status,
                message=message,
                server=server
            ))

        # Metaspace usage
        query = f'(jvm_memory_used_bytes{{area="nonheap",id="Metaspace",instance=~"{server}.*"}} / jvm_memory_max_bytes{{area="nonheap",id="Metaspace",instance=~"{server}.*"}}) * 100'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            metaspace_usage = float(result_data["value"][1])

            if metaspace_usage > self.HEAP_THRESHOLDS["metaspace_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Metaspace usage is {metaspace_usage:.1f}% (threshold: <{self.HEAP_THRESHOLDS['metaspace_critical']}%)"
            elif metaspace_usage > self.HEAP_THRESHOLDS["metaspace_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: Metaspace usage is {metaspace_usage:.1f}% (threshold: <{self.HEAP_THRESHOLDS['metaspace_warning']}%)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: Metaspace usage is {metaspace_usage:.1f}%"

            results.append(MetricResult(
                metric_name="jvm_metaspace_usage",
                current_value=metaspace_usage,
                threshold_value=self.HEAP_THRESHOLDS["metaspace_warning"],
                unit="%",
                status=status,
                message=message,
                server=server
            ))

        return results

    def check_gc_performance(self, server: str) -> List[MetricResult]:
        """Check garbage collection performance"""
        results = []

        # Minor GC frequency (per minute)
        query = f'rate(jvm_gc_collection_seconds_count{{gc="PS Scavenge",instance=~"{server}.*"}}[5m]) * 60'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            minor_gc_freq = float(result_data["value"][1])

            if minor_gc_freq > self.GC_THRESHOLDS["minor_gc_freq_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Minor GC frequency is {minor_gc_freq:.1f}/min (threshold: <{self.GC_THRESHOLDS['minor_gc_freq_critical']}/min)"
            elif minor_gc_freq > self.GC_THRESHOLDS["minor_gc_freq_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: Minor GC frequency is {minor_gc_freq:.1f}/min (threshold: <{self.GC_THRESHOLDS['minor_gc_freq_warning']}/min)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: Minor GC frequency is {minor_gc_freq:.1f}/min"

            results.append(MetricResult(
                metric_name="minor_gc_frequency",
                current_value=minor_gc_freq,
                threshold_value=self.GC_THRESHOLDS["minor_gc_freq_warning"],
                unit="per minute",
                status=status,
                message=message,
                server=server
            ))

        # Full GC frequency (per hour)
        query = f'rate(jvm_gc_collection_seconds_count{{gc="PS MarkSweep",instance=~"{server}.*"}}[5m]) * 3600'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            full_gc_freq = float(result_data["value"][1])

            if full_gc_freq > self.GC_THRESHOLDS["full_gc_freq_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Full GC frequency is {full_gc_freq:.1f}/hour (threshold: <{self.GC_THRESHOLDS['full_gc_freq_critical']}/hour)"
            elif full_gc_freq > self.GC_THRESHOLDS["full_gc_freq_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: Full GC frequency is {full_gc_freq:.1f}/hour (threshold: <{self.GC_THRESHOLDS['full_gc_freq_warning']}/hour)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: Full GC frequency is {full_gc_freq:.1f}/hour"

            results.append(MetricResult(
                metric_name="full_gc_frequency",
                current_value=full_gc_freq,
                threshold_value=self.GC_THRESHOLDS["full_gc_freq_warning"],
                unit="per hour",
                status=status,
                message=message,
                server=server
            ))

        # GC time ratio
        query = f'rate(jvm_gc_collection_seconds_sum{{instance=~"{server}.*"}}[5m]) / rate(process_cpu_seconds_total{{instance=~"{server}.*"}}[5m]) * 100'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            gc_time_ratio = float(result_data["value"][1])

            if gc_time_ratio > self.GC_THRESHOLDS["gc_time_ratio_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: GC time ratio is {gc_time_ratio:.1f}% (threshold: <{self.GC_THRESHOLDS['gc_time_ratio_critical']}%)"
            elif gc_time_ratio > self.GC_THRESHOLDS["gc_time_ratio_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: GC time ratio is {gc_time_ratio:.1f}% (threshold: <{self.GC_THRESHOLDS['gc_time_ratio_warning']}%)"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: GC time ratio is {gc_time_ratio:.1f}%"

            results.append(MetricResult(
                metric_name="gc_time_ratio",
                current_value=gc_time_ratio,
                threshold_value=self.GC_THRESHOLDS["gc_time_ratio_warning"],
                unit="%",
                status=status,
                message=message,
                server=server
            ))

        return results

    def check_thread_pools(self, server: str) -> List[MetricResult]:
        """Check JBoss thread pool health"""
        results = []

        for pool_name, thresholds in self.THREAD_POOL_THRESHOLDS.items():
            # Active threads
            query = f'jboss_undertow_active_threads{{pool="{pool_name}",instance=~"{server}.*"}}'
            response = self._query_prometheus(query)

            if response.get("status") == "success" and response.get("data", {}).get("result"):
                result_data = response["data"]["result"][0]
                active_threads = float(result_data["value"][1])
                max_threads = thresholds["max_threads"]

                if active_threads > thresholds["active_critical"]:
                    status = AlertLevel.CRITICAL
                    message = f"🔴 CRITICAL: {pool_name} has {active_threads:.0f}/{max_threads} active threads (threshold: <{thresholds['active_critical']})"
                elif active_threads > thresholds["active_warning"]:
                    status = AlertLevel.WARNING
                    message = f"🟡 WARNING: {pool_name} has {active_threads:.0f}/{max_threads} active threads (threshold: <{thresholds['active_warning']})"
                else:
                    status = AlertLevel.OK
                    message = f"✅ OK: {pool_name} has {active_threads:.0f}/{max_threads} active threads"

                results.append(MetricResult(
                    metric_name=f"thread_pool_{pool_name}_active",
                    current_value=active_threads,
                    threshold_value=thresholds["active_warning"],
                    unit="threads",
                    status=status,
                    message=message,
                    server=server
                ))

            # Queue depth
            query = f'jboss_undertow_queue_depth{{pool="{pool_name}",instance=~"{server}.*"}}'
            response = self._query_prometheus(query)

            if response.get("status") == "success" and response.get("data", {}).get("result"):
                result_data = response["data"]["result"][0]
                queue_depth = float(result_data["value"][1])

                if queue_depth > thresholds["queue_critical"]:
                    status = AlertLevel.CRITICAL
                    message = f"🔴 CRITICAL: {pool_name} queue depth is {queue_depth:.0f} (threshold: <{thresholds['queue_critical']})"
                elif queue_depth > thresholds["queue_warning"]:
                    status = AlertLevel.WARNING
                    message = f"🟡 WARNING: {pool_name} queue depth is {queue_depth:.0f} (threshold: <{thresholds['queue_warning']})"
                else:
                    status = AlertLevel.OK
                    message = f"✅ OK: {pool_name} queue depth is {queue_depth:.0f}"

                results.append(MetricResult(
                    metric_name=f"thread_pool_{pool_name}_queue",
                    current_value=queue_depth,
                    threshold_value=thresholds["queue_warning"],
                    unit="tasks",
                    status=status,
                    message=message,
                    server=server
                ))

        return results

    def check_connection_pools(self, server: str) -> List[MetricResult]:
        """Check datasource connection pools"""
        results = []

        for pool_name, thresholds in self.CONNECTION_POOL_THRESHOLDS.items():
            # Active connections
            query = f'jboss_datasource_active_connections{{datasource="{pool_name}",instance=~"{server}.*"}}'
            response = self._query_prometheus(query)

            if response.get("status") == "success" and response.get("data", {}).get("result"):
                result_data = response["data"]["result"][0]
                active_conns = float(result_data["value"][1])
                max_conns = thresholds["max_connections"]

                if active_conns > thresholds["active_critical"]:
                    status = AlertLevel.CRITICAL
                    message = f"🔴 CRITICAL: {pool_name} has {active_conns:.0f}/{max_conns} active connections (threshold: <{thresholds['active_critical']})"
                elif active_conns > thresholds["active_warning"]:
                    status = AlertLevel.WARNING
                    message = f"🟡 WARNING: {pool_name} has {active_conns:.0f}/{max_conns} active connections (threshold: <{thresholds['active_warning']})"
                else:
                    status = AlertLevel.OK
                    message = f"✅ OK: {pool_name} has {active_conns:.0f}/{max_conns} active connections"

                results.append(MetricResult(
                    metric_name=f"connection_pool_{pool_name}_active",
                    current_value=active_conns,
                    threshold_value=thresholds["active_warning"],
                    unit="connections",
                    status=status,
                    message=message,
                    server=server
                ))

        return results

    def check_cache_performance(self, server: str) -> List[MetricResult]:
        """Check cache hit ratios"""
        results = []

        for cache_name, thresholds in self.CACHE_THRESHOLDS.items():
            # Cache hit ratio
            query = f'(rate(jboss_cache_hits_total{{cache="{cache_name}",instance=~"{server}.*"}}[5m]) / (rate(jboss_cache_hits_total{{cache="{cache_name}",instance=~"{server}.*"}}[5m]) + rate(jboss_cache_misses_total{{cache="{cache_name}",instance=~"{server}.*"}}[5m]))) * 100'
            response = self._query_prometheus(query)

            if response.get("status") == "success" and response.get("data", {}).get("result"):
                result_data = response["data"]["result"][0]
                hit_ratio = float(result_data["value"][1])

                if hit_ratio < thresholds["critical"]:
                    status = AlertLevel.CRITICAL
                    message = f"🔴 CRITICAL: {cache_name} hit ratio is {hit_ratio:.1f}% (threshold: >{thresholds['critical']}%)"
                elif hit_ratio < thresholds["warning"]:
                    status = AlertLevel.WARNING
                    message = f"🟡 WARNING: {cache_name} hit ratio is {hit_ratio:.1f}% (threshold: >{thresholds['warning']}%)"
                else:
                    status = AlertLevel.OK
                    message = f"✅ OK: {cache_name} hit ratio is {hit_ratio:.1f}%"

                results.append(MetricResult(
                    metric_name=f"cache_{cache_name}_hit_ratio",
                    current_value=hit_ratio,
                    threshold_value=thresholds["warning"],
                    unit="%",
                    status=status,
                    message=message,
                    server=server
                ))

        return results

    def check_thread_deadlocks(self, server: str) -> MetricResult:
        """Check for thread deadlocks"""
        query = f'jvm_threads_deadlocked{{instance=~"{server}.*"}}'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            deadlocked_threads = float(result_data["value"][1])

            if deadlocked_threads > 0:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: {deadlocked_threads:.0f} deadlocked threads detected!"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: No thread deadlocks detected"

            return MetricResult(
                metric_name="thread_deadlocks",
                current_value=deadlocked_threads,
                threshold_value=0,
                unit="threads",
                status=status,
                message=message,
                server=server
            )
        else:
            return MetricResult(
                metric_name="thread_deadlocks",
                current_value=0,
                threshold_value=0,
                unit="threads",
                status=AlertLevel.WARNING,
                message=f"⚠️  No deadlock data available for {server}",
                server=server
            )

    def comprehensive_jboss_check(self, server: str) -> Dict[str, Any]:
        """Perform comprehensive JBoss/JVM health check"""
        results = {
            "server": server,
            "checks": {
                "heap": [],
                "gc": [],
                "thread_pools": [],
                "connection_pools": [],
                "caches": [],
                "deadlocks": None,
            },
            "overall_status": AlertLevel.OK.value,
            "critical_count": 0,
            "warning_count": 0,
        }

        # Heap checks
        heap_results = self.check_heap_usage(server)
        results["checks"]["heap"] = [
            {
                "metric": r.metric_name,
                "value": r.current_value,
                "threshold": r.threshold_value,
                "unit": r.unit,
                "status": r.status.value,
                "message": r.message
            }
            for r in heap_results
        ]

        # GC checks
        gc_results = self.check_gc_performance(server)
        results["checks"]["gc"] = [
            {
                "metric": r.metric_name,
                "value": r.current_value,
                "threshold": r.threshold_value,
                "unit": r.unit,
                "status": r.status.value,
                "message": r.message
            }
            for r in gc_results
        ]

        # Thread pool checks
        thread_pool_results = self.check_thread_pools(server)
        results["checks"]["thread_pools"] = [
            {
                "metric": r.metric_name,
                "value": r.current_value,
                "threshold": r.threshold_value,
                "unit": r.unit,
                "status": r.status.value,
                "message": r.message
            }
            for r in thread_pool_results
        ]

        # Connection pool checks
        conn_pool_results = self.check_connection_pools(server)
        results["checks"]["connection_pools"] = [
            {
                "metric": r.metric_name,
                "value": r.current_value,
                "threshold": r.threshold_value,
                "unit": r.unit,
                "status": r.status.value,
                "message": r.message
            }
            for r in conn_pool_results
        ]

        # Cache checks
        cache_results = self.check_cache_performance(server)
        results["checks"]["caches"] = [
            {
                "metric": r.metric_name,
                "value": r.current_value,
                "threshold": r.threshold_value,
                "unit": r.unit,
                "status": r.status.value,
                "message": r.message
            }
            for r in cache_results
        ]

        # Deadlock check
        deadlock_result = self.check_thread_deadlocks(server)
        results["checks"]["deadlocks"] = {
            "value": deadlock_result.current_value,
            "status": deadlock_result.status.value,
            "message": deadlock_result.message
        }

        # Count alerts
        all_results = (
            heap_results + gc_results + thread_pool_results +
            conn_pool_results + cache_results + [deadlock_result]
        )

        for result in all_results:
            if result.status == AlertLevel.CRITICAL:
                results["critical_count"] += 1
                results["overall_status"] = AlertLevel.CRITICAL.value
            elif result.status == AlertLevel.WARNING and results["overall_status"] != AlertLevel.CRITICAL.value:
                results["warning_count"] += 1
                results["overall_status"] = AlertLevel.WARNING.value

        return results
