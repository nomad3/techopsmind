"""
Comprehensive test suite for Slack alerts ingestion
"""
import os
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

load_dotenv()
console = Console()


def check_configuration():
    """Check if Slack is properly configured"""
    console.print("\n" + "="*80)
    console.print("TEST 1: Configuration Check")
    console.print("="*80)

    bot_token = os.getenv("SLACK_BOT_TOKEN")
    channel_id = os.getenv("SLACK_ALERT_CHANNEL_ID")

    table = Table(title="Slack Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Value", style="yellow")

    if bot_token:
        table.add_row("SLACK_BOT_TOKEN", "✅ Configured", f"{bot_token[:15]}...")
    else:
        table.add_row("SLACK_BOT_TOKEN", "❌ Missing", "Not set")

    if channel_id:
        table.add_row("SLACK_ALERT_CHANNEL_ID", "✅ Configured", channel_id)
    else:
        table.add_row("SLACK_ALERT_CHANNEL_ID", "❌ Missing", "Not set")

    console.print(table)

    if not bot_token or not channel_id:
        console.print("\n[red]❌ Slack not fully configured[/red]")
        console.print("\nTo configure Slack:")
        console.print("1. See SLACK_BOT_SETUP.md for instructions")
        console.print("2. Add credentials to .env file")
        return False

    console.print("\n[green]✅ Slack is configured[/green]")
    return True


def test_connection():
    """Test Slack API connection"""
    console.print("\n" + "="*80)
    console.print("TEST 2: Connection Test")
    console.print("="*80)

    from opsmind.slack_ingestion import test_connection

    result = test_connection()

    if result["status"] == "success":
        console.print(Panel(
            f"✅ Connected to Slack\n\n"
            f"Bot User: {result['bot_user']}\n"
            f"Channel: {result['channel_name']}\n"
            f"Bot in channel: {result.get('bot_in_channel', 'Unknown')}",
            title="Connection Test",
            border_style="green"
        ))
        return True
    else:
        console.print(Panel(
            f"❌ Connection Failed\n\n"
            f"Error: {result.get('error', 'Unknown')}\n\n"
            f"{result.get('message', '')}",
            title="Connection Test",
            border_style="red"
        ))
        return False


def test_ingestion(hours=1):
    """Test alert ingestion"""
    console.print("\n" + "="*80)
    console.print(f"TEST 3: Alert Ingestion (Last {hours}h)")
    console.print("="*80)

    from opsmind.slack_ingestion import SlackAlertIngestion

    ingestion = SlackAlertIngestion()

    if not ingestion.is_configured():
        console.print("[red]❌ Slack not configured - skipping ingestion test[/red]")
        return False

    console.print(f"📥 Fetching alerts from last {hours} hour(s)...")

    result = ingestion.ingest_alerts(hours=hours)

    if result["status"] == "success":
        console.print(Panel(
            f"✅ Ingestion Complete\n\n"
            f"Messages fetched: {result['messages_fetched']}\n"
            f"Alerts parsed: {result['alerts_parsed']}\n"
            f"Channel: #{result['channel']}\n"
            f"Saved to: {result['csv_path']}",
            title="Ingestion Complete",
            border_style="green"
        ))
        return result
    else:
        console.print(Panel(
            f"❌ Ingestion Failed\n\n"
            f"Error: {result.get('error', 'Unknown')}\n\n"
            f"{result.get('message', '')}",
            title="Ingestion Failed",
            border_style="red"
        ))
        return False


def test_stats():
    """Test ingestion statistics"""
    console.print("\n" + "="*80)
    console.print("TEST 4: Ingestion Statistics")
    console.print("="*80)

    from opsmind.slack_ingestion import SlackAlertIngestion

    ingestion = SlackAlertIngestion()
    stats = ingestion.get_ingestion_stats()

    if stats["status"] == "success":
        table = Table(title="Alert Statistics")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Total Alerts", str(stats["total_alerts"]))
        table.add_row("Last 24 Hours", str(stats["last_24h"]))
        table.add_row("Last 7 Days", str(stats["last_7d"]))
        table.add_row("Unique Services", str(stats["services"]))
        table.add_row("Regions", str(stats["regions"]))
        table.add_row("Oldest Alert", stats["oldest_alert"] or "N/A")
        table.add_row("Newest Alert", stats["newest_alert"] or "N/A")

        console.print(table)
        console.print(f"\n📁 Storage: {stats['csv_path']}")
        return True
    else:
        console.print(f"[yellow]{stats.get('message', 'No data available')}[/yellow]")
        return False


