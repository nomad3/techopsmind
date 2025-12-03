"""
Alert analysis module for Integral SRE Assistant
"""
import typer
import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from pathlib import Path
import google.generativeai as genai
import os
from datetime import datetime, timedelta
from .utils import load_config, get_data_path, load_prompt_template, logger
from .alert_context import AlertContextManager

console = Console()


def should_refresh_from_slack() -> bool:
    """Check if we should refresh alerts from Slack"""
    bot_token = os.getenv("SLACK_BOT_TOKEN")
    channel_id = os.getenv("SLACK_ALERT_CHANNEL_ID")

    if not bot_token or not channel_id:
        return False

    alerts_path = get_data_path("alerts.csv")

    # If file doesn't exist, definitely refresh
    if not os.path.exists(alerts_path):
        return True

    # Check file age - refresh if older than 1 hour
    try:
        file_mod_time = datetime.fromtimestamp(os.path.getmtime(alerts_path))
        age = datetime.now() - file_mod_time
        return age > timedelta(hours=1)
    except:
        return True


def auto_ingest_alerts(hours: int = 24) -> dict:
    """Automatically ingest alerts from Slack if configured"""
    try:
        from .slack_ingestion import SlackAlertIngestion

        ingestion = SlackAlertIngestion()

        if not ingestion.is_configured():
            logger.info("Slack not configured - using existing data")
            return {"status": "not_configured"}

        logger.info(f"Auto-ingesting alerts from last {hours} hours")
        result = ingestion.ingest_alerts(hours=hours)

        if result["status"] == "success":
            logger.info(
                f"Ingested {result['alerts_parsed']} alerts "
                f"from {result['messages_fetched']} messages"
            )

        return result

    except Exception as e:
        logger.warning(f"Could not auto-ingest from Slack: {e}")
        return {"status": "error", "error": str(e)}


def get_alert_context_enrichment(df: pd.DataFrame) -> str:
    """
    Enrich alert analysis with intelligent context from alert patterns

    Args:
        df: DataFrame of alerts

    Returns:
        Formatted string with context insights
    """
    try:
        acm = AlertContextManager()

        # Check if context is loaded
        stats = acm.get_summary_stats()
        if not stats.get('loaded'):
            return ""

        enrichment_parts = ["\n## 🧠 Alert Intelligence Context\n"]
        enrichment_parts.append("*Based on multi-week historical pattern analysis*\n")

        # Analyze each unique alert pattern in the data
        alert_patterns = df.groupby(['code', 'service', 'region']).agg({
            'count': 'sum',
            'severity': 'first'
        }).reset_index()

        # Sort by count descending
        alert_patterns = alert_patterns.sort_values('count', ascending=False)

        # Analyze top 5 patterns
        enrichment_parts.append("\n### Top Alert Patterns with Context:\n")

        for i, row in alert_patterns.head(5).iterrows():
            code = row['code']
            service = row['service']
            count = row['count']
            region = row.get('region', 'N/A')

            # Get triage recommendation
            recommendation = acm.get_triage_recommendation(
                error_code=code,
                service=service,
                count=count,
                region=region
            )

            enrichment_parts.append(f"\n**{i+1}. {code} on {service} ({count} occurrences)**")
            enrichment_parts.append(f"   - Recommended Severity: {recommendation['severity']}")
            enrichment_parts.append(f"   - Priority: {recommendation['priority']}")

            if recommendation['is_known_noise']:
                enrichment_parts.append(f"   - ⚠️ Known Noise: Yes (confidence {recommendation['noise_confidence']:.0%})")

            if recommendation.get('error_details'):
                error_info = recommendation['error_details']
                enrichment_parts.append(f"   - Pattern: {error_info.get('description', 'N/A')}")

            # Show first recommended action
            if recommendation['actions']:
                enrichment_parts.append(f"   - Action: {recommendation['actions'][0]}")

        # Check for high-chatter services
        unique_services = df['service'].unique()
        high_chatter_found = []

        for service in unique_services[:10]:  # Check top 10 services
            chatter_info = acm.get_high_chatter_service(service_name=service)
            if chatter_info:
                high_chatter_found.append(chatter_info)

        if high_chatter_found:
            enrichment_parts.append("\n### ⚠️ Known High-Chatter Services Detected:\n")
            for chatter in high_chatter_found[:3]:
                enrichment_parts.append(
                    f"- **{chatter['name']}** ({chatter['region']}): "
                    f"Baseline {chatter['baseline']}, "
                    f"Action threshold: {chatter['action_threshold']}"
                )

        # Add region insights if data is from a specific region
        if df['region'].nunique() <= 3:  # If data is from 3 or fewer regions
            for region in df['region'].unique():
                region_info = acm.get_region_insights(region)
                if region_info:
                    enrichment_parts.append(f"\n### 🌍 {region} Region Insights:\n")
                    if region_info.get('pattern'):
                        pattern_text = region_info['pattern'][0] if isinstance(region_info['pattern'], list) else str(region_info['pattern'])
                        enrichment_parts.append(f"- {pattern_text}")

        return '\n'.join(enrichment_parts)

    except Exception as e:
        logger.warning(f"Could not enrich with alert context: {e}")
        return ""


