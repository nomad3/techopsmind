"""
Slack Ops Channel Ingestion Module
Fetches operational messages from #apps-ops2 and stores them in vector store for pattern analysis
"""
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from pathlib import Path

from .utils import logger


class SlackOpsIngestion:
    """Handles fetching and storing operational messages from #apps-ops2"""

    def __init__(self, persist_directory: str = "integral_sre/data/knowledge_base"):
        self.bot_token = os.getenv("SLACK_BOT_TOKEN")
        self.ops_channel_id = os.getenv("SLACK_OPS_CHANNEL_ID", "C04TYT1R9UN")  # Default to #apps-ops2
        self.client = None

        if self.bot_token:
            self.client = WebClient(token=self.bot_token)
            logger.info("Slack client initialized for ops channel")
        else:
            logger.warning("SLACK_BOT_TOKEN not configured")

        # Initialize ChromaDB
        self.persist_directory = persist_directory
        Path(persist_directory).mkdir(parents=True, exist_ok=True)

        self.chroma_client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )

        # Get or create collection for ops messages
        self.ops_collection = self.chroma_client.get_or_create_collection(
            name="ops_channel_messages",
            metadata={"description": "Operational messages from #apps-ops2 for pattern analysis"}
        )

        # Initialize embedding model
        logger.info("Loading embedding model for ops messages...")
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        logger.info("Embedding model loaded")

    def is_configured(self) -> bool:
        """Check if Slack integration is properly configured"""
        return bool(self.bot_token and self.client)

    def get_channel_name(self) -> Optional[str]:
        """Get the channel name from channel ID"""
        if not self.is_configured():
            return None

        try:
            response = self.client.conversations_info(channel=self.ops_channel_id)
            return response["channel"]["name"]
        except SlackApiError as e:
            logger.error(f"Error getting channel info: {e}")
            return None

    def fetch_messages(
        self,
        days: int = 180,  # Default 6 months
        limit: int = 10000
    ) -> List[Dict]:
        """
        Fetch messages from ops channel within the specified time window

        Args:
            days: Number of days to look back (default: 180 = 6 months)
            limit: Maximum number of messages to fetch

        Returns:
            List of message dictionaries
        """
        if not self.is_configured():
            logger.warning("Slack not configured - cannot fetch messages")
            return []

        try:
            # Calculate oldest timestamp (Unix timestamp)
            oldest = datetime.now() - timedelta(days=days)
            oldest_ts = oldest.timestamp()

            logger.info(
                f"Fetching ops messages from channel {self.ops_channel_id} "
                f"since {oldest.isoformat()} ({days} days)"
            )

            messages = []
            cursor = None
            fetched_count = 0

            while fetched_count < limit:
                # Fetch messages with pagination
                kwargs = {
                    "channel": self.ops_channel_id,
                    "oldest": str(oldest_ts),
                    "limit": min(200, limit - fetched_count)  # Max 200 per request
                }

                if cursor:
                    kwargs["cursor"] = cursor

                response = self.client.conversations_history(**kwargs)

                batch = response["messages"]
                messages.extend(batch)
                fetched_count += len(batch)

                logger.info(f"Fetched {len(batch)} ops messages (total: {fetched_count})")

                # Check if there are more messages
                if not response.get("has_more", False):
                    break

                cursor = response.get("response_metadata", {}).get("next_cursor")
                if not cursor:
                    break

            logger.info(f"Total ops messages fetched: {len(messages)}")
            return messages

        except SlackApiError as e:
            logger.error(f"Error fetching Slack ops messages: {e}")
            return []

    def get_user_name(self, user_id: str) -> str:
        """Get user display name from user ID"""
        if not self.is_configured():
            return user_id

        try:
            response = self.client.users_info(user=user_id)
            user = response["user"]
            return user.get("real_name") or user.get("name") or user_id
        except:
            return user_id

    def parse_ops_messages(self, messages: List[Dict]) -> tuple[List[str], List[Dict], List[str]]:
        """
        Parse Slack ops messages into structured data for vector store

        Args:
            messages: List of Slack message dictionaries

        Returns:
            Tuple of (documents, metadatas, ids)
        """
        documents = []
        metadatas = []
        ids = []

        for idx, msg in enumerate(messages):
            text = msg.get("text", "")
            ts = msg.get("ts")
            user_id = msg.get("user", "unknown")
            thread_ts = msg.get("thread_ts")

            # Skip empty messages
            if not text or len(text.strip()) < 10:
                continue

            # Convert Slack timestamp to datetime
            try:
                timestamp = datetime.fromtimestamp(float(ts)) if ts else datetime.now()
            except (ValueError, TypeError):
                timestamp = datetime.now()

            # Get user name (cache this in production)
            user_name = self.get_user_name(user_id) if user_id != "unknown" else "Unknown"

            # Determine message type based on content
            msg_type = "general"
            if any(keyword in text.lower() for keyword in ["incident", "outage", "down", "critical", "p0", "p1"]):
                msg_type = "incident"
            elif any(keyword in text.lower() for keyword in ["deploy", "deployment", "release"]):
                msg_type = "deployment"
            elif any(keyword in text.lower() for keyword in ["handoff", "shift", "taking over"]):
                msg_type = "handoff"
            elif any(keyword in text.lower() for keyword in ["resolved", "fixed", "working", "back up"]):
                msg_type = "resolution"
            elif "?" in text:
                msg_type = "question"

            # Create document with context
            document = f"[{timestamp.strftime('%Y-%m-%d %H:%M')}] {user_name}: {text}"

            documents.append(document)
            metadatas.append({
                "timestamp": timestamp.isoformat(),
                "user_id": user_id,
                "user_name": user_name,
                "message_type": msg_type,
                "is_thread": bool(thread_ts and thread_ts != ts),
                "thread_ts": thread_ts or "",
                "channel": "apps-ops2",
                "message_length": len(text)
            })
            ids.append(f"ops_{ts}_{idx}")

        logger.info(f"Parsed {len(documents)} ops messages for vector store")
        return documents, metadatas, ids

    def ingest_to_vector_store(
        self,
        days: int = 180,
        batch_size: int = 500  # Increased from 100 for better GPU utilization
    ) -> Dict:
        """
        Main ingestion function: fetch, parse, and store ops messages

        Args:
            days: Number of days to look back (default: 180 = 6 months)
            batch_size: Batch size for embedding generation

        Returns:
            Dictionary with ingestion statistics
        """
        if not self.is_configured():
            return {
                "status": "error",
                "error": "Slack not configured",
                "message": "Set SLACK_BOT_TOKEN in .env"
            }

        try:
            # Fetch messages
            messages = self.fetch_messages(days=days)

            if not messages:
                return {
                    "status": "success",
                    "messages_fetched": 0,
                    "messages_stored": 0,
                    "message": "No messages found in time window"
                }

            # Parse messages
            documents, metadatas, ids = self.parse_ops_messages(messages)

            if not documents:
                return {
                    "status": "success",
                    "messages_fetched": len(messages),
                    "messages_stored": 0,
                    "message": "No valid messages to store (all too short or empty)"
                }

            # Generate embeddings in batches
            logger.info(f"Generating embeddings for {len(documents)} documents...")
            all_embeddings = []
            for i in range(0, len(documents), batch_size):
                batch = documents[i:i + batch_size]
                embeddings = self.embedding_model.encode(batch, show_progress_bar=True)
                all_embeddings.extend(embeddings.tolist())
                logger.info(f"Processed batch {i // batch_size + 1}/{(len(documents) + batch_size - 1) // batch_size}")

            # Store in ChromaDB
            logger.info("Storing in vector database...")
            self.ops_collection.upsert(
                documents=documents,
                embeddings=all_embeddings,
                metadatas=metadatas,
                ids=ids
            )

            logger.info(f"Ingestion complete: {len(documents)} ops messages stored")

            return {
                "status": "success",
                "messages_fetched": len(messages),
                "messages_stored": len(documents),
                "channel": self.get_channel_name() or self.ops_channel_id,
                "time_window_days": days,
                "collection_name": "ops_channel_messages",
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error during ops message ingestion: {e}", exc_info=True)
            return {
                "status": "error",
                "error": str(e),
                "message": "Ops message ingestion failed"
            }

    def search_ops_messages(
        self,
        query: str,
        n_results: int = 10,
        message_type: Optional[str] = None
    ) -> List[Dict]:
        """
        Search ops messages semantically

        Args:
            query: Search query
            n_results: Number of results to return
            message_type: Filter by message type (incident, deployment, handoff, etc.)

        Returns:
            List of matching messages with metadata
        """
        try:
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query])[0].tolist()

            # Build filter
            where = {}
            if message_type:
                where["message_type"] = message_type

            # Search
            results = self.ops_collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where if where else None
            )

            # Format results
            formatted_results = []
            if results["documents"] and len(results["documents"]) > 0:
                for i in range(len(results["documents"][0])):
                    formatted_results.append({
                        "content": results["documents"][0][i],
                        "metadata": results["metadatas"][0][i],
                        "relevance_score": 1 - results["distances"][0][i] if "distances" in results else None
                    })

            return formatted_results

        except Exception as e:
            logger.error(f"Error searching ops messages: {e}")
            return []

    def get_stats(self) -> Dict:
        """Get statistics about stored ops messages"""
        try:
            count = self.ops_collection.count()

            if count == 0:
                return {
                    "status": "no_data",
                    "message": "No ops messages stored yet"
                }

            # Get sample to analyze date range
            sample = self.ops_collection.get(limit=1000)

            timestamps = []
            message_types = {}
            users = set()

            if sample["metadatas"]:
                for meta in sample["metadatas"]:
                    if "timestamp" in meta:
                        timestamps.append(meta["timestamp"])
                    if "message_type" in meta:
                        msg_type = meta["message_type"]
                        message_types[msg_type] = message_types.get(msg_type, 0) + 1
                    if "user_name" in meta:
                        users.add(meta["user_name"])

            return {
                "status": "success",
                "total_messages": count,
                "oldest_message": min(timestamps) if timestamps else None,
                "newest_message": max(timestamps) if timestamps else None,
                "message_types": message_types,
                "unique_users": len(users),
                "collection_name": "ops_channel_messages"
            }

        except Exception as e:
            logger.error(f"Error getting ops stats: {e}")
            return {
                "status": "error",
                "error": str(e)
            }


