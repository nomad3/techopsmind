"""
Automatic Slack Ingestion Service
Runs hourly ingestion for both critical alerts and ops messages
Can be run as a background service or scheduled via cron
"""
import os
import time
import schedule
from datetime import datetime, timedelta
from typing import Dict

from .slack_ingestion import SlackAlertIngestion
from .slack_ops_ingestion import SlackOpsIngestion
from .knowledge_base import KnowledgeBase
from .utils import logger


class AutoIngestionService:
    """Manages automatic hourly ingestion for Slack channels and Confluence"""

    def __init__(self):
        self.alert_ingestion = SlackAlertIngestion()
        self.ops_ingestion = SlackOpsIngestion()
        self.knowledge_base = KnowledgeBase()
        self.last_alert_ingest = None
        self.last_ops_ingest = None
        self.last_confluence_sync = None

    def ingest_alerts(self) -> Dict:
        """Ingest last 2 hours of critical alerts (overlap ensures no gaps)"""
        logger.info("Starting hourly critical alerts ingestion...")

        try:
            result = self.alert_ingestion.ingest_alerts(hours=2)
            self.last_alert_ingest = datetime.now()

            if result["status"] == "success":
                logger.info(f"✅ Alert ingestion complete: {result.get('alerts_parsed', 0)} alerts")
            else:
                logger.error(f"❌ Alert ingestion failed: {result.get('error')}")

            return result

        except Exception as e:
            logger.error(f"Error in alert ingestion: {e}")
            return {"status": "error", "error": str(e)}

    def ingest_ops_messages(self) -> Dict:
        """Ingest last 2 days of ops messages (overlap ensures no gaps)"""
        logger.info("Starting hourly ops messages ingestion...")

        try:
            result = self.ops_ingestion.ingest_to_vector_store(days=2)
            self.last_ops_ingest = datetime.now()

            if result["status"] == "success":
                logger.info(f"✅ Ops ingestion complete: {result.get('messages_stored', 0)} messages")
            else:
                logger.error(f"❌ Ops ingestion failed: {result.get('error')}")

            return result

        except Exception as e:
            logger.error(f"Error in ops ingestion: {e}")
            return {"status": "error", "error": str(e)}

    def sync_confluence(self) -> Dict:
        """Sync Confluence documentation (runs less frequently - daily)"""
        logger.info("Starting Confluence documentation sync...")

        try:
            result = self.knowledge_base.sync_from_confluence()
            self.last_confluence_sync = datetime.now()

            if result["status"] == "success":
                logger.info(f"✅ Confluence sync complete: {result.get('synced_count', 0)} pages")
            else:
                logger.error(f"❌ Confluence sync failed: {result.get('error')}")

            return result

        except Exception as e:
            logger.error(f"Error in Confluence sync: {e}")
            return {"status": "error", "error": str(e)}

    def run_hourly_ingestion(self, sync_confluence: bool = False) -> Dict:
        """Run ingestions (Slack every hour, Confluence optional)"""
        logger.info(f"{'='*60}")
        logger.info(f"HOURLY INGESTION STARTED - {datetime.now().isoformat()}")
        logger.info(f"{'='*60}")

        results = {
            "timestamp": datetime.now().isoformat(),
            "alert_ingestion": {},
            "ops_ingestion": {},
            "confluence_sync": None
        }

        # Ingest critical alerts (last 2 hours)
        logger.info("1/3: Ingesting critical alerts...")
        results["alert_ingestion"] = self.ingest_alerts()

        # Ingest ops messages (last 2 days for overlap)
        logger.info("2/3: Ingesting ops messages...")
        results["ops_ingestion"] = self.ingest_ops_messages()

        # Optionally sync Confluence (daily, not hourly)
        if sync_confluence:
            logger.info("3/3: Syncing Confluence documentation...")
            results["confluence_sync"] = self.sync_confluence()

        # Summary
        alert_count = results["alert_ingestion"].get("alerts_parsed", 0)
        ops_count = results["ops_ingestion"].get("messages_stored", 0)
        confluence_count = results.get("confluence_sync", {}).get("synced_count", 0) if sync_confluence else "skipped"

        logger.info(f"{'='*60}")
        logger.info(f"HOURLY INGESTION COMPLETE")
        logger.info(f"  Alerts: {alert_count}")
        logger.info(f"  Ops Messages: {ops_count}")
        if sync_confluence:
            logger.info(f"  Confluence Pages: {confluence_count}")
        logger.info(f"  Next run: {datetime.now().replace(minute=0, second=0) + timedelta(hours=1)}")
        logger.info(f"{'='*60}")

        return results

    def start_scheduler(self, run_immediately: bool = True):
        """Start the scheduler (blocking)"""
        logger.info("Starting Auto-Ingestion Service...")
        logger.info(f"Schedule:")
        logger.info(f"  - Slack: Every hour")
        logger.info(f"  - Confluence: Daily at 2:00 AM")
        logger.info(f"Channels: #critical-alerts-review + #apps-ops2 + Confluence")
        logger.info(f"{'='*60}")

        # Schedule hourly Slack ingestion
        schedule.every().hour.at(":00").do(lambda: self.run_hourly_ingestion(sync_confluence=False))

        # Schedule daily Confluence sync at 2 AM
        schedule.every().day.at("02:00").do(lambda: self.run_hourly_ingestion(sync_confluence=True))

        # Optionally run immediately
        if run_immediately:
            logger.info("Running initial ingestion...")
            self.run_hourly_ingestion(sync_confluence=False)

        logger.info("Scheduler started. Press Ctrl+C to stop.")

        # Run scheduler loop
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            logger.info("\nScheduler stopped by user")

    def run_once(self) -> Dict:
        """Run ingestion once (for testing or cron)"""
        return self.run_hourly_ingestion()


