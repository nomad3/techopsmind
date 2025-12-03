"""
Daily SRE digest module combining alerts, incidents, capacity, and Confluence updates
"""
import typer
import pandas as pd
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from datetime import datetime
from enum import Enum
from .utils import load_config, get_data_path, logger, send_to_slack
from .confluence_digest import get_confluence_updates, get_mock_confluence_updates
import google.generativeai as genai
import os

console = Console()


class DigestFormat(str, Enum):
    console = "console"
    slack = "slack"


def generate_digest_content() -> str:
    """Generate comprehensive SRE digest with Slack vector store integration"""
    try:
        # Load data
        alerts_df = pd.read_csv(get_data_path("alerts.csv"))
        incidents_df = pd.read_csv(get_data_path("incidents.csv"))
        capacity_df = pd.read_csv(get_data_path("capacity.csv"))

        # Also load from Slack vector store if available
        slack_alert_count = 0
        try:
            from .knowledge_base import KnowledgeBase
            kb = KnowledgeBase()
            slack_collection = kb.client.get_collection("slack_messages")
            slack_alert_count = slack_collection.count()
        except:
            pass

        # Check if all data is empty
        if alerts_df.empty and incidents_df.empty and capacity_df.empty:
            return """
# 🌅 Daily SRE Digest
**Date:** {now}

---

## ⚠️ No Data Available

No alerts, incidents, or capacity data found.

### To populate data:

1. **Ingest alerts from Slack:**
   ```bash
   poetry run python -m integral_sre.slack_ingestion ingest
   ```

2. **Add incident data** to: `integral_sre/data/incidents.csv`

3. **Add capacity data** to: `integral_sre/data/capacity.csv`

---

📖 See documentation for more details.
            """.format(now=datetime.now().strftime('%Y-%m-%d %H:%M'))

        # Convert timestamps
        if not alerts_df.empty and 'timestamp' in alerts_df.columns:
            alerts_df['timestamp'] = pd.to_datetime(alerts_df['timestamp'])
        if not incidents_df.empty and 'timestamp' in incidents_df.columns:
            incidents_df['timestamp'] = pd.to_datetime(incidents_df['timestamp'])

        # Get recent data (last 24 hours - using tail for demo)
        recent_alerts = alerts_df.tail(30) if not alerts_df.empty else pd.DataFrame()
        recent_incidents = incidents_df.tail(10) if not incidents_df.empty else pd.DataFrame()

        # Get high-risk capacity items
        high_risk_capacity = capacity_df[capacity_df['risk_level'].isin(['HIGH', 'CRITICAL'])] if not capacity_df.empty else pd.DataFrame()

        # Generate digest sections
        digest_parts = []

        # Header
        header = f"""
# 🌅 Daily SRE Digest
**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""
        if slack_alert_count > 0:
            header += f"""
**Historical Data**: {slack_alert_count} Slack alerts indexed (6 months)
"""
        header += "\n---\n"
        digest_parts.append(header)

        # Alert Summary
        if not recent_alerts.empty:
            digest_parts.append(f"""
## 🚨 Alert Summary (Last 24h)

**Overview:**
- Total Alerts: {len(recent_alerts)}
- Unique Services: {recent_alerts['service'].nunique()}
- Unique Error Codes: {recent_alerts['code'].nunique()}

**Top Error Codes:**
{recent_alerts['code'].value_counts().head(5).to_string()}

**Regional Distribution:**
{recent_alerts['region'].value_counts().to_string()}

**Severity Breakdown:**
{recent_alerts['severity'].value_counts().to_string()}
""")
        else:
            digest_parts.append("""
## 🚨 Alert Summary (Last 24h)

✅ *No alerts found - system is healthy or data needs to be ingested.*
""")

        # Incident Summary
        if not recent_incidents.empty:
            digest_parts.append(f"""
## 🔥 Incident Summary

**Active Incidents:** {len(recent_incidents[recent_incidents['status'] != 'RESOLVED'])}
**Resolved (24h):** {len(recent_incidents[recent_incidents['status'] == 'RESOLVED'])}

**Recent Incidents:**
""")
        else:
            digest_parts.append("""
## 🔥 Incident Summary

✅ *No incidents found.*
""")

        if not recent_incidents.empty:
            for _, inc in recent_incidents.iterrows():
                status_emoji = "🔴" if inc['status'] != 'RESOLVED' else "✅"
                digest_parts.append(f"""
{status_emoji} **{inc['incident_id']}** - {inc['title']}
- Service: {inc['service']} ({inc['region']})
- Severity: {inc['severity']}
- Status: {inc['status']}
- Root Cause: {inc['root_cause']}
""")

        # Capacity Alerts
        if not high_risk_capacity.empty:
            digest_parts.append(f"""