def test_mcp_tool():
    """Test MCP tool integration"""
    console.print("\n" + "="*80)
    console.print("TEST 5: MCP Tool Integration")
    console.print("="*80)

    import asyncio
    from opsmind.mcp_server import handle_ingest_slack_alerts

    async def run_test():
        console.print("🔧 Testing ingest_slack_alerts MCP tool...")

        try:
            result = await handle_ingest_slack_alerts({"hours": 1})
            text = result[0].text

            if "✅" in text:
                console.print("\n[green]✅ MCP tool works correctly[/green]")
                console.print("\nTool output preview:")
                console.print(text[:200] + "...")
                return True
            elif "❌ **Slack Not Configured**" in text:
                console.print("\n[yellow]⚠️  Slack not configured (expected)[/yellow]")
                return False
            else:
                console.print("\n[red]❌ Unexpected tool response[/red]")
                console.print(text[:200])
                return False

        except Exception as e:
            console.print(f"\n[red]❌ MCP tool error: {e}[/red]")
            return False

    return asyncio.run(run_test())


def test_analyze_alerts():
    """Test that analyze_alerts uses real Slack data"""
    console.print("\n" + "="*80)
    console.print("TEST 6: Analyze Alerts with Real Data")
    console.print("="*80)

    try:
        import pandas as pd
        from pathlib import Path

        alerts_path = "integral_sre/data/alerts.csv"

        if not Path(alerts_path).exists():
            console.print("[yellow]⚠️  No alerts.csv found - ingest alerts first[/yellow]")
            return False

        df = pd.read_csv(alerts_path)
        console.print(f"\n✅ Found {len(df)} total alerts in database")

        # Show sample
        if len(df) > 0:
            console.print("\n📋 Sample alerts (most recent):")
            table = Table()
            table.add_column("Timestamp", style="cyan")
            table.add_column("Region", style="yellow")
            table.add_column("Service", style="green")
            table.add_column("Code", style="red")
            table.add_column("Severity", style="magenta")

            for _, row in df.tail(5).iterrows():
                table.add_row(
                    str(row['timestamp'])[:19],
                    row['region'],
                    row['service'],
                    row['code'],
                    str(row['severity'])
                )

            console.print(table)
            return True

    except Exception as e:
        console.print(f"[red]❌ Error: {e}[/red]")
        return False


def main():
    """Run all tests"""
    console.print("\n" + "🧪"*40)
    console.print("SLACK INTEGRATION TEST SUITE")
    console.print("🧪"*40)

    results = []

    # Test 1: Configuration
    configured = check_configuration()
    results.append(("Configuration", configured))

    if not configured:
        console.print("\n[yellow]⚠️  Skipping remaining tests - Slack not configured[/yellow]")
        console.print("\n📖 See SLACK_BOT_SETUP.md for setup instructions")
        return 1

    # Test 2: Connection
    connected = test_connection()
    results.append(("Connection", connected))

    if not connected:
        console.print("\n[red]❌ Connection failed - stopping tests[/red]")
        return 1

    # Test 3: Ingestion
    ingestion_result = test_ingestion(hours=1)
    results.append(("Ingestion", bool(ingestion_result)))

    # Test 4: Statistics
    stats_ok = test_stats()
    results.append(("Statistics", stats_ok))

    # Test 5: MCP Tool
    mcp_ok = test_mcp_tool()
    results.append(("MCP Tool", mcp_ok))

    # Test 6: Analyze Alerts
    analyze_ok = test_analyze_alerts()
    results.append(("Analyze Alerts", analyze_ok))

    # Summary
    console.print("\n" + "="*80)
    console.print("TEST SUMMARY")
    console.print("="*80)

    summary_table = Table(title="Test Results")
    summary_table.add_column("Test", style="cyan")
    summary_table.add_column("Result", style="green")

    passed = 0
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        if result:
            passed += 1
        summary_table.add_row(test_name, status)

    console.print(summary_table)
    console.print(f"\n📊 Score: {passed}/{total} tests passed")

    if passed == total:
        console.print("\n[green]🎉 All tests passed! Slack integration is working.[/green]")
        console.print("\n📋 Next steps:")
        console.print("1. ✅ Slack ingestion working")
        console.print("2. 🚀 Use with Gemini CLI: gemini")
        console.print("3. 💬 Try: 'Analyze recent alerts'")
        console.print("4. 💬 Try: 'Refresh alerts from Slack'")
        return 0
    elif passed > 0:
        console.print(f"\n[yellow]⚠️  {total - passed} test(s) failed[/yellow]")
        console.print("\n📋 Check logs: tail -f integral_sre.log")
        return 1
    else:
        console.print("\n[red]❌ All tests failed[/red]")
        console.print("\n📖 See SLACK_BOT_SETUP.md for troubleshooting")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