def main():
    """CLI for auto-ingestion service"""
    from rich.console import Console
    import sys
    from datetime import timedelta

    console = Console()

    if len(sys.argv) < 2:
        console.print("[red]Usage: python -m integral_sre.slack_auto_ingestion <command>[/red]")
        console.print("\nCommands:")
        console.print("  start       - Start hourly scheduler (blocking)")
        console.print("  run-once    - Run ingestion once and exit")
        console.print("  test        - Test configuration")
        return 1

    command = sys.argv[1].lower()

    service = AutoIngestionService()

    if command == "start":
        console.print("\n🚀 [bold blue]Starting Auto-Ingestion Scheduler[/bold blue]\n")
        console.print("Schedule: Every hour on the hour")
        console.print("Channels:")
        console.print("  - #critical-alerts-review (last 2 hours)")
        console.print("  - #apps-ops2 (last 2 days)")
        console.print("\nPress Ctrl+C to stop\n")

        service.start_scheduler(run_immediately=True)

    elif command == "run-once":
        console.print("\n🔄 [bold blue]Running Hourly Ingestion (Once)[/bold blue]\n")

        result = service.run_once()

        alert_status = result["alert_ingestion"].get("status")
        ops_status = result["ops_ingestion"].get("status")

        if alert_status == "success" and ops_status == "success":
            console.print("[green]✅ Ingestion complete![/green]")
            console.print(f"\nAlerts: {result['alert_ingestion'].get('alerts_parsed', 0)}")
            console.print(f"Ops Messages: {result['ops_ingestion'].get('messages_stored', 0)}")
        else:
            console.print("[red]❌ Ingestion had errors[/red]")
            if alert_status != "success":
                console.print(f"Alert error: {result['alert_ingestion'].get('error')}")
            if ops_status != "success":
                console.print(f"Ops error: {result['ops_ingestion'].get('error')}")

    elif command == "test":
        console.print("\n🧪 [bold blue]Testing Configuration[/bold blue]\n")

        # Test alert channel
        console.print("Testing critical alerts channel...")
        if service.alert_ingestion.is_configured():
            console.print(f"  ✅ Alert channel configured: {service.alert_ingestion.channel_id}")
        else:
            console.print("  ❌ Alert channel not configured")

        # Test ops channel
        console.print("\nTesting ops channel...")
        if service.ops_ingestion.is_configured():
            console.print(f"  ✅ Ops channel configured: {service.ops_ingestion.ops_channel_id}")
        else:
            console.print("  ❌ Ops channel not configured")

        # Test bot token
        console.print("\nTesting Slack bot token...")
        if os.getenv("SLACK_BOT_TOKEN"):
            console.print("  ✅ Bot token present")
        else:
            console.print("  ❌ Bot token missing")

    else:
        console.print(f"[red]Unknown command: {command}[/red]")
        return 1

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
