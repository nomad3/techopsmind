"""
Slack Alert Integration Module
Parses and fetches alerts from #fxcloudwatch-alert channel
"""
import re
import os
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import pandas as pd
from .utils import logger

# Alert pattern regex for fxcloudwatch-alert format
# Example: @all PROD-TOK: Severity 3, System has detected 738.00 occurrence of (FCC-XX-008) error on TUA-GRP2-S4 (tpapp025) app in last 10 minutes. Trigger Time: 06:05:35 GMT
ALERT_PATTERN = re.compile(
    r'@all PROD-(\w+): Severity (\d+), System has detected ([\d.]+) occurrence of '
    r'(?:.*?\()?([A-Z]+-[A-Z]+-\d+)\)?.*?on (?:[\w-]+\s+)?\((\w+)\).*?'
    r'Trigger Time: ([\d:]+) GMT'
)


def parse_slack_alert(message: str, timestamp: Optional[datetime] = None) -> Optional[Dict]:
    """
    Parse a Slack alert message into structured data

    Args:
        message: Raw alert message from Slack
        timestamp: Message timestamp (optional)

    Returns:
        Dict with parsed alert data or None if parsing fails
    """
    match = ALERT_PATTERN.search(message)
    if not match:
        logger.debug(f"Could not parse alert: {message[:100]}...")
        return None

    region, severity, count, error_code, service, trigger_time = match.groups()

    # Parse trigger time (HH:MM:SS GMT)
    if timestamp:
        alert_time = timestamp
    else:
        # Try to construct datetime from trigger time
        try:
            time_parts = trigger_time.split(':')
            now = datetime.now()
            alert_time = now.replace(
                hour=int(time_parts[0]),
                minute=int(time_parts[1]),
                second=int(time_parts[2]),
                microsecond=0
            )
            # If time is in future, it's from yesterday
            if alert_time > now:
                alert_time -= timedelta(days=1)
        except Exception as e:
            logger.warning(f"Could not parse trigger time {trigger_time}: {e}")
            alert_time = datetime.now()

    return {
        'timestamp': alert_time,
        'region': region,
        'service': service,
        'code': error_code,
        'severity': int(severity),
        'count': float(count),
        'message': message.strip()
    }


def fetch_slack_alerts(hours: int = 24) -> pd.DataFrame:
    """
    Fetch alerts from Slack #fxcloudwatch-alert channel

    Args:
        hours: Lookback period in hours

    Returns:
        DataFrame with parsed alerts
    """
    try:
        from slack_sdk import WebClient
    except ImportError:
        logger.error("slack_sdk not installed. Run: poetry add slack-sdk")
        return pd.DataFrame()

    token = os.getenv("SLACK_BOT_TOKEN")
    channel_id = os.getenv("SLACK_ALERT_CHANNEL_ID")

    if not token:
        logger.warning("SLACK_BOT_TOKEN not configured, using mock data")
        return _load_mock_alerts()

    if not channel_id:
        logger.warning("SLACK_ALERT_CHANNEL_ID not configured, using mock data")
        return _load_mock_alerts()

    try:
        client = WebClient(token=token)

        # Calculate timestamp for lookback
        oldest = (datetime.now() - timedelta(hours=hours)).timestamp()

        # Fetch messages from channel
        logger.info(f"Fetching alerts from Slack (last {hours}h)...")
        response = client.conversations_history(
            channel=channel_id,
            oldest=oldest,
            limit=1000
        )

        alerts = []
        for message in response.get('messages', []):
            if 'text' in message and '@all PROD-' in message['text']:
                # Parse message timestamp
                msg_ts = datetime.fromtimestamp(float(message['ts']))

                alert = parse_slack_alert(message['text'], timestamp=msg_ts)
                if alert:
                    alerts.append(alert)

        logger.info(f"Parsed {len(alerts)} alerts from Slack")

        if not alerts:
            logger.warning("No alerts found in Slack, using mock data")
            return _load_mock_alerts()

        return pd.DataFrame(alerts)

    except Exception as e:
        logger.exception(f"Error fetching from Slack: {e}")
        logger.warning("Falling back to mock data")
        return _load_mock_alerts()


