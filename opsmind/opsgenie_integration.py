"""
OpsGenie Integration for Incident Management
Fetches alerts, incidents, and on-call schedules from OpsGenie
"""
import os
import requests
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from .utils import logger


class OpsGenieClient:
    """Client for OpsGenie API integration"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize OpsGenie client

        Args:
            api_key: OpsGenie API key (or use OPSGENIE_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("OPSGENIE_API_KEY")
        if not self.api_key:
            logger.warning("OpsGenie API key not configured")

        self.base_url = "https://api.opsgenie.com/v2"
        self.headers = {
            "Authorization": f"GenieKey {self.api_key}",
            "Content-Type": "application/json"
        }

    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """
        Make HTTP request to OpsGenie API

        Args:
            endpoint: API endpoint (e.g., "/alerts")
            params: Query parameters

        Returns:
            Response JSON or None if error
        """
        if not self.api_key:
            logger.error("OpsGenie API key not configured")
            return None

        url = f"{self.base_url}{endpoint}"

        try:
            response = requests.get(url, headers=self.headers, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"OpsGenie API error: {e}")
            return None

    def get_alerts(
        self,
        query: Optional[str] = None,
        limit: int = 100,
        status: Optional[str] = None,
        priority: Optional[str] = None
    ) -> List[Dict]:
        """
        Fetch alerts from OpsGenie

        Args:
            query: Search query (e.g., "message: database")
            limit: Maximum number of alerts to fetch (max: 100 per request)
            status: Filter by status (open, closed, etc.)
            priority: Filter by priority (P1, P2, P3, P4, P5)

        Returns:
            List of alert dictionaries
        """
        logger.info(f"Fetching OpsGenie alerts (limit: {limit})")

        params = {"limit": min(limit, 100)}

        # Build query string
        query_parts = []
        if query:
            query_parts.append(query)
        if status:
            query_parts.append(f"status: {status}")
        if priority:
            query_parts.append(f"priority: {priority}")

        if query_parts:
            params["query"] = " AND ".join(query_parts)

        response = self._make_request("/alerts", params=params)

        if not response or "data" not in response:
            return []

        alerts = response["data"]
        logger.info(f"Retrieved {len(alerts)} alerts from OpsGenie")

        return alerts

    def get_alert_details(self, alert_id: str) -> Optional[Dict]:
        """
        Get detailed information about a specific alert

        Args:
            alert_id: OpsGenie alert ID

        Returns:
            Alert details or None
        """
        logger.info(f"Fetching alert details: {alert_id}")
        response = self._make_request(f"/alerts/{alert_id}")

        if response and "data" in response:
            return response["data"]

        return None

    def get_incidents(
        self,
        query: Optional[str] = None,
        limit: int = 100,
        status: Optional[str] = None
    ) -> List[Dict]:
        """
        Fetch incidents from OpsGenie

        Args:
            query: Search query
            limit: Maximum number of incidents
            status: Filter by status (open, closed, resolved)

        Returns:
            List of incident dictionaries
        """
        logger.info(f"Fetching OpsGenie incidents (limit: {limit})")

        params = {"limit": min(limit, 100)}

        if query:
            params["query"] = query
        if status:
            params["status"] = status

        response = self._make_request("/incidents", params=params)

        if not response or "data" not in response:
            return []

        incidents = response["data"]
        logger.info(f"Retrieved {len(incidents)} incidents from OpsGenie")

        return incidents

    def get_on_call_schedules(self, schedule_name: Optional[str] = None) -> List[Dict]:
        """
        Get on-call schedules

        Args:
            schedule_name: Filter by schedule name (optional)

        Returns:
            List of schedule dictionaries
        """
        logger.info("Fetching OpsGenie on-call schedules")

        response = self._make_request("/schedules")

        if not response or "data" not in response:
            return []

        schedules = response["data"]

        if schedule_name:
            schedules = [s for s in schedules if schedule_name.lower() in s.get("name", "").lower()]

        logger.info(f"Retrieved {len(schedules)} schedules from OpsGenie")
        return schedules

    def get_who_is_on_call(self, schedule_id: str) -> Optional[Dict]:
        """
        Get current on-call user for a schedule

        Args:
            schedule_id: Schedule ID or name

        Returns:
            On-call information or None
        """
        logger.info(f"Fetching on-call info for schedule: {schedule_id}")

        response = self._make_request(f"/schedules/{schedule_id}/on-calls")

        if response and "data" in response:
            return response["data"]

        return None

    def get_alert_logs(self, alert_id: str) -> List[Dict]:
        """
        Get activity logs for an alert

        Args:
            alert_id: Alert ID

        Returns:
            List of log entries
        """
        logger.info(f"Fetching logs for alert: {alert_id}")

        response = self._make_request(f"/alerts/{alert_id}/logs")

        if not response or "data" not in response:
            return []

        return response["data"]

    def search_alerts_by_time_range(
        self,
        start_time: datetime,
        end_time: datetime,
        query: Optional[str] = None
    ) -> List[Dict]:
        """
        Search alerts within a time range

        Args:
            start_time: Start datetime
            end_time: End datetime
            query: Additional query filter

        Returns:
            List of alerts
        """
        # Convert to ISO format
        start_iso = start_time.isoformat() + "Z"
        end_iso = end_time.isoformat() + "Z"

        time_query = f"createdAt >= {start_iso} AND createdAt <= {end_iso}"

        if query:
            full_query = f"{time_query} AND {query}"
        else:
            full_query = time_query

        return self.get_alerts(query=full_query, limit=100)

    def get_recent_alerts(self, hours: int = 24) -> List[Dict]:
        """
        Get alerts from the last N hours

        Args:
            hours: Number of hours to look back

        Returns:
            List of recent alerts
        """
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)

        return self.search_alerts_by_time_range(start_time, end_time)

    def format_alert_for_display(self, alert: Dict) -> str:
        """
        Format an alert for human-readable display

        Args:
            alert: Alert dictionary from OpsGenie

        Returns:
            Formatted string
        """
        priority = alert.get("priority", "P3")
        status = alert.get("status", "unknown")
        message = alert.get("message", "No message")
        source = alert.get("source", "unknown")
        created_at = alert.get("createdAt", "")
        tags = ", ".join(alert.get("tags", []))

        output = f"""
**Alert ID:** {alert.get('id', 'N/A')}
**Message:** {message}
**Priority:** {priority} | **Status:** {status}
**Source:** {source}
**Created:** {created_at}
**Tags:** {tags if tags else 'None'}
"""
        return output.strip()

    def get_alert_statistics(self, alerts: List[Dict]) -> Dict:
        """
        Generate statistics from a list of alerts

        Args:
            alerts: List of alert dictionaries

        Returns:
            Statistics dictionary
        """
        if not alerts:
            return {
                "total": 0,
                "by_priority": {},
                "by_status": {},
                "by_source": {}
            }

        stats = {
            "total": len(alerts),
            "by_priority": {},
            "by_status": {},
            "by_source": {},
            "by_tags": {}
        }

        for alert in alerts:
            # Count by priority
            priority = alert.get("priority", "unknown")
            stats["by_priority"][priority] = stats["by_priority"].get(priority, 0) + 1

            # Count by status
            status = alert.get("status", "unknown")
            stats["by_status"][status] = stats["by_status"].get(status, 0) + 1

            # Count by source
            source = alert.get("source", "unknown")
            stats["by_source"][source] = stats["by_source"].get(source, 0) + 1

            # Count by tags
            for tag in alert.get("tags", []):
                stats["by_tags"][tag] = stats["by_tags"].get(tag, 0) + 1

        return stats
