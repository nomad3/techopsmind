"""
Slack Alerts Ingestion Module
Fetches alerts from Slack channels and stores them for analysis
"""
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
import pandas as pd
from pathlib import Path

from .slack_alerts import parse_slack_alert
from .utils import logger, load_config


class SlackAlertIngestion:
    """Handles fetching and storing alerts from Slack channels"""

    def __init__(self):
        self.bot_token = os.getenv("SLACK_BOT_TOKEN")
        self.channel_id = os.getenv("SLACK_ALERT_CHANNEL_ID")
        self.client = None

        if self.bot_token:
            self.client = WebClient(token=self.bot_token)
            logger.info("Slack client initialized")
        else:
            logger.warning("SLACK_BOT_TOKEN not configured")

        config = load_config()
        self.alerts_path = config.get("data", {}).get("alerts_path", "integral_sre/data/alerts.csv")

    def is_configured(self) -> bool:
        """Check if Slack integration is properly configured"""
        return bool(self.bot_token and self.channel_id and self.client)

    def get_channel_name(self) -> Optional[str]:
        """Get the channel name from channel ID"""
        if not self.is_configured():
            return None

        try:
            response = self.client.conversations_info(channel=self.channel_id)
            return response["channel"]["name"]
        except SlackApiError as e:
            logger.error(f"Error getting channel info: {e}")
            return None

    def fetch_messages(
        self,
        hours: int = 24,
        limit: int = 100000,  # Increased from 1000 to allow full history
        use_pagination: bool = True  # Add delay between requests for rate limits
    ) -> List[Dict]:
        """
        Fetch messages from Slack channel within the specified time window

        Args:
            hours: Number of hours to look back
            limit: Maximum number of messages to fetch (default: 100,000)
            use_pagination: If True, add delay between API calls to respect rate limits

        Returns:
            List of message dictionaries

        Note: Uses pagination to respect Slack API rate limits
        With use_pagination=True, adds 1s delay between requests
        """
        if not self.is_configured():
            logger.warning("Slack not configured - cannot fetch messages")
            return []

        try:
            import time

            # Calculate oldest timestamp (Unix timestamp)
            oldest = datetime.now() - timedelta(hours=hours)
            oldest_ts = oldest.timestamp()

            logger.info(
                f"Fetching messages from channel {self.channel_id} "
                f"since {oldest.isoformat()}"
            )

            messages = []
            cursor = None
            fetched_count = 0
            page_count = 0

            while fetched_count < limit:
                # Fetch messages with pagination
                kwargs = {
                    "channel": self.channel_id,
                    "oldest": str(oldest_ts),
                    "limit": min(200, limit - fetched_count)  # Max 200 per request
                }

                if cursor:
                    kwargs["cursor"] = cursor

                # Add delay for rate limiting (except first request)
                if use_pagination and page_count > 0:
                    logger.debug(f"Rate limit delay: 1s before page {page_count + 1}")
                    time.sleep(1)  # 1 second between requests

                response = self.client.conversations_history(**kwargs)

                batch = response["messages"]
                messages.extend(batch)
                fetched_count += len(batch)
                page_count += 1

                logger.info(f"Fetched {len(batch)} messages (total: {fetched_count}, page: {page_count})")

                # Check if there are more messages
                if not response.get("has_more", False):
                    break

                cursor = response.get("response_metadata", {}).get("next_cursor")
                if not cursor:
                    break

            logger.info(f"Total messages fetched: {len(messages)} in {page_count} pages")
            return messages

        except SlackApiError as e:
            logger.error(f"Error fetching Slack messages: {e}")
            return []

    def parse_messages(self, messages: List[Dict]) -> List[Dict]:
        """
        Parse Slack messages into structured alert data

        Args:
            messages: List of Slack message dictionaries

        Returns:
            List of parsed alert dictionaries
        """
        alerts = []

        for msg in messages:
            # Extract text from message or attachments
            text = msg.get("text", "")

            # Check if text is in attachments (bot messages)
            if not text and "attachments" in msg:
                attachments = msg.get("attachments", [])
                if attachments and len(attachments) > 0:
                    # Try 'text' field first, fallback to 'fallback'
                    text = attachments[0].get("text", "")
                    if not text:
                        text = attachments[0].get("fallback", "")

            ts = msg.get("ts")

            # Convert Slack timestamp to datetime
            try:
                timestamp = datetime.fromtimestamp(float(ts)) if ts else datetime.now()
            except (ValueError, TypeError):
                timestamp = datetime.now()

            # Parse the alert message
            alert = parse_slack_alert(text, timestamp)

            if alert:
                alerts.append(alert)
            else:
                # Log unparseable messages for debugging
                if text and ("@all" in text or "PROD-" in text):
                    logger.debug(f"Could not parse potential alert: {text[:100]}...")

        logger.info(f"Parsed {len(alerts)} alerts from {len(messages)} messages")
        return alerts

    def save_alerts_to_csv(self, alerts: List[Dict]) -> str:
        """
        Save alerts to CSV file

        Args:
            alerts: List of alert dictionaries

        Returns:
            Path to saved CSV file
        """
        if not alerts:
            logger.warning("No alerts to save")
            return self.alerts_path

        # Create DataFrame
        df = pd.DataFrame(alerts)

        # Ensure directory exists
        Path(self.alerts_path).parent.mkdir(parents=True, exist_ok=True)

        # Load existing alerts if file exists
        if os.path.exists(self.alerts_path):
            try:
                existing_df = pd.read_csv(self.alerts_path)
                # Combine and deduplicate based on timestamp, service, code
                df = pd.concat([existing_df, df], ignore_index=True)
                df = df.drop_duplicates(
                    subset=["timestamp", "service", "code"],
                    keep="last"
                )
                logger.info(f"Merged with existing alerts, total: {len(df)}")
            except Exception as e:
                logger.warning(f"Could not merge with existing alerts: {e}")

        # Sort by timestamp descending
        # Fix: Convert timestamp to string to avoid type comparison errors
        df['timestamp'] = df['timestamp'].astype(str)
        df = df.sort_values("timestamp", ascending=False)

        # Save to CSV
        df.to_csv(self.alerts_path, index=False)
        logger.info(f"Saved {len(df)} alerts to {self.alerts_path}")

        return self.alerts_path

    def ingest_alerts(self, hours: int = 24, use_pagination: bool = True) -> Dict:
        """
        Main ingestion function: fetch, parse, and store alerts

        Args:
            hours: Number of hours to look back

        Returns:
            Dictionary with ingestion statistics
        """
        if not self.is_configured():
            return {
                "status": "error",
                "error": "Slack not configured",
                "message": "Set SLACK_BOT_TOKEN and SLACK_ALERT_CHANNEL_ID in .env"
            }

        try:
            # Fetch messages with pagination support
            messages = self.fetch_messages(hours=hours, use_pagination=use_pagination)

            if not messages:
                return {
                    "status": "success",
                    "messages_fetched": 0,
                    "alerts_parsed": 0,
                    "message": "No messages found in time window"
                }

            # Parse alerts
            alerts = self.parse_messages(messages)

            # Save to CSV
            csv_path = self.save_alerts_to_csv(alerts) if alerts else None

            # Also save to vector store
            vector_stored = 0
            if alerts:
                try:
                    from .knowledge_base import KnowledgeBase
                    import gc
                    kb = KnowledgeBase()

                    # Prepare documents for vector store
                    documents = []
                    metadatas = []
                    ids = []

                    for idx, alert in enumerate(alerts):
                        # Create semantic-rich document
                        doc = f"""Alert: {alert['code']}
Service: {alert['service']}
Region: {alert['region']}
Severity: {alert['severity']}
Count: {alert['count']}
Time: {alert['timestamp']}
Message: {alert['message'][:500]}""".strip()

                        documents.append(doc)
                        metadatas.append({
                            "code": alert['code'],
                            "service": alert['service'],
                            "region": alert['region'],
                            "severity": str(alert['severity']),
                            "count": str(alert['count']),
                            "timestamp": alert['timestamp'].isoformat()
                        })
                        ids.append(f"alert_{alert['timestamp'].timestamp()}_{idx}")

                    # Get or create collection
                    collection = kb.client.get_or_create_collection(
                        name="slack_messages",
                        metadata={"description": "Slack alert messages"}
                    )

                    # Generate embeddings in batches
                    batch_size = 100
                    for i in range(0, len(documents), batch_size):
                        batch_docs = documents[i:i+batch_size]
                        batch_meta = metadatas[i:i+batch_size]
                        batch_ids = ids[i:i+batch_size]

                        embeddings = kb.embedding_model.encode(batch_docs, show_progress_bar=False)

                        collection.upsert(
                            documents=batch_docs,
                            embeddings=embeddings.tolist(),
                            metadatas=batch_meta,
                            ids=batch_ids
                        )

                    vector_stored = len(alerts)
                    logger.info(f"Stored {vector_stored} alerts to vector store")

                    # Cleanup
                    gc.collect()

                except Exception as e:
                    logger.warning(f"Failed to store to vector store: {e}")

            return {
                "status": "success",
                "messages_fetched": len(messages),
                "alerts_parsed": len(alerts),
                "alerts_stored_vector": vector_stored,
                "csv_path": csv_path,
                "channel": self.get_channel_name() or self.channel_id,
                "time_window_hours": hours,
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error during alert ingestion: {e}")
            return {
                "status": "error",
                "error": str(e),
                "message": "Alert ingestion failed"
            }

    def get_ingestion_stats(self) -> Dict:
        """Get statistics about stored alerts"""
        if not os.path.exists(self.alerts_path):
            return {
                "status": "no_data",
                "message": "No alerts stored yet"
            }

        try:
            df = pd.read_csv(self.alerts_path)

            # Convert timestamp to datetime
            df["timestamp"] = pd.to_datetime(df["timestamp"])

            # Calculate statistics
            now = datetime.now()
            last_24h = df[df["timestamp"] >= (now - timedelta(hours=24))]
            last_7d = df[df["timestamp"] >= (now - timedelta(days=7))]

            return {
                "status": "success",
                "total_alerts": len(df),
                "last_24h": len(last_24h),
                "last_7d": len(last_7d),
                "oldest_alert": df["timestamp"].min().isoformat() if len(df) > 0 else None,
                "newest_alert": df["timestamp"].max().isoformat() if len(df) > 0 else None,
                "services": df["service"].nunique() if len(df) > 0 else 0,
                "regions": df["region"].nunique() if len(df) > 0 else 0,
                "csv_path": self.alerts_path
            }

        except Exception as e:
            logger.error(f"Error getting ingestion stats: {e}")
            return {
                "status": "error",
                "error": str(e)
            }


def test_connection() -> Dict:
    """Test Slack connection and channel access"""
    bot_token = os.getenv("SLACK_BOT_TOKEN")
    channel_id = os.getenv("SLACK_ALERT_CHANNEL_ID")

    if not bot_token:
        return {
            "status": "error",
            "error": "SLACK_BOT_TOKEN not set",
            "message": "Configure Slack bot token in .env file"
        }

    if not channel_id:
        return {
            "status": "error",
            "error": "SLACK_ALERT_CHANNEL_ID not set",
            "message": "Configure channel ID in .env file"
        }

    try:
        client = WebClient(token=bot_token)

        # Test auth
        auth_response = client.auth_test()
        bot_user = auth_response["user"]

        # Test channel access
        channel_response = client.conversations_info(channel=channel_id)
        channel_name = channel_response["channel"]["name"]

        # Check if bot is in channel
        try:
            members = client.conversations_members(channel=channel_id)
            bot_in_channel = auth_response["user_id"] in members["members"]
        except:
            bot_in_channel = None  # Might not have permission to check

        return {
            "status": "success",
            "bot_user": bot_user,
            "channel_id": channel_id,
            "channel_name": f"#{channel_name}",
            "bot_in_channel": bot_in_channel,
            "message": "✅ Slack connection successful"
        }

    except SlackApiError as e:
        return {
            "status": "error",
            "error": str(e.response["error"]),
            "message": f"Slack API error: {e.response['error']}"
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "message": "Failed to connect to Slack"
        }


# CLI functions for testing
def main():
    """CLI for testing Slack ingestion"""
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    import sys

    console = Console()

    if len(sys.argv) < 2:
        console.print("[red]Usage: python -m integral_sre.slack_ingestion <command>[/red]")
        console.print("\nCommands:")
        console.print("  test        - Test Slack connection")
        console.print("  ingest      - Ingest alerts from last 24 hours")
        console.print("  ingest 168  - Ingest alerts from last 7 days")
        console.print("  stats       - Show ingestion statistics")
        return 1

    command = sys.argv[1].lower()

    if command == "test":
        console.print("\n🔌 [bold blue]Testing Slack Connection[/bold blue]\n")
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
        else:
            console.print(Panel(
                f"❌ Connection Failed\n\n"
                f"Error: {result.get('error', 'Unknown')}\n"
                f"Message: {result.get('message', '')}",
                title="Connection Test",
                border_style="red"
            ))
            return 1

    elif command == "ingest":
        hours = int(sys.argv[2]) if len(sys.argv) > 2 else 24

        console.print(f"\n📥 [bold blue]Ingesting Alerts (Last {hours}h)[/bold blue]\n")

        ingestion = SlackAlertIngestion()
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
        else:
            console.print(Panel(
                f"❌ Ingestion Failed\n\n"
                f"Error: {result.get('error', 'Unknown')}\n"
                f"Message: {result.get('message', '')}",
                title="Ingestion Failed",
                border_style="red"
            ))
            return 1

    elif command == "stats":
        console.print("\n📊 [bold blue]Ingestion Statistics[/bold blue]\n")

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
            table.add_row("Storage Path", stats["csv_path"])

            console.print(table)
        else:
            console.print(f"[yellow]{stats.get('message', 'No data available')}[/yellow]")

    else:
        console.print(f"[red]Unknown command: {command}[/red]")
        return 1

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