def generate_enhanced_summary(df: pd.DataFrame) -> str:
    """
    Generate enhanced summary with alert context intelligence

    Args:
        df: DataFrame of alerts

    Returns:
        Formatted summary string
    """
    # Get basic stats
    basic_summary = f"""
🚨 **Alert Summary**

📊 **Statistics**
- Total Alerts: {len(df)}
- Unique Services: {df['service'].nunique()}
- Unique Regions: {df['region'].nunique()}
- Unique Error Codes: {df['code'].nunique()}

🔥 **Top Error Codes**
{df['code'].value_counts().head(5).to_string()}

🌍 **Regional Distribution**
{df['region'].value_counts().to_string()}

⚠️ **Severity Breakdown**
{df['severity'].value_counts().to_string()}
"""

    # Add intelligent context
    try:
        acm = AlertContextManager()
        stats = acm.get_summary_stats()

        if stats.get('loaded'):
            basic_summary += "\n\n---\n\n## 🧠 Intelligent Triage\n"
            basic_summary += "*Using historical pattern analysis*\n\n"

            # Get top alert patterns
            alert_patterns = df.groupby(['code', 'service']).size().reset_index(name='count')
            alert_patterns = alert_patterns.sort_values('count', ascending=False).head(5)

            for idx, row in alert_patterns.iterrows():
                code = row['code']
                service = row['service']
                count = row['count']

                # Get recommendation
                region = df[df['service'] == service]['region'].iloc[0] if len(df[df['service'] == service]) > 0 else None
                recommendation = acm.get_triage_recommendation(code, service, count, region)

                basic_summary += f"\n### {code} on {service} ({count} occurrences)\n"
                basic_summary += f"**Severity:** {recommendation['severity']} | **Priority:** {recommendation['priority']}\n"

                if recommendation['is_known_noise']:
                    basic_summary += f"⚠️ **Known Noise** (confidence: {recommendation['noise_confidence']:.0%})\n"

                basic_summary += "\n**Recommended Actions:**\n"
                for i, action in enumerate(recommendation['actions'][:3], 1):
                    basic_summary += f"{i}. {action}\n"

                basic_summary += "\n"

    except Exception as e:
        logger.warning(f"Could not add intelligent context: {e}")

    basic_summary += "\n🧩 **General Recommendations**\n"
    basic_summary += "1. Investigate top error codes above\n"
    basic_summary += "2. Check services with highest alert frequency\n"
    basic_summary += "3. Review recent code changes or deployments\n"
    basic_summary += "4. Use 'search_knowledge' to find relevant runbooks\n"

    return basic_summary


