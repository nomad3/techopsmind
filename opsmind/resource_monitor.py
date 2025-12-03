"""
Resource Monitoring Module
Tracks memory, CPU, and other system resources for the MCP server
"""
import psutil
import gc
import os
from typing import Dict
from datetime import datetime
from .utils import logger


class ResourceMonitor:
    """Monitor MCP server resource usage"""

    def __init__(self, memory_threshold_mb: float = 2000):
        """
        Initialize resource monitor

        Args:
            memory_threshold_mb: Memory threshold in MB (default: 2GB)
        """
        self.enabled = False
        self.process = None
        self.baseline_memory = 0
        self.memory_threshold_mb = memory_threshold_mb

        try:
            self.process = psutil.Process(os.getpid())
            self.baseline_memory = self.get_memory_mb()
            self.enabled = True
            logger.info(f"Resource monitor initialized (baseline: {self.baseline_memory:.1f}MB, threshold: {memory_threshold_mb}MB)")
        except Exception as e:
            logger.warning(f"Resource monitoring disabled: {e}")
            self.enabled = False

    def get_memory_mb(self) -> float:
        """Get current memory usage in MB"""
        if not self.enabled:
            return 0.0
        try:
            return self.process.memory_info().rss / 1024 / 1024
        except:
            return 0.0

    def get_memory_percent(self) -> float:
        """Get memory usage as percentage of system RAM"""
        if not self.enabled:
            return 0.0
        try:
            return self.process.memory_percent()
        except:
            return 0.0

    def get_cpu_percent(self) -> float:
        """Get CPU usage percentage"""
        if not self.enabled:
            return 0.0
        try:
            return self.process.cpu_percent(interval=0.1)
        except:
            return 0.0

    def get_num_threads(self) -> int:
        """Get number of threads"""
        if not self.enabled:
            return 0
        try:
            return self.process.num_threads()
        except:
            return 0

    def get_num_fds(self) -> int:
        """Get number of file descriptors (Unix only)"""
        if not self.enabled:
            return 0
        try:
            if hasattr(self.process, 'num_fds'):
                return self.process.num_fds()
            return 0
        except:
            return 0

    def get_stats(self) -> Dict:
        """
        Get comprehensive resource usage stats

        Returns:
            Dictionary with memory, CPU, and other metrics
        """
        if not self.enabled:
            return {
                "enabled": False,
                "error": "Resource monitoring disabled"
            }

        stats = {
            "timestamp": datetime.now().isoformat(),
            "memory_mb": self.get_memory_mb(),
            "memory_percent": self.get_memory_percent(),
            "memory_baseline_mb": self.baseline_memory,
            "memory_growth_mb": self.get_memory_mb() - self.baseline_memory,
            "memory_threshold_mb": self.memory_threshold_mb,
            "cpu_percent": self.get_cpu_percent(),
            "num_threads": self.get_num_threads(),
            "num_fds": self.get_num_fds(),
            "enabled": True
        }

        return stats

    def check_memory_threshold(self) -> Dict:
        """
        Check if memory exceeds threshold and trigger GC if needed

        Returns:
            Dictionary with check results
        """
        if not self.enabled:
            return {"status": "disabled"}

        current_mb = self.get_memory_mb()

        if current_mb > self.memory_threshold_mb:
            logger.warning(
                f"Memory usage HIGH: {current_mb:.1f}MB "
                f"(threshold: {self.memory_threshold_mb}MB)"
            )

            # Trigger garbage collection
            logger.info("Triggering garbage collection...")
            collected = gc.collect()
            after_gc = self.get_memory_mb()
            freed_mb = current_mb - after_gc

            logger.info(
                f"GC complete: freed {freed_mb:.1f}MB "
                f"(collected {collected} objects, now at {after_gc:.1f}MB)"
            )

            return {
                "status": "threshold_exceeded",
                "before_mb": current_mb,
                "after_mb": after_gc,
                "freed_mb": freed_mb,
                "objects_collected": collected,
                "threshold_mb": self.memory_threshold_mb
            }

        return {
            "status": "ok",
            "current_mb": current_mb,
            "threshold_mb": self.memory_threshold_mb,
            "headroom_mb": self.memory_threshold_mb - current_mb
        }

    def log_stats(self):
        """Log current resource stats"""
        if not self.enabled:
            return

        stats = self.get_stats()
        logger.info(
            f"Resource Stats: "
            f"Memory={stats['memory_mb']:.1f}MB "
            f"({stats['memory_percent']:.1f}% of system, "
            f"+{stats['memory_growth_mb']:.1f}MB from baseline) | "
            f"CPU={stats['cpu_percent']:.1f}% | "
            f"Threads={stats['num_threads']} | "
            f"FDs={stats['num_fds']}"
        )

        # Check threshold
        self.check_memory_threshold()

    def get_summary(self) -> str:
        """Get human-readable resource usage summary"""
        if not self.enabled:
            return "Resource monitoring disabled"

        stats = self.get_stats()
        lines = [
            "=" * 60,
            "RESOURCE USAGE SUMMARY",
            "=" * 60,
            f"Memory Usage:    {stats['memory_mb']:.1f} MB ({stats['memory_percent']:.1f}% of system)",
            f"Baseline:        {stats['memory_baseline_mb']:.1f} MB",
            f"Growth:          +{stats['memory_growth_mb']:.1f} MB",
            f"Threshold:       {stats['memory_threshold_mb']:.1f} MB",
            f"CPU Usage:       {stats['cpu_percent']:.1f}%",
            f"Threads:         {stats['num_threads']}",
            f"File Descriptors: {stats['num_fds']}",
            f"Timestamp:       {stats['timestamp']}",
            "=" * 60
        ]

        return "\n".join(lines)


# Global instance
_monitor = None


def get_resource_monitor(memory_threshold_mb: float = 2000) -> ResourceMonitor:
    """
    Get or create global resource monitor instance

    Args:
        memory_threshold_mb: Memory threshold in MB

    Returns:
        ResourceMonitor instance
    """
    global _monitor
    if _monitor is None:
        _monitor = ResourceMonitor(memory_threshold_mb)
    return _monitor
