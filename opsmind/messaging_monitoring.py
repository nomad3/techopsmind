"""
Messaging Infrastructure Monitoring Module

Provides monitoring for:
- IBM MQ Series (queue depths, DLQ, channel status)
- RabbitMQ (queues, alarms, connections)

Integrates with Prometheus exporters for both systems.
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


class MessagingMonitoring:
    """Messaging infrastructure monitoring"""

    # MQ Series thresholds
    MQ_THRESHOLDS = {
        "trade_queue_warning": 1000,
        "trade_queue_critical": 10000,
        "clob_queue_warning": 5000,
        "clob_queue_critical": 50000,
        "dlq_warning": 5,
        "dlq_critical": 10,
    }

    # RabbitMQ thresholds
    RABBITMQ_THRESHOLDS = {
        "queue_depth_warning": 1000,
        "queue_depth_critical": 10000,
        "memory_alarm_warning": 35,  # % of RAM
        "memory_alarm_critical": 38,  # % of RAM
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

    def check_mq_queue_depth(self, region: str, queue_name: str, queue_type: str = "trade") -> MetricResult:
        """Check MQ Series queue depth"""
        warning_threshold = (
            self.MQ_THRESHOLDS["clob_queue_warning"] if queue_type == "clob"
            else self.MQ_THRESHOLDS["trade_queue_warning"]
        )
        critical_threshold = (
            self.MQ_THRESHOLDS["clob_queue_critical"] if queue_type == "clob"
            else self.MQ_THRESHOLDS["trade_queue_critical"]
        )

        query = f'mqseries_queue_depth{{queue="{queue_name}",region="{region}"}}'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            depth = float(result_data["value"][1])

            if depth > critical_threshold:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: Queue {queue_name} has {depth:.0f} messages (threshold: <{critical_threshold})"
            elif depth > warning_threshold:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: Queue {queue_name} has {depth:.0f} messages (threshold: <{warning_threshold})"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: Queue {queue_name} has {depth:.0f} messages"

            return MetricResult(
                metric_name=f"mq_queue_depth_{queue_name}",
                current_value=depth,
                threshold_value=warning_threshold,
                unit="messages",
                status=status,
                message=message
            )
        else:
            return MetricResult(
                metric_name=f"mq_queue_depth_{queue_name}",
                current_value=0,
                threshold_value=warning_threshold,
                unit="messages",
                status=AlertLevel.WARNING,
                message=f"⚠️  No data for queue {queue_name} in {region}"
            )

    def check_mq_dlq(self, region: str) -> MetricResult:
        """Check MQ Series dead letter queue"""
        query = f'mqseries_queue_depth{{queue="SYSTEM.DEAD.LETTER.QUEUE",region="{region}"}}'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            dlq_depth = float(result_data["value"][1])

            if dlq_depth > self.MQ_THRESHOLDS["dlq_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: DLQ has {dlq_depth:.0f} messages (threshold: <{self.MQ_THRESHOLDS['dlq_critical']})"
            elif dlq_depth > self.MQ_THRESHOLDS["dlq_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: DLQ has {dlq_depth:.0f} messages (threshold: <{self.MQ_THRESHOLDS['dlq_warning']})"
            elif dlq_depth == 0:
                status = AlertLevel.OK
                message = f"✅ OK: DLQ is empty"
            else:
                status = AlertLevel.WARNING
                message = f"🟡 DLQ has {dlq_depth:.0f} messages - investigate"

            return MetricResult(
                metric_name="mq_dlq_depth",
                current_value=dlq_depth,
                threshold_value=self.MQ_THRESHOLDS["dlq_warning"],
                unit="messages",
                status=status,
                message=message
            )
        else:
            return MetricResult(
                metric_name="mq_dlq_depth",
                current_value=0,
                threshold_value=self.MQ_THRESHOLDS["dlq_warning"],
                unit="messages",
                status=AlertLevel.WARNING,
                message=f"⚠️  No DLQ data for {region}"
            )

    def check_rabbitmq_queue_depth(self, region: str, queue_name: str) -> MetricResult:
        """Check RabbitMQ queue depth"""
        query = f'rabbitmq_queue_messages{{queue="{queue_name}",region="{region}"}}'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            depth = float(result_data["value"][1])

            if depth > self.RABBITMQ_THRESHOLDS["queue_depth_critical"]:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: RabbitMQ queue {queue_name} has {depth:.0f} messages (threshold: <{self.RABBITMQ_THRESHOLDS['queue_depth_critical']})"
            elif depth > self.RABBITMQ_THRESHOLDS["queue_depth_warning"]:
                status = AlertLevel.WARNING
                message = f"🟡 WARNING: RabbitMQ queue {queue_name} has {depth:.0f} messages (threshold: <{self.RABBITMQ_THRESHOLDS['queue_depth_warning']})"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: RabbitMQ queue {queue_name} has {depth:.0f} messages"

            return MetricResult(
                metric_name=f"rabbitmq_queue_depth_{queue_name}",
                current_value=depth,
                threshold_value=self.RABBITMQ_THRESHOLDS["queue_depth_warning"],
                unit="messages",
                status=status,
                message=message
            )
        else:
            return MetricResult(
                metric_name=f"rabbitmq_queue_depth_{queue_name}",
                current_value=0,
                threshold_value=self.RABBITMQ_THRESHOLDS["queue_depth_warning"],
                unit="messages",
                status=AlertLevel.WARNING,
                message=f"⚠️  No data for RabbitMQ queue {queue_name} in {region}"
            )

    def check_rabbitmq_alarms(self, region: str) -> List[MetricResult]:
        """Check RabbitMQ alarms"""
        results = []

        # Memory alarm
        query = f'rabbitmq_node_mem_alarm{{region="{region}"}}'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            alarm_status = float(result_data["value"][1])

            if alarm_status > 0:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: RabbitMQ memory alarm is TRIGGERED in {region}"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: RabbitMQ memory alarm is NOT triggered"

            results.append(MetricResult(
                metric_name="rabbitmq_memory_alarm",
                current_value=alarm_status,
                threshold_value=0,
                unit="alarm",
                status=status,
                message=message
            ))

        # Disk alarm
        query = f'rabbitmq_node_disk_free_alarm{{region="{region}"}}'
        response = self._query_prometheus(query)

        if response.get("status") == "success" and response.get("data", {}).get("result"):
            result_data = response["data"]["result"][0]
            alarm_status = float(result_data["value"][1])

            if alarm_status > 0:
                status = AlertLevel.CRITICAL
                message = f"🔴 CRITICAL: RabbitMQ disk alarm is TRIGGERED in {region}"
            else:
                status = AlertLevel.OK
                message = f"✅ OK: RabbitMQ disk alarm is NOT triggered"

            results.append(MetricResult(
                metric_name="rabbitmq_disk_alarm",
                current_value=alarm_status,
                threshold_value=0,
                unit="alarm",
                status=status,
                message=message
            ))

        return results

    def comprehensive_messaging_check(self, region: str) -> Dict[str, Any]:
        """Perform comprehensive messaging infrastructure check"""
        results = {
            "region": region,
            "checks": {
                "mq_queues": [],
                "mq_dlq": None,
                "rabbitmq_queues": [],
                "rabbitmq_alarms": [],
            },
            "overall_status": AlertLevel.OK.value,
            "critical_count": 0,
            "warning_count": 0,
        }

        all_results = []

        # MQ DLQ check
        dlq_result = self.check_mq_dlq(region)
        results["checks"]["mq_dlq"] = {
            "value": dlq_result.current_value,
            "threshold": dlq_result.threshold_value,
            "unit": dlq_result.unit,
            "status": dlq_result.status.value,
            "message": dlq_result.message
        }
        all_results.append(dlq_result)

        # Sample queue checks
        sample_mq_queues = [
            ("FXI.TRADE.REQUEST", "trade"),
            ("CLOB.MATCH.IN", "clob"),
        ]

        for queue_name, queue_type in sample_mq_queues:
            queue_result = self.check_mq_queue_depth(region, queue_name, queue_type)
            results["checks"]["mq_queues"].append({
                "queue": queue_name,
                "value": queue_result.current_value,
                "threshold": queue_result.threshold_value,
                "unit": queue_result.unit,
                "status": queue_result.status.value,
                "message": queue_result.message
            })
            all_results.append(queue_result)

        # RabbitMQ alarm checks
        alarm_results = self.check_rabbitmq_alarms(region)
        results["checks"]["rabbitmq_alarms"] = [
            {
                "metric": r.metric_name,
                "value": r.current_value,
                "status": r.status.value,
                "message": r.message
            }
            for r in alarm_results
        ]
        all_results.extend(alarm_results)

        # Count alerts
        for result in all_results:
            if result.status == AlertLevel.CRITICAL:
                results["critical_count"] += 1
                results["overall_status"] = AlertLevel.CRITICAL.value
            elif result.status == AlertLevel.WARNING and results["overall_status"] != AlertLevel.CRITICAL.value:
                results["warning_count"] += 1
                results["overall_status"] = AlertLevel.WARNING.value

        return results
