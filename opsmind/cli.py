"""
Main CLI application for Integral SRE Assistant
"""
import typer
from typing import Optional
from rich.console import Console
from . import __version__, __description__
from .alerts import today as alerts_today
from .triage import triage as triage_service
from .runbooks import runbook as get_runbook
from .digest import digest as generate_digest, DigestFormat

# Create main Typer app
app = typer.Typer(
    name="integral-sre",
    help=__description__,
    add_completion=False,
    rich_markup_mode="rich",
)

console = Console()


@app.command("version")
def version():
    """
    Show version information
    """
    console.print(f"\n[bold cyan]Integral SRE Assistant[/bold cyan]")
    console.print(f"Version: [green]{__version__}[/green]\n")


@app.command("alerts")
def alerts():
    """
    📊 Analyze today's alerts with AI assistance

    Loads recent alerts from the data source and uses Gemini AI
    to provide insights, patterns, and recommendations.
    """
    alerts_today()


@app.command("triage")
def triage(
    service: str = typer.Argument(
        ...,
        help="Service name to triage (e.g., sgfxiadp14, ppfxiadp75)",
    )
):
    """
    🔍 Triage incidents and alerts for a specific service

    Analyzes recent incidents and alerts for a given service,
    correlates patterns, and provides AI-powered recommendations.

    Example:
        integral-sre triage sgfxiadp14
    """
    triage_service(service)


@app.command("runbook")
def runbook(
    service: str = typer.Argument(
        ...,
        help="Service name to retrieve runbook for",
    )
):
    """
    📖 Fetch runbook documentation from Confluence

    Retrieves the latest runbook documentation for a service
    from Confluence. Requires Confluence credentials to be configured.

    Example:
        integral-sre runbook sgfxiadp14
    """
    get_runbook(service)


@app.command("digest")
def digest(
    format: DigestFormat = typer.Option(
        DigestFormat.console,
        "--format",
        "-f",
        help="Output format: console or slack",
    )
):
    """
    📰 Generate daily SRE operational digest

    Creates a comprehensive digest combining:
    - Alert summary (last 24h)
    - Incident status
    - Capacity alerts
    - Recent Confluence documentation updates

    Use --format slack to send digest to Slack webhook.

    Examples:
        integral-sre digest
        integral-sre digest --format slack
    """
    generate_digest(format)


@app.command("setup")
def setup():
    """
    🔧 Interactive setup wizard

    Guides you through configuring Gemini API, Confluence, and Slack credentials.
    """
    from pathlib import Path
    import os

    console.print("\n[bold cyan]🔧 Integral SRE Assistant Setup[/bold cyan]\n")

    env_path = Path(".env")
    env_example_path = Path(".env.example")

    if env_path.exists():
        console.print("[yellow]⚠️  .env file already exists[/yellow]")
        overwrite = typer.confirm("Do you want to overwrite it?")
        if not overwrite:
            console.print("[green]Setup cancelled[/green]")
            return

    console.print("This wizard will help you configure the SRE Assistant.\n")

    # Gemini API Key
    console.print("[bold]1. Gemini API Configuration[/bold]")
    gemini_key = typer.prompt("Enter your Gemini API key", default=os.getenv("GEMINI_API_KEY", ""))

    # Confluence
    console.print("\n[bold]2. Confluence Configuration[/bold]")
    confluence_url = typer.prompt("Confluence URL", default=os.getenv("CONFLUENCE_URL", "https://confluence.integral.internal"))
    confluence_user = typer.prompt("Confluence username/email", default=os.getenv("CONFLUENCE_USER", ""))
    confluence_token = typer.prompt("Confluence API token", default=os.getenv("CONFLUENCE_TOKEN", ""), hide_input=True)

    # Slack
    console.print("\n[bold]3. Slack Configuration[/bold]")
    slack_webhook = typer.prompt("Slack webhook URL", default=os.getenv("SLACK_WEBHOOK_URL", ""))

    # Write .env file
    env_content = f"""# Gemini API Configuration
GEMINI_API_KEY={gemini_key}

# Confluence Configuration
CONFLUENCE_URL={confluence_url}
CONFLUENCE_USER={confluence_user}
CONFLUENCE_TOKEN={confluence_token}

# Slack Configuration
SLACK_WEBHOOK_URL={slack_webhook}

# Environment
ENVIRONMENT=production

# Logging
LOG_LEVEL=INFO
LOG_FILE=integral_sre.log
"""

    with open(env_path, "w") as f:
        f.write(env_content)

    console.print("\n[bold green]✅ Configuration saved to .env[/bold green]")
    console.print("\n[cyan]You can now run commands like:[/cyan]")
    console.print("  • integral-sre alerts")
    console.print("  • integral-sre triage <service>")
    console.print("  • integral-sre digest\n")


def main():
    """Main entry point for the CLI"""
    app()


if __name__ == "__main__":
    main()