def _load_mock_alerts() -> pd.DataFrame:
    """Load mock alerts from CSV as fallback"""
    from .utils import get_data_path

    try:
        alerts_path = get_data_path("alerts.csv")
        df = pd.read_csv(alerts_path)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        logger.info(f"Loaded {len(df)} mock alerts from CSV")
        return df
    except Exception as e:
        logger.error(f"Could not load mock alerts: {e}")
        return pd.DataFrame()


def analyze_alert_patterns(df: pd.DataFrame) -> Dict:
    """
    Analyze patterns in alert data

    Args:
        df: DataFrame with alert data

    Returns:
        Dict with pattern analysis
    """
    if df.empty:
        return {}

    analysis = {
        'total_alerts': len(df),
        'date_range': {
            'start': df['timestamp'].min().isoformat(),
            'end': df['timestamp'].max().isoformat(),
        },
        'by_region': df['region'].value_counts().to_dict(),
        'by_severity': df['severity'].value_counts().to_dict(),
        'top_services': df['service'].value_counts().head(10).to_dict(),
        'top_error_codes': df['code'].value_counts().head(10).to_dict(),
    }

    # Find hotspots (services with most alerts)
    if 'count' in df.columns:
        hotspots = df.groupby('service')['count'].sum().sort_values(ascending=False).head(5)
        analysis['hotspots'] = hotspots.to_dict()

    # Time-based patterns
    if 'timestamp' in df.columns:
        df['hour'] = df['timestamp'].dt.hour
        analysis['by_hour'] = df.groupby('hour').size().to_dict()

    return analysis


def format_alert_summary(df: pd.DataFrame) -> str:
    """
    Format alerts into a human-readable summary

    Args:
        df: DataFrame with alert data

    Returns:
        Formatted text summary
    """
    if df.empty:
        return "No alerts found."

    patterns = analyze_alert_patterns(df)

    summary = f"""
📊 **Alert Summary**

**Overview:**
- Total Alerts: {patterns['total_alerts']}
- Time Range: {patterns['date_range']['start']} to {patterns['date_range']['end']}

**Regional Distribution:**
{_format_dict(patterns['by_region'])}

**Severity Breakdown:**
{_format_dict(patterns['by_severity'])}

**Top Error Codes:**
{_format_dict(patterns['top_error_codes'])}

**Top Services:**
{_format_dict(patterns['top_services'])}
"""

    if 'hotspots' in patterns:
        summary += f"""
🔥 **Hotspots (by error count):**
{_format_dict(patterns['hotspots'])}
"""

    return summary


def _format_dict(d: Dict, indent: str = "  ") -> str:
    """Format dictionary as indented list"""
    return "\n".join([f"{indent}- {k}: {v}" for k, v in d.items()])


# Example usage and testing
if __name__ == "__main__":
    # Test parsing
    test_messages = [
        "@all PROD-TOK: Severity 3, System has detected 738.00 occurrence of (FCC-XX-008) error on TUA-GRP2-S4 (tpapp025) app in last 10 minutes. Trigger Time: 06:05:35 GMT",
        "@all PROD-SG: Severity 3, System has detected 30.00 occurrence of (FCC-XX-035) error on SUADAP4 (sgfxiadp14) app in last 10 minutes. Trigger Time: 00:00:31 GMT",
        "@all PROD-NYC: Severity 3, System has detected 4.00 occurrence of JMS.GenericError (PLT-XX-010) error on OA-SS2 (ppfxiadp194) app in last 10 minutes. Trigger Time: 20:00:55 GMT",
    ]

    print("Testing alert parsing:\n")
    for msg in test_messages:
        alert = parse_slack_alert(msg)
        if alert:
            print(f"✅ Parsed: {alert['region']}, {alert['code']}, {alert['service']}, {alert['count']} occurrences")
        else:
            print(f"❌ Failed to parse: {msg[:50]}...")

    # Test fetching (will use mock data if Slack not configured)
    print("\n\nTesting alert fetch:\n")
    df = fetch_slack_alerts(hours=24)
    print(format_alert_summary(df))
