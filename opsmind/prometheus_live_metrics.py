"""
Prometheus Live Metrics Integration
Real-time service metrics from Prometheus (CPU, memory, JVM heap, disk)
"""
import requests
from typing import Dict, List, Optional
from datetime import datetime
import os
from .utils import logger


class PrometheusLiveMetrics:
    """
    Query live metrics from Prometheus for services and applications
    Maps Prometheus server_name labels to inventory services
    """

    def __init__(self):
        """Initialize Prometheus client with regional endpoints"""
        self.region_urls = {
            'NY': os.getenv("PROMETHEUS_NY4_URL", "http://data1.integral.com"),
            'LD4': os.getenv("PROMETHEUS_LD4_URL", "http://data4.integral.com"),
            'TYO': os.getenv("PROMETHEUS_TY3_URL", "http://data3.integral.com"),
            'SG': os.getenv("PROMETHEUS_SG_URL", "http://prometheus.sg.integral.com"),
            'UAT': os.getenv("PROMETHEUS_UAT_URL", "http://data2.integral.com"),
        }
        self.session = requests.Session()
        self.session.headers.update({'Accept': 'application/json'})
        logger.info(f"Prometheus client initialized for {len(self.region_urls)} regions")

    def close(self):
        """Close HTTP session and release connections"""
        if hasattr(self, 'session') and self.session:
            self.session.close()
            logger.debug("Prometheus session closed")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()

    def __del__(self):
        """Cleanup on garbage collection"""
        self.close()

    def _query(self, prometheus_url: str, query: str, timeout: int = 10) -> List[Dict]:
        """
        Execute Prometheus query

        Args:
            prometheus_url: Base Prometheus URL
            query: PromQL query string
            timeout: Request timeout

        Returns:
            List of metric results with labels and values
        """
        try:
            url = f"{prometheus_url}/api/v1/query"
            params = {'query': query}

            response = self.session.get(url, params=params, timeout=timeout)
            response.raise_for_status()

            data = response.json()
            if data.get('status') != 'success':
                logger.error(f"Prometheus query failed: {data.get('error')}")
                return []

            return data.get('data', {}).get('result', [])

        except Exception as e:
            logger.error(f"Prometheus query error for {prometheus_url}: {e}")
            return []

    def get_service_metrics(self, region: str) -> List[Dict]:
        """
        Get live metrics for all services in a region

        Supports multiple labeling schemes:
        1. server_name/application label (for services with those labels)
        2. proxy label (for HAProxy backends - contains service names like UA-GRP1-S1)
        3. job label patterns

        Args:
            region: Region code (NY, LD4, TYO, SG, UAT)

        Returns:
            List of dicts with service_name, cpu, memory, jvm_heap, instance, ip
        """
        prometheus_url = self.region_urls.get(region)
        if not prometheus_url:
            logger.error(f"No Prometheus URL for region: {region}")
            return []

        logger.info(f"Querying Prometheus for {region}: {prometheus_url}")

        services = {}

        # Query 1: System CPU usage (has server_name label)
        cpu_results = self._query(prometheus_url, 'system_cpu_usage')
        for r in cpu_results:
            metric = r.get('metric', {})
            server_name = metric.get('server_name', metric.get('application', ''))
            instance = metric.get('instance', '')
            ip = instance.split(':')[0] if instance else ''

            if server_name:
                services[server_name] = {
                    'service_name': server_name,
                    'instance': instance,
                    'ip': ip,
                    'server_type': metric.get('server_type', metric.get('applicationType', 'unknown')),
                    'cpu_percent': float(r['value'][1]) * 100,  # Convert 0-1 to 0-100
                }

        # Query 2: HAProxy backend sessions (has proxy label with service names)
        haproxy_results = self._query(prometheus_url, 'haproxy_backend_current_sessions')
        for r in haproxy_results:
            metric = r.get('metric', {})
            proxy_name = metric.get('proxy', '')
            instance = metric.get('instance', '')
            ip = instance.split(':')[0] if instance else ''

            # proxy contains service names like "UA-GRP1-S1_Order" or "UA-GRP1-S1_Price"
            # Extract base service name (remove _Order, _Price suffix)
            if proxy_name and proxy_name not in ['stats', 'APIDOC', 'APIGateway']:
                # Extract service name before _Order or _Price
                service_base = proxy_name.split('_')[0] if '_' in proxy_name else proxy_name

                if service_base not in services:
                    services[service_base] = {
                        'service_name': service_base,
                        'instance': instance,
                        'ip': ip,
                        'server_type': 'haproxy_backend',
                    }
                # Add HAProxy session count
                services[service_base]['haproxy_sessions'] = float(r['value'][1])

        # Query 3: JVM Heap usage (for Java apps)
        heap_query = 'jvm_memory_used_bytes{area="heap"} / jvm_memory_max_bytes{area="heap"} * 100'
        heap_results = self._query(prometheus_url, heap_query)
        for r in heap_results:
            metric = r.get('metric', {})
            server_name = metric.get('server_name', metric.get('application', ''))
            if server_name and server_name in services:
                # Some metrics return negative values (bug in calculation), filter those
                heap_val = float(r['value'][1])
                if 0 <= heap_val <= 100:
                    services[server_name]['jvm_heap_percent'] = heap_val

        # Query 4: System load average
        load_results = self._query(prometheus_url, 'system_load_average_1m')
        for r in load_results:
            metric = r.get('metric', {})
            server_name = metric.get('server_name', metric.get('application', ''))
            if server_name and server_name in services:
                services[server_name]['load_avg'] = float(r['value'][1])

        logger.info(f"Found metrics for {len(services)} services in {region}")
        return list(services.values())

    def get_metrics_for_server(
        self,
        hostname: str,
        service_pattern: str,
        region: str
    ) -> Optional[Dict]:
        """
        Get metrics for a specific server by matching service name

        Args:
            hostname: Server hostname (e.g., sgfxiadp14)
            service_pattern: Service name pattern to match (e.g., SGRM-WS-GRP1-S1)
            region: Region code

        Returns:
            Dict with cpu_percent, jvm_heap_percent, load_avg, or None
        """
        all_metrics = self.get_service_metrics(region)

        # Find matching service
        service_upper = service_pattern.upper()
        for metrics in all_metrics:
            if metrics['service_name'].upper() in service_upper or service_upper in metrics['service_name'].upper():
                logger.info(f"Matched {hostname} service {service_pattern} → {metrics['service_name']}")
                return metrics

        logger.warning(f"No Prometheus metrics found for {hostname} service {service_pattern}")
        return None

    def get_all_regions_metrics(self) -> Dict[str, List[Dict]]:
        """
        Get metrics for all regions

        Returns:
            Dict mapping region → list of service metrics
        """
        results = {}
        for region in self.region_urls.keys():
            results[region] = self.get_service_metrics(region)
        return results

    def get_jvm_heap_percentage(self, region: str, service_name: str) -> Optional[float]:
        """
        Get JVM heap usage for a specific service

        Args:
            region: Region code
            service_name: Service name (from Prometheus server_name label)

        Returns:
            Heap usage percentage (0-100) or None
        """
        prometheus_url = self.region_urls.get(region)
        if not prometheus_url:
            return None

        query = f'jvm_memory_used_bytes{{area="heap",server_name="{service_name}"}} / jvm_memory_max_bytes{{area="heap",server_name="{service_name}"}} * 100'
        results = self._query(prometheus_url, query)

        if results:
            heap_val = float(results[0]['value'][1])
            # Filter invalid values
            if 0 <= heap_val <= 100:
                return heap_val

        return None


def get_live_metrics_summary(region: Optional[str] = None) -> str:
    """
    Get human-readable summary of live Prometheus metrics

    Args:
        region: Region to query (None = all regions)

    Returns:
        Formatted string with metrics summary
    """
    with PrometheusLiveMetrics() as prom:
        if region:
            metrics = prom.get_service_metrics(region)
            output = [f"Live Metrics for {region}"]
            output.append(f"Found {len(metrics)} services with metrics\n")

            for m in sorted(metrics, key=lambda x: x.get('cpu_percent', 0), reverse=True)[:10]:
                cpu = m.get('cpu_percent', 0)
                heap = m.get('jvm_heap_percent', 'N/A')
                load = m.get('load_avg', 'N/A')

                if isinstance(heap, float):
                    heap = f"{heap:.1f}%"
                if isinstance(load, float):
                    load = f"{load:.1f}"

                output.append(
                    f"  {m['service_name']}: CPU {cpu:.1f}% | JVM {heap} | Load {load}"
                )
        else:
            # All regions
            all_metrics = prom.get_all_regions_metrics()
            output = ["Live Metrics - All Regions\n"]
            for reg, metrics in all_metrics.items():
                output.append(f"{reg}: {len(metrics)} services")

        return "\n".join(output)