def main():
    """CLI for testing ops channel ingestion"""
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    import sys

    console = Console()

    if len(sys.argv) < 2:
        console.print("[red]Usage: python -m integral_sre.slack_ops_ingestion <command>[/red]")
        console.print("\nCommands:")
        console.print("  ingest       - Ingest ops messages from last 6 months (default)")
        console.print("  ingest 30    - Ingest ops messages from last 30 days")
        console.print("  search <query> - Search ops messages")
        console.print("  stats        - Show ingestion statistics")
        return 1

    command = sys.argv[1].lower()

    if command == "ingest":
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 180

        console.print(f"\n📥 [bold blue]Ingesting Ops Messages (Last {days} days)[/bold blue]\n")

        ingestion = SlackOpsIngestion()
        result = ingestion.ingest_to_vector_store(days=days)

        if result["status"] == "success":
            console.print(Panel(
                f"✅ Ingestion Complete\n\n"
                f"Messages fetched: {result['messages_fetched']}\n"
                f"Messages stored: {result['messages_stored']}\n"
                f"Channel: #{result.get('channel', 'apps-ops2')}\n"
                f"Time window: {days} days\n"
                f"Collection: {result.get('collection_name')}",
                title="Ops Messages Ingestion",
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

    elif command == "search":
        if len(sys.argv) < 3:
            console.print("[red]Usage: python -m integral_sre.slack_ops_ingestion search <query>[/red]")
            return 1

        query = " ".join(sys.argv[2:])
        console.print(f"\n🔍 [bold blue]Searching: {query}[/bold blue]\n")

        ingestion = SlackOpsIngestion()
        results = ingestion.search_ops_messages(query, n_results=5)

        if results:
            for i, result in enumerate(results, 1):
                console.print(f"\n[cyan]Result {i}:[/cyan]")
                console.print(f"  {result['content']}")
                console.print(f"  [dim]Type: {result['metadata'].get('message_type')} | "
                             f"Score: {result.get('relevance_score', 0):.3f}[/dim]")
        else:
            console.print("[yellow]No results found[/yellow]")

    elif command == "stats":
        console.print("\n📊 [bold blue]Ops Messages Statistics[/bold blue]\n")

        ingestion = SlackOpsIngestion()
        stats = ingestion.get_stats()

        if stats["status"] == "success":
            table = Table(title="Ops Messages Statistics")
            table.add_column("Metric", style="cyan")
            table.add_column("Value", style="green")

            table.add_row("Total Messages", str(stats["total_messages"]))
            table.add_row("Unique Users", str(stats["unique_users"]))
            table.add_row("Oldest Message", stats["oldest_message"] or "N/A")
            table.add_row("Newest Message", stats["newest_message"] or "N/A")
            table.add_row("Collection", stats["collection_name"])

            console.print(table)

            if stats.get("message_types"):
                console.print("\n[bold cyan]Message Types:[/bold cyan]")
                for msg_type, count in stats["message_types"].items():
                    console.print(f"  {msg_type}: {count}")
        else:
            console.print(f"[yellow]{stats.get('message', 'No data available')}[/yellow]")

    else:
        console.print(f"[red]Unknown command: {command}[/red]")
        return 1

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
