#!/usr/bin/env python3
"""
Ingest full Slack alert history in batches to avoid network timeouts
Ingests in 30-day chunks with progress tracking
"""
import asyncio
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from opsmind import mcp_server
from opsmind.knowledge_base import KnowledgeBase


async def ingest_in_batches(total_days: int = 365, batch_days: int = 30):
    """
    Ingest alerts in batches

    Args:
        total_days: Total days to ingest (default: 365)
        batch_days: Days per batch (default: 30)
    """
    print("=" * 80)
    print("OPSMIND BATCH ALERT INGESTION")
    print("=" * 80)
    print(f"\nTotal period: {total_days} days")
    print(f"Batch size: {batch_days} days")
    print(f"Total batches: {total_days // batch_days}")
    print(f"Estimated time: {(total_days // batch_days) * 2} minutes (with rate limits)")
    print("=" * 80)

    kb = KnowledgeBase(persist_directory='opsmind/data/knowledge_base')

    try:
        collection = kb.client.get_collection('slack_messages')
        initial_count = collection.count()
        print(f"\n📊 Initial slack_messages: {initial_count:,}")
    except:
        initial_count = 0
        print(f"\n📊 Initial slack_messages: 0 (collection will be created)")

    num_batches = (total_days // batch_days) + (1 if total_days % batch_days else 0)
    successful_batches = 0
    failed_batches = 0
    total_fetched = 0

    for batch_num in range(num_batches):
        batch_hours = batch_days * 24

        print(f"\n{'='*80}")
        print(f"BATCH {batch_num + 1}/{num_batches}")
        print(f"Period: Days {batch_num * batch_days + 1} - {min((batch_num + 1) * batch_days, total_days)}")
        print(f"{'='*80}")

        try:
            # Ingest this batch
            result = await mcp_server.handle_ingest_slack_alerts({
                "hours": batch_hours
            })

            content = result[0].text if result else "No result"

            if "success" in content.lower() or "complete" in content.lower():
                successful_batches += 1
                print(f"✅ Batch {batch_num + 1} SUCCESSFUL")

                # Extract message count from result
                if "Messages fetched:" in content:
                    for line in content.split('\n'):
                        if "Messages fetched:" in line:
                            try:
                                count = int(line.split(':')[1].strip())
                                total_fetched += count
                                print(f"   Fetched: {count:,} messages")
                            except:
                                pass
            else:
                failed_batches += 1
                print(f"❌ Batch {batch_num + 1} FAILED")
                print(f"   Error: {content[:200]}")

                # Don't stop on error, continue with next batch
                print(f"   Continuing to next batch...")

            # Check current count
            try:
                collection = kb.client.get_collection('slack_messages')
                current_count = collection.count()
                growth = current_count - initial_count
                print(f"   Vector store: {current_count:,} (+{growth:,} from start)")
            except:
                pass

        except Exception as e:
            failed_batches += 1
            print(f"❌ Batch {batch_num + 1} EXCEPTION: {e}")
            print(f"   Continuing to next batch...")

        # Small delay between batches
        if batch_num < num_batches - 1:
            print(f"\n⏳ Waiting 5 seconds before next batch...")
            await asyncio.sleep(5)

    # Final summary
    print(f"\n{'='*80}")
    print("INGESTION COMPLETE")
    print(f"{'='*80}")
    print(f"Total batches: {num_batches}")
    print(f"Successful: {successful_batches}")
    print(f"Failed: {failed_batches}")
    print(f"Total messages fetched: {total_fetched:,}")

    try:
        collection = kb.client.get_collection('slack_messages')
        final_count = collection.count()
        growth = final_count - initial_count
        print(f"\nFinal vector store: {final_count:,}")
        print(f"Growth: +{growth:,} messages")
    except:
        print(f"\nCould not verify final count")

    print(f"{'='*80}")


if __name__ == "__main__":
    # Ingest 365 days in 30-day batches
    asyncio.run(ingest_in_batches(total_days=365, batch_days=30))
