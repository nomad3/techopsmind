"""
Integral Monitoring Thresholds
Extracted from various *_monitoring.py files in opsmind/

Provides company-specific thresholds for health checks
"""
from typing import Dict


class IntegralMonitoringConfig:
    """
    Integral-specific monitoring thresholds

    These values are from production runbooks and operational experience
    """

    def get_thresholds(self) -> Dict[str, float]:
        """
        Get all monitoring thresholds

        Returns:
            Dict with threshold values for various metrics
        """
        return {
            # Database (Oracle)
            "db_cpu_warning": 60,
            "db_cpu_critical": 80,
            "db_memory_warning": 80,
            "db_memory_critical": 90,
            "db_replication_lag_warning": 5,     # seconds (local)
            "db_replication_lag_critical": 90,   # seconds (cross-region)
            "db_connections_warning": 80,        # % of max
            "db_connections_critical": 95,

            # Application (JBoss)
            "jvm_heap_warning": 80,              # % heap usage
            "jvm_heap_critical": 90,
            "full_gc_per_hour_warning": 1,       # Full GC count per hour
            "full_gc_per_hour_critical": 5,
            "thread_count_warning": 500,
            "thread_count_critical": 800,

            # CLOB Servers
            "clob_disk_iops_await_warning": 2,   # ms (NVMe SSD)
            "clob_disk_iops_await_critical": 5,
            "clob_disk_usage_warning": 75,       # %
            "clob_disk_usage_critical": 85,

            # HAProxy
            "haproxy_session_warning": 80,       # % utilization
            "haproxy_session_critical": 95,
            "haproxy_backend_down_critical": 1,  # Any backend down is critical

            # Messaging
            "messaging_queue_depth_warning": 1000,
            "messaging_queue_depth_critical": 5000,
            "messaging_consumer_lag_warning": 100,
            "messaging_consumer_lag_critical": 500,

            # Generic (Infrastructure)
            "cpu_warning": 75,
            "cpu_critical": 85,
            "memory_warning": 80,
            "memory_critical": 90,
            "disk_warning": 75,
            "disk_critical": 85,
            "load_avg_warning": 10,              # 1-minute load average
            "load_avg_critical": 20,

            # Network
            "network_packet_loss_warning": 1,    # %
            "network_packet_loss_critical": 5,
            "network_latency_warning": 100,      # ms
            "network_latency_critical": 500,

            # Trading-specific (for future implementation)
            "fix_session_disconnected_critical": 1,  # Any FIX session down
            "oms_order_lag_warning": 1000,       # ms
            "oms_order_lag_critical": 5000,
            "market_data_lag_warning": 500,      # ms
            "market_data_lag_critical": 2000,
        }

    def get_threshold(self, metric_name: str) -> float:
        """
        Get specific threshold by name

        Args:
            metric_name: Threshold name (e.g., "cpu_warning")

        Returns:
            Threshold value or 0 if not found
        """
        thresholds = self.get_thresholds()
        return thresholds.get(metric_name, 0)

    def get_cpu_thresholds(self) -> Dict[str, float]:
        """Get CPU-related thresholds"""
        all_thresholds = self.get_thresholds()
        return {
            k: v for k, v in all_thresholds.items()
            if 'cpu' in k.lower()
        }

    def get_memory_thresholds(self) -> Dict[str, float]:
        """Get memory-related thresholds"""
        all_thresholds = self.get_thresholds()
        return {
            k: v for k, v in all_thresholds.items()
            if 'memory' in k.lower() or 'heap' in k.lower()
        }
