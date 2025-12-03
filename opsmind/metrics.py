"""
FXCloudWatch / OpenTSDB Metrics Integration
Provides real-time metric correlation with alerts for intelligent triage
"""
import requests
import pandas as pd
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
import os
from .utils import logger


class OpenTSDBClient:
    """
    Client for OpenTSDB metric queries
    Integrates with FXCloudWatch metrics backend
    """

    def __init__(self, base_url: str = None):
        """
        Initialize OpenTSDB client

        Args:
            base_url: OpenTSDB base URL (defaults to env variable OPENTSDB_URL)
        """
        self.base_url = base_url or os.getenv("OPENTSDB_URL", "http://localhost:4242")
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json"
        })

    def query_metric(
        self,
        metric: str,
        start: str,
        end: str = None,
        tags: Optional[Dict[str, str]] = None,
        aggregator: str = "avg",
        downsample: str = "1m-avg"
    ) -> List[Dict]:
        """
        Query OpenTSDB for metric data

        Args:
            metric: Metric name (e.g., "system.cpu.usage", "app.error.rate")
            start: Start time (e.g., "1h-ago", "2025-11-01-00:00:00")
            end: End time (defaults to now)
            tags: Tag filters (e.g., {"host": "sgfxiadp14", "region": "SG"})
            aggregator: Aggregation function (avg, sum, max, min)
            downsample: Downsample spec (e.g., "1m-avg", "5m-max")

        Returns:
            List of data points with timestamps and values
        """
        if end is None:
            end = "now"

        # Build query
        query = {
            "start": start,
            "end": end,
            "queries": [
                {
                    "metric": metric,
                    "aggregator": aggregator,
                    "downsample": downsample,
                    "tags": tags or {}
                }
            ]
        }

        try:
            response = self.session.post(
                f"{self.base_url}/api/query",
                json=query,
                timeout=30
            )

            if response.status_code == 200:
                results = response.json()
                logger.info(f"Query successful: {len(results)} time series returned")
                return results
            else:
                logger.error(f"Query failed: {response.status_code} - {response.text}")
                return []

        except requests.exceptions.RequestException as e:
            logger.error(f"OpenTSDB query error: {e}")
            return []

    def get_service_metrics(
        self,
        service: str,
        region: str,
        hours_back: int = 2
    ) -> Dict[str, Any]:
        """
        Get standard service health metrics for a given service

        Args:
            service: Service name (e.g., "sgfxiadp14", "UA-GRP2-S3")
            region: Region code (e.g., "SG", "NYC", "LDN")
            hours_back: How far back to query (default: 2 hours)

        Returns:
            Dictionary with CPU, memory, disk, network, error rate metrics
        """
        start_time = f"{hours_back}h-ago"
        metrics = {}

        # Normalize service and region for tags
        tags = {
            "service": service,
            "region": region
        }

        # Standard health metrics
        metric_queries = {
            "cpu_usage": "system.cpu.usage",
            "memory_usage": "system.mem.usage",
            "disk_usage": "system.disk.usage",
            "network_in": "system.net.bytes.in",
            "network_out": "system.net.bytes.out",
            "error_rate": "app.error.rate",
            "request_rate": "app.request.rate",
            "response_time": "app.response.time"
        }

        for metric_name, metric_key in metric_queries.items():
            try:
                results = self.query_metric(
                    metric=metric_key,
                    start=start_time,
                    tags=tags,
                    aggregator="avg",
                    downsample="1m-avg"
                )

                if results:
                    # Extract data points
                    data_points = []
                    for series in results:
                        for timestamp, value in series.get('dps', {}).items():
                            data_points.append({
                                "timestamp": datetime.fromtimestamp(int(timestamp)),
                                "value": value
                            })

                    if data_points:
                        df = pd.DataFrame(data_points)
                        metrics[metric_name] = {
                            "current": df['value'].iloc[-1] if len(df) > 0 else None,
                            "avg": df['value'].mean(),
                            "max": df['value'].max(),
                            "min": df['value'].min(),
                            "std": df['value'].std(),
                            "data_points": len(data_points)
                        }
                else:
                    metrics[metric_name] = {"current": None, "error": "No data available"}

            except Exception as e:
                logger.warning(f"Error querying {metric_name}: {e}")
                metrics[metric_name] = {"error": str(e)}

        return metrics

    def correlate_alert_with_metrics(
        self,
        alert_code: str,
        service: str,
        region: str,
        alert_timestamp: datetime,
        window_minutes: int = 30
    ) -> Dict[str, Any]:
        """
        Correlate an alert with metrics around the time it occurred

        Args:
            alert_code: Alert error code
            service: Service name
            region: Region
            alert_timestamp: When the alert occurred
            window_minutes: Time window to check (before/after alert)

        Returns:
            Dictionary with metric analysis around alert time
        """
        # Calculate time window
        start_time = alert_timestamp - timedelta(minutes=window_minutes)
        end_time = alert_timestamp + timedelta(minutes=window_minutes // 2)

        # Convert to OpenTSDB format
        start_str = start_time.strftime("%Y/%m/%d-%H:%M:%S")
        end_str = end_time.strftime("%Y/%m/%d-%H:%M:%S")

        metrics = {}
        tags = {"service": service, "region": region}

        # Critical metrics to check
        critical_metrics = {
            "cpu_spike": "system.cpu.usage",
            "memory_pressure": "system.mem.usage",
            "error_rate_spike": "app.error.rate",
            "network_saturation": "system.net.bytes.in"
        }

        for metric_name, metric_key in critical_metrics.items():
            try:
                results = self.query_metric(
                    metric=metric_key,
                    start=start_str,
                    end=end_str,
                    tags=tags,
                    aggregator="max"  # Use max to catch spikes
                )

                if results and len(results) > 0:
                    # Extract time series
                    data_points = []
                    for series in results:
                        for timestamp, value in series.get('dps', {}).items():
                            data_points.append({
                                "timestamp": datetime.fromtimestamp(int(timestamp)),
                                "value": value
                            })

                    if data_points:
                        df = pd.DataFrame(data_points)
                        df = df.sort_values('timestamp')

                        # Check for spike around alert time
                        alert_window = df[
                            (df['timestamp'] >= alert_timestamp - timedelta(minutes=5)) &
                            (df['timestamp'] <= alert_timestamp + timedelta(minutes=5))
                        ]

                        baseline = df[df['timestamp'] < alert_timestamp - timedelta(minutes=10)]['value'].mean()
                        spike_value = alert_window['value'].max() if len(alert_window) > 0 else None

                        spike_detected = False
                        if baseline and spike_value:
                            spike_ratio = spike_value / baseline if baseline > 0 else 0
                            spike_detected = spike_ratio > 1.5  # 50% increase

                        metrics[metric_name] = {
                            "baseline": baseline,
                            "at_alert_time": spike_value,
                            "spike_detected": spike_detected,
                            "spike_ratio": spike_ratio if baseline and spike_value else None,
                            "data_points": len(data_points)
                        }

            except Exception as e:
                logger.warning(f"Error correlating {metric_name}: {e}")
                metrics[metric_name] = {"error": str(e)}

        # Determine likely root cause
        root_cause_candidates = []

        for metric_name, data in metrics.items():
            if data.get('spike_detected'):
                root_cause_candidates.append({
                    "metric": metric_name,
                    "spike_ratio": data.get('spike_ratio', 0),
                    "baseline": data.get('baseline'),
                    "peak": data.get('at_alert_time')
                })

        # Sort by spike magnitude
        root_cause_candidates.sort(key=lambda x: x.get('spike_ratio', 0), reverse=True)

        return {
            "alert_code": alert_code,
            "service": service,
            "region": region,
            "alert_timestamp": alert_timestamp.isoformat(),
            "metrics": metrics,
            "root_cause_candidates": root_cause_candidates,
            "correlation_summary": self._generate_correlation_summary(metrics, root_cause_candidates)
        }

    def _generate_correlation_summary(
        self,
        metrics: Dict,
        root_cause_candidates: List[Dict]
    ) -> str:
        """Generate human-readable correlation summary"""
        if not root_cause_candidates:
            return "No significant metric spikes detected around alert time. Alert may be application-level issue."

        summary_parts = ["## Metric Correlation Analysis\n"]

        summary_parts.append(f"**{len(root_cause_candidates)} metric spike(s) detected around alert time:**\n")

        for i, candidate in enumerate(root_cause_candidates[:3], 1):
            metric_name = candidate['metric'].replace('_', ' ').title()
            spike_ratio = candidate.get('spike_ratio', 0)
            baseline = candidate.get('baseline', 'N/A')
            peak = candidate.get('peak', 'N/A')

            summary_parts.append(
                f"{i}. **{metric_name}**: {spike_ratio:.1f}x baseline "
                f"(baseline: {baseline:.2f}, peak: {peak:.2f})"
            )

        # Provide recommendation
        if root_cause_candidates:
            top_candidate = root_cause_candidates[0]['metric']

            if 'cpu' in top_candidate:
                summary_parts.append("\n**Recommendation:** Check for CPU-intensive processes or resource exhaustion")
            elif 'memory' in top_candidate:
                summary_parts.append("\n**Recommendation:** Investigate memory leaks or OOM conditions")
            elif 'error' in top_candidate:
                summary_parts.append("\n**Recommendation:** Review application logs for error details")
            elif 'network' in top_candidate:
                summary_parts.append("\n**Recommendation:** Check for network congestion or bandwidth saturation")

        return '\n'.join(summary_parts)


class FXCloudWatchIntegration:
    """
    Integration layer for FXCloudWatch alert and metric correlation
    """

    def __init__(self, opentsdb_url: str = None):
        """Initialize FXCloudWatch integration"""
        self.metrics_client = OpenTSDBClient(base_url=opentsdb_url)

    def enrich_alert_with_metrics(
        self,
        alert: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Enrich alert with real-time metric context

        Args:
            alert: Alert dictionary with code, service, region, timestamp, count

        Returns:
            Enriched alert with metric correlation data
        """
        alert_timestamp = pd.to_datetime(alert['timestamp'])

        # Get metric correlation
        correlation = self.metrics_client.correlate_alert_with_metrics(
            alert_code=alert['code'],
            service=alert['service'],
            region=alert['region'],
            alert_timestamp=alert_timestamp,
            window_minutes=30
        )

        # Get current service health
        health_metrics = self.metrics_client.get_service_metrics(
            service=alert['service'],
            region=alert['region'],
            hours_back=2
        )

        return {
            **alert,
            "metric_correlation": correlation,
            "service_health": health_metrics,
            "enrichment_timestamp": datetime.now().isoformat()
        }

    def analyze_alert_pattern_with_metrics(
        self,
        alerts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Analyze patterns across multiple alerts with metric correlation

        Args:
            alerts: List of alert dictionaries

        Returns:
            Pattern analysis with metric insights
        """
        analysis = {
            "total_alerts": len(alerts),
            "alerts_with_metric_spikes": 0,
            "common_root_causes": {},
            "alerts_analyzed": []
        }

        for alert in alerts:
            enriched = self.enrich_alert_with_metrics(alert)

            # Check if metrics show spikes
            root_causes = enriched.get('metric_correlation', {}).get('root_cause_candidates', [])

            if root_causes:
                analysis["alerts_with_metric_spikes"] += 1

                # Count common root causes
                for cause in root_causes:
                    metric = cause['metric']
                    if metric not in analysis["common_root_causes"]:
                        analysis["common_root_causes"][metric] = 0
                    analysis["common_root_causes"][metric] += 1

            analysis["alerts_analyzed"].append({
                "code": alert['code'],
                "service": alert['service'],
                "has_metric_spike": len(root_causes) > 0,
                "top_root_cause": root_causes[0]['metric'] if root_causes else None
            })

        # Calculate percentage
        if len(alerts) > 0:
            analysis["metric_correlation_rate"] = (
                analysis["alerts_with_metric_spikes"] / len(alerts)
            ) * 100

        return analysis


# CLI for testing
def main():
    """CLI for metrics testing"""
    import sys
    from rich.console import Console
    from rich.table import Table

    console = Console()

    if len(sys.argv) < 2:
        console.print("[red]Usage: python -m integral_sre.metrics <command> [args][/red]")
        console.print("\nCommands:")
        console.print("  query <metric> <hours>      - Query metric for last N hours")
        console.print("  service <service> <region>  - Get service health metrics")
        console.print("  correlate <code> <service> <region> <timestamp> - Correlate alert with metrics")
        return 1

    command = sys.argv[1].lower()

    if command == "query":
        if len(sys.argv) < 4:
            console.print("[red]Usage: python -m integral_sre.metrics query <metric> <hours>[/red]")
            return 1

        metric = sys.argv[2]
        hours = int(sys.argv[3])

        client = OpenTSDBClient()
        results = client.query_metric(metric, f"{hours}h-ago")

        console.print(f"\n📊 Query Results: {len(results)} time series\n")
        for series in results[:3]:  # Show first 3
            console.print(f"Metric: {series.get('metric')}")
            console.print(f"Tags: {series.get('tags')}")
            console.print(f"Data Points: {len(series.get('dps', {}))}\n")

    elif command == "service":
        if len(sys.argv) < 4:
            console.print("[red]Usage: python -m integral_sre.metrics service <service> <region>[/red]")
            return 1

        service = sys.argv[2]
        region = sys.argv[3]

        client = OpenTSDBClient()
        metrics = client.get_service_metrics(service, region)

        table = Table(title=f"Service Health: {service} ({region})")
        table.add_column("Metric", style="cyan")
        table.add_column("Current", style="green")
        table.add_column("Avg", style="yellow")
        table.add_column("Max", style="red")

        for metric_name, data in metrics.items():
            if 'error' not in data:
                table.add_row(
                    metric_name,
                    f"{data.get('current', 'N/A')}",
                    f"{data.get('avg', 'N/A'):.2f}",
                    f"{data.get('max', 'N/A'):.2f}"
                )

        console.print(table)

    elif command == "correlate":
        if len(sys.argv) < 6:
            console.print("[red]Usage: python -m integral_sre.metrics correlate <code> <service> <region> <timestamp>[/red]")
            return 1

        code = sys.argv[2]
        service = sys.argv[3]
        region = sys.argv[4]
        timestamp = pd.to_datetime(sys.argv[5])

        client = OpenTSDBClient()
        correlation = client.correlate_alert_with_metrics(code, service, region, timestamp)

        console.print(f"\n🔍 Alert Correlation: {code} on {service}\n")
        console.print(correlation['correlation_summary'])

    else:
        console.print(f"[red]Unknown command: {command}[/red]")
        return 1

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