def analyze_alerts_with_gemini(df: pd.DataFrame) -> str:
    """Use Gemini AI to analyze alerts with intelligent context"""
    config = load_config()
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        logger.warning("GEMINI_API_KEY not set, returning enhanced basic summary")
        return generate_enhanced_summary(df)

    try:
        genai.configure(api_key=api_key)
        model_name = config.get("gemini", {}).get("model", "gemini-2.0-flash-exp")
        model = genai.GenerativeModel(model_name)

        # Load prompt template
        system_prompt = load_prompt_template()

        # Get intelligent context enrichment
        context_enrichment = get_alert_context_enrichment(df)

        # Prepare alert data for analysis
        alert_summary = f"""
# Alert Data for Analysis

## Recent Alerts (Last 30)
{df.tail(30).to_string()}

## Statistics
- Total alerts: {len(df)}
- Unique services: {df['service'].nunique()}
- Unique regions: {df['region'].nunique()}
- Unique error codes: {df['code'].nunique()}

## Top Error Codes
{df['code'].value_counts().head(10).to_string()}

## Top Services
{df['service'].value_counts().head(10).to_string()}

## Regional Distribution
{df['region'].value_counts().to_string()}

## Severity Distribution
{df['severity'].value_counts().to_string()}

{context_enrichment}
"""

        prompt = f"{system_prompt}\n\n{alert_summary}\n\nProvide a comprehensive SRE analysis, taking into account the Alert Intelligence Context provided."

        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        logger.error(f"Error calling Gemini API: {e}")
        return generate_enhanced_summary(df)


def generate_basic_summary(df: pd.DataFrame) -> str:
    """Generate basic summary without AI"""
    summary = f"""
🚨 **Alert Summary**

📊 **Statistics**
- Total Alerts: {len(df)}
- Unique Services: {df['service'].nunique()}
- Unique Regions: {df['region'].nunique()}
- Unique Error Codes: {df['code'].nunique()}

🔥 **Top Error Codes**
{df['code'].value_counts().head(5).to_string()}

🌍 **Regional Distribution**
{df['region'].value_counts().to_string()}

⚠️ **Severity Breakdown**
{df['severity'].value_counts().to_string()}

🧩 **Recommendations**
1. Investigate top error codes
2. Check services with highest alert frequency
3. Review recent code changes or deployments
"""
    return summary


def today():
    """Analyze today's alerts with AI assistance"""
    console.print("\n🔍 [bold blue]Loading alerts data...[/bold blue]")

    # Auto-ingest from Slack if configured and data is stale
    if should_refresh_from_slack():
        console.print("📥 [yellow]Refreshing alerts from Slack...[/yellow]")
        result = auto_ingest_alerts()
        if result.get("status") == "success":
            console.print(
                f"✅ [green]Fetched {result['alerts_parsed']} new alerts[/green]"
            )

    try:
        alerts_path = get_data_path("alerts.csv")
        df = pd.read_csv(alerts_path)
        df['timestamp'] = pd.to_datetime(df['timestamp'])

        # Get last 24 hours of data
        latest = df.tail(50)

        console.print(f"✅ Loaded {len(latest)} recent alerts\n")

        # Display quick stats table
        stats_table = Table(title="📊 Quick Stats")
        stats_table.add_column("Metric", style="cyan")
        stats_table.add_column("Value", style="magenta")

        stats_table.add_row("Total Alerts", str(len(latest)))
        stats_table.add_row("Unique Services", str(latest['service'].nunique()))
        stats_table.add_row("Unique Regions", str(latest['region'].nunique()))
        stats_table.add_row("Unique Error Codes", str(latest['code'].nunique()))

        console.print(stats_table)
        console.print()

        # Get AI analysis
        console.print("🧠 [bold green]Analyzing with Gemini AI...[/bold green]\n")
        analysis = analyze_alerts_with_gemini(latest)

        # Display analysis in a panel
        console.print(Panel(analysis, title="🤖 AI Analysis", border_style="green"))

    except FileNotFoundError:
        console.print(f"[red]❌ Error: alerts.csv not found at {alerts_path}[/red]")
    except Exception as e:
        console.print(f"[red]❌ Error: {e}[/red]")
        logger.exception("Error in today command")


if __name__ == "__main__":
    today()