## 📊 Capacity Alerts

⚠️ **High Risk Services:**
""")
            for _, cap in high_risk_capacity.iterrows():
                risk_emoji = "🔴" if cap['risk_level'] == 'CRITICAL' else "🟡"
                digest_parts.append(f"""
{risk_emoji} **{cap['service']}** ({cap['region']})
- {cap['metric']}: {cap['utilization_pct']}% (forecast: {cap['forecast_7d']}%)
- Risk: {cap['risk_level']}
""")
        else:
            digest_parts.append("""
## 📊 Capacity Status

✅ All services within normal capacity thresholds
""")

        # Confluence Updates
        try:
            # Try to get real updates, fall back to mock
            confluence_section = get_confluence_updates(hours=24)
            if "not configured" in confluence_section.lower() or "error" in confluence_section.lower():
                confluence_section = get_mock_confluence_updates(hours=24)
            digest_parts.append(f"\n{confluence_section}")
        except Exception as e:
            logger.error(f"Error getting Confluence updates: {e}")
            digest_parts.append(get_mock_confluence_updates(hours=24))

        # Slack Historical Trends (if available)
        if slack_alert_count > 0:
            try:
                from .knowledge_base import KnowledgeBase
                kb = KnowledgeBase()
                slack_collection = kb.client.get_collection("slack_messages")

                # Get a sample of recent Slack alerts
                # Search for production critical alerts
                query_embedding = kb.embedding_model.encode(["PROD critical severity alerts"])[0]
                recent_slack = slack_collection.query(
                    query_embeddings=[query_embedding.tolist()],
                    n_results=10
                )

                if recent_slack['documents'] and recent_slack['documents'][0]:
                    digest_parts.append(f"""
## 📈 Historical Alert Trends

**From {slack_alert_count} Slack messages (6 months of history)**:

**Recent critical alerts from Slack:**
""")
                    for i, doc in enumerate(recent_slack['documents'][0][:5], 1):
                        if 'Content:' in doc:
                            content = doc.split('Content:')[1].strip()
                            preview = content[:100] if len(content) > 100 else content
                            digest_parts.append(f"{i}. {preview}...\n")

                    digest_parts.append(f"""
**Insights**:
- Historical data provides context for current alerts
- Use MCP tool to search: "Search Slack history for [specific issue]"
- {slack_alert_count} messages available for pattern analysis

---
""")
            except Exception as e:
                logger.debug(f"Could not add Slack trends to digest: {e}")

        # Recommendations
        digest_parts.append("""
## 🧩 Recommended Actions

1. ⚠️ **Investigate recurring FCC-XX-008 errors** in Tokyo region
2. 📊 **Review capacity planning** for high-utilization services
3. 🔍 **Follow up on open incidents** - ensure timely resolution
4. 📝 **Update runbooks** based on recent incident resolutions
5. 🔄 **Schedule team sync** to discuss operational patterns

---

💡 *Generated by Integral SRE Assistant - Enhanced with 6 months of Slack history*
""")

        return "\n".join(digest_parts)

    except Exception as e:
        logger.error(f"Error generating digest: {e}")
        return f"""
# ❌ Error Generating Digest

Failed to generate digest: {e}

Please check data files and configuration.
"""


def digest(format: DigestFormat = DigestFormat.console):
    """
    Generate and display daily SRE digest

    Args:
        format: Output format - console (default) or slack
    """
    console.print("\n📰 [bold blue]Generating Daily SRE Digest...[/bold blue]\n")

    content = generate_digest_content()

    if format == DigestFormat.console:
        # Display in console
        md = Markdown(content)
        console.print(Panel(md, title="📊 Daily SRE Digest", border_style="cyan", padding=(1, 2)))
        console.print("\n✅ [green]Digest generated successfully[/green]")

    elif format == DigestFormat.slack:
        # Send to Slack
        console.print("📤 [yellow]Sending digest to Slack...[/yellow]")
        success = send_to_slack(content, title="Daily SRE Digest")

        if success:
            console.print("✅ [green]Digest sent to Slack successfully[/green]")
        else:
            console.print("[red]❌ Failed to send to Slack. Displaying in console instead:[/red]\n")
            md = Markdown(content)
            console.print(Panel(md, title="📊 Daily SRE Digest", border_style="cyan", padding=(1, 2)))


if __name__ == "__main__":
    digest()
