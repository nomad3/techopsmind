"""
Incident triage module for Integral SRE Assistant
"""
import typer
import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
import google.generativeai as genai
import os
from .utils import load_config, get_data_path, load_prompt_template, logger

console = Console()


def triage_service_with_gemini(service: str, incidents_df: pd.DataFrame, alerts_df: pd.DataFrame) -> str:
    """Use Gemini AI to triage service incidents"""
    config = load_config()
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        logger.warning("GEMINI_API_KEY not set, returning basic analysis")
        return generate_basic_triage(service, incidents_df, alerts_df)

    try:
        genai.configure(api_key=api_key)
        model_name = config.get("gemini", {}).get("model", "gemini-2.0-flash-exp")
        model = genai.GenerativeModel(model_name)

        system_prompt = load_prompt_template()

        # Filter data for the service
        service_incidents = incidents_df[incidents_df['service'].str.contains(service, case=False, na=False)]
        service_alerts = alerts_df[alerts_df['service'].str.contains(service, case=False, na=False)]

        triage_data = f"""
# Service Triage Analysis: {service}

## Recent Incidents ({len(service_incidents)})
{service_incidents.to_string() if not service_incidents.empty else "No recent incidents"}

## Recent Alerts (Last 20)
{service_alerts.tail(20).to_string() if not service_alerts.empty else "No recent alerts"}

## Incident Status Summary
{service_incidents['status'].value_counts().to_string() if not service_incidents.empty else "N/A"}

## Common Root Causes
{service_incidents['root_cause'].value_counts().to_string() if not service_incidents.empty else "N/A"}

## Alert Patterns
- Total alerts: {len(service_alerts)}
- Unique error codes: {service_alerts['code'].nunique() if not service_alerts.empty else 0}
- Severity distribution: {service_alerts['severity'].value_counts().to_dict() if not service_alerts.empty else {}}

**Task**: Provide triage recommendations for the {service} service, including:
1. Assessment of current incidents
2. Correlation between alerts and incidents
3. Priority actions
4. Investigation steps
5. Preventive measures
"""

        response = model.generate_content(f"{system_prompt}\n\n{triage_data}")
        return response.text

    except Exception as e:
        logger.error(f"Error calling Gemini API: {e}")
        return generate_basic_triage(service, incidents_df, alerts_df)


def generate_basic_triage(service: str, incidents_df: pd.DataFrame, alerts_df: pd.DataFrame) -> str:
    """Generate basic triage without AI"""
    service_incidents = incidents_df[incidents_df['service'].str.contains(service, case=False, na=False)]
    service_alerts = alerts_df[alerts_df['service'].str.contains(service, case=False, na=False)]

    summary = f"""
🔍 **Triage Analysis: {service}**

📊 **Overview**
- Recent Incidents: {len(service_incidents)}
- Recent Alerts: {len(service_alerts)}

🚨 **Incident Status**
{service_incidents['status'].value_counts().to_string() if not service_incidents.empty else "No incidents"}

🔧 **Common Root Causes**
{service_incidents['root_cause'].value_counts().head(3).to_string() if not service_incidents.empty else "N/A"}

⚠️ **Top Alert Codes**
{service_alerts['code'].value_counts().head(5).to_string() if not service_alerts.empty else "No alerts"}

🧩 **Recommendations**
1. Review open and in-progress incidents
2. Check for recurring root causes
3. Correlate alert patterns with incident timelines
4. Update runbooks based on recent resolutions
"""
    return summary


def triage(service: str):
    """Triage incidents and alerts for a specific service"""
    console.print(f"\n🔍 [bold blue]Triaging service: {service}[/bold blue]\n")

    try:
        incidents_path = get_data_path("incidents.csv")
        alerts_path = get_data_path("alerts.csv")

        incidents_df = pd.read_csv(incidents_path)
        alerts_df = pd.read_csv(alerts_path)

        # Check if data is empty
        if incidents_df.empty and alerts_df.empty:
            console.print("[yellow]⚠️  No data available[/yellow]")
            console.print("\n💡 To populate data:")
            console.print("  1. Ingest alerts from Slack:")
            console.print("     poetry run python -m integral_sre.slack_ingestion ingest")
            console.print("  2. Add incidents manually to: integral_sre/data/incidents.csv")
            return

        # Convert timestamps
        if not incidents_df.empty and 'timestamp' in incidents_df.columns:
            incidents_df['timestamp'] = pd.to_datetime(incidents_df['timestamp'])
        if not alerts_df.empty and 'timestamp' in alerts_df.columns:
            alerts_df['timestamp'] = pd.to_datetime(alerts_df['timestamp'])

        # Filter for service
        service_incidents = incidents_df[incidents_df['service'].str.contains(service, case=False, na=False)] if not incidents_df.empty else pd.DataFrame()
        service_alerts = alerts_df[alerts_df['service'].str.contains(service, case=False, na=False)] if not alerts_df.empty else pd.DataFrame()

        if service_incidents.empty and service_alerts.empty:
            console.print(f"[yellow]⚠️ No data found for service: {service}[/yellow]")

            if not incidents_df.empty or not alerts_df.empty:
                console.print("\n💡 Available services:")
                all_services = set()
                if not incidents_df.empty:
                    all_services.update(incidents_df['service'].unique())
                if not alerts_df.empty:
                    all_services.update(alerts_df['service'].unique())
                for svc in list(all_services)[:10]:
                    console.print(f"  - {svc}")
            return

        # Display quick overview
        overview_table = Table(title=f"📊 Service Overview: {service}")
        overview_table.add_column("Metric", style="cyan")
        overview_table.add_column("Value", style="magenta")

        overview_table.add_row("Total Incidents", str(len(service_incidents)))
        overview_table.add_row("Total Alerts", str(len(service_alerts)))
        overview_table.add_row("Open Incidents", str(len(service_incidents[service_incidents['status'] != 'RESOLVED'])))

        console.print(overview_table)
        console.print()

        # Get AI triage
        console.print("🧠 [bold green]Performing AI triage analysis...[/bold green]\n")
        analysis = triage_service_with_gemini(service, incidents_df, alerts_df)

        console.print(Panel(analysis, title="🤖 Triage Analysis", border_style="green"))

    except FileNotFoundError as e:
        console.print(f"[red]❌ Error: Data file not found - {e}[/red]")
    except Exception as e:
        console.print(f"[red]❌ Error: {e}[/red]")
        logger.exception("Error in triage command")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        triage(sys.argv[1])
    else:
        console.print("[red]Usage: python triage.py <service_name>[/red]")
