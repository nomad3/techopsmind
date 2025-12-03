#!/usr/bin/env python3
"""
Sync historical Slack data to vector store with pagination and error handling
Target: 80,000+ alert messages and 1 year of ops messages
"""

import sys
import os
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from opsmind.slack_ops_ingestion import SlackOpsIngestion
from opsmind.knowledge_base import KnowledgeBase


def sync_ops_messages_historical(days=365, batch_days=30):
    """
    Sync ops messages in batches to handle large volumes

    Args:
        days: Total days to sync (default: 365 = 1 year)
        batch_days: Days per batch (default: 30 to avoid timeouts)
    """
    print('🔄 Syncing Ops Messages (#apps-ops2) - Historical')
    print('=' * 70)
    print(f'Target: {days} days of messages in {batch_days}-day batches')
    print('=' * 70)
    print()

    ingestion = SlackOpsIngestion()

    if not ingestion.is_configured():
        print('❌ Slack not configured')
        return

    total_fetched = 0
    total_added = 0

    # Process in batches
    for batch_num in range(0, days, batch_days):
        current_days = min(batch_days, days - batch_num)
        print(f'\n📦 Batch {batch_num // batch_days + 1}: Fetching {current_days} days...')

        try:
            # Fetch messages for this batch
            messages = ingestion.fetch_messages(days=current_days, limit=100000)
            print(f'  Fetched: {len(messages)} messages')
            total_fetched += len(messages)

            if messages:
                # Ingest to vector store
                result = ingestion.ingest_to_vector_store(messages)
                added = result.get('added_count', 0)
                total_added += added
                print(f'  Added to vector store: {added} messages')

            # Rate limiting between batches
            time.sleep(2)

        except Exception as e:
            print(f'  ❌ Error in batch: {e}')
            print(f'  Continuing with next batch...')
            time.sleep(5)
            continue

    print()
    print('=' * 70)
    print(f'✅ Ops Messages Sync Complete')
    print(f'  Total Fetched: {total_fetched:,} messages')
    print(f'  Total Added: {total_added:,} to vector store')
    print('=' * 70)


def sync_slack_alerts_to_vector():
    """
    Sync Slack alerts directly to vector store using knowledge base
    """
    print('\n🔄 Syncing Slack Alerts to Vector Store')
    print('=' * 70)

    from opsmind.slack_ingestion import SlackAlertIngestion

    ingestion = SlackAlertIngestion()

    if not ingestion.is_configured():
        print('❌ Slack not configured')
        return

    # Fetch with retries
    max_retries = 3
    for attempt in range(max_retries):
        try:
            print(f'\nAttempt {attempt + 1}/{max_retries}:')
            print('  Fetching messages (this may take several minutes)...')

            # Fetch messages
            messages = ingestion.fetch_messages(
                hours=8760,  # 1 year
                limit=100000,
                use_pagination=True
            )

            print(f'  ✅ Fetched: {len(messages):,} messages')

            if not messages:
                print('  ⚠️ No messages found')
                break

            # Parse alerts
            alerts = []
            for msg in messages:
                parsed = ingestion.parse_message_for_alert(msg)
                if parsed:
                    alerts.append(parsed)

            print(f'  ✅ Parsed: {len(alerts):,} alerts')

            # Add to knowledge base
            kb = KnowledgeBase()
            collection = kb.client.get_or_create_collection('slack_messages')

            # Prepare for vector store
            documents = []
            metadatas = []
            ids = []

            for i, alert in enumerate(alerts):
                doc = f"{alert.get('error_code', '')} {alert.get('message', '')}"
                documents.append(doc)
                metadatas.append({
                    'timestamp': alert.get('timestamp', ''),
                    'error_code': alert.get('error_code', ''),
                    'service': alert.get('service', ''),
                    'region': alert.get('region', ''),
                })
                ids.append(f"alert_{alert.get('timestamp')}_{i}")

            # Batch add with embeddings
            batch_size = 100
            added = 0
            for i in range(0, len(documents), batch_size):
                batch_docs = documents[i:i+batch_size]
                batch_meta = metadatas[i:i+batch_size]
                batch_ids = ids[i:i+batch_size]

                embeddings = kb.embedding_model.encode(batch_docs).tolist()
                collection.upsert(
                    documents=batch_docs,
                    embeddings=embeddings,
                    metadatas=batch_meta,
                    ids=batch_ids
                )
                added += len(batch_docs)
                print(f'  Progress: {added}/{len(documents)} added to vector store', end='\r')

            print(f'\n  ✅ Added {added:,} alerts to vector store')
            print('\n✅ Slack alerts sync complete!')
            return

        except Exception as e:
            print(f'  ❌ Error: {e}')
            if attempt < max_retries - 1:
                print(f'  Retrying in 10 seconds...')
                time.sleep(10)
            else:
                print(f'  Failed after {max_retries} attempts')


if __name__ == '__main__':
    print('🚀 Starting Historical Slack Data Sync')
    print('This will fetch and store large volumes of data')
    print()

    # Sync ops messages in batches
    sync_ops_messages_historical(days=365, batch_days=30)

    # Sync alerts with retries
    sync_slack_alerts_to_vector()

    print('\n' + '=' * 70)
    print('✅ ALL SYNCS COMPLETE')
    print('=' * 70)
