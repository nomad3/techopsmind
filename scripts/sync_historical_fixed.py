#!/usr/bin/env python3
"""
Fixed Historical Slack Sync - Direct to Vector Store
Bypasses CSV entirely, adds straight to ChromaDB
"""

import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from opsmind.knowledge_base import KnowledgeBase
from opsmind.slack_ingestion import SlackAlertIngestion
from opsmind.slack_ops_ingestion import SlackOpsIngestion


def sync_alerts_direct_to_vector(months_back=12):
    """
    Sync Slack alerts directly to vector store, month by month
    BYPASSES CSV - goes straight to ChromaDB
    """
    print('🚀 Historical Slack Alerts Sync - DIRECT TO VECTOR STORE')
    print('=' * 70)
    print(f'Target: {months_back} months, bypassing CSV entirely')
    print('=' * 70)
    print()

    ingestion = SlackAlertIngestion()
    kb = KnowledgeBase()

    if not ingestion.is_configured():
        print('❌ Slack not configured')
        return 0

    collection = kb.client.get_or_create_collection('slack_messages')
    total_messages = 0
    total_added = 0

    # Process each month
    for month_offset in range(months_back):
        # Calculate time range for this month
        end_date = datetime.now() - timedelta(days=30 * month_offset)
        start_date = end_date - timedelta(days=30)

        month_str = start_date.strftime("%Y-%m")
        period_start = start_date.strftime("%Y-%m-%d")
        period_end = end_date.strftime("%Y-%m-%d")

        print(f'\n📅 Month {month_offset + 1}/{months_back}: {month_str}')
        print(f'   Period: {period_start} to {period_end}')

        try:
            # Calculate hours ago from NOW
            hours_ago = int((datetime.now() - start_date).total_seconds() / 3600)

            # Fetch messages for this time period
            messages = ingestion.fetch_messages(hours=hours_ago, limit=10000)

            # Filter to only messages in THIS month's range
            start_ts = start_date.timestamp()
            end_ts = end_date.timestamp()

            month_messages = [
                m for m in messages
                if start_ts <= float(m.get('ts', 0)) < end_ts
            ]

            print(f'   Fetched: {len(month_messages)} messages for this month')
            total_messages += len(month_messages)

            if not month_messages:
                print(f'   ⚠️  No messages found for this period')
                continue

            # Parse alerts and add DIRECTLY to vector store
            documents = []
            metadatas = []
            ids = []

            for i, msg in enumerate(month_messages):
                # Parse alert from message
                alert = ingestion.parse_message_for_alert(msg)
                if alert:
                    doc = f"{alert.get('error_code', '')} {alert.get('message', '')}"
                    documents.append(doc)
                    metadatas.append({
                        'timestamp': alert.get('timestamp', ''),
                        'error_code': alert.get('error_code', ''),
                        'service': alert.get('service', ''),
                        'region': alert.get('region', ''),
                        'month': month_str
                    })
                    ids.append(f"alert_{alert.get('timestamp')}_{i}")

            # Add to vector store in batches
            if documents:
                batch_size = 100
                added_this_month = 0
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
                    added_this_month += len(batch_docs)

                total_added += added_this_month
                print(f'   ✅ Added: {added_this_month} alerts to vector store')

            # Rate limiting between months
            print(f'   ⏳ Waiting 3s before next month...')
            time.sleep(3)

        except Exception as e:
            print(f'   ❌ Error: {e}')
            print(f'   Continuing with next month...')
            time.sleep(5)
            continue

    print()
    print('=' * 70)
    print(f'✅ Slack Alerts Sync Complete')
    print(f'  Total Messages: {total_messages:,}')
    print(f'  Total Alerts Added: {total_added:,}')
    print(f'  Final Collection Size: {collection.count():,}')
    print('=' * 70)

    return total_added


def sync_ops_direct_to_vector(months_back=12):
    """
    Sync ops messages directly to vector store, month by month
    """
    print('\n🚀 Historical Ops Messages Sync - DIRECT TO VECTOR STORE')
    print('=' * 70)
    print(f'Target: {months_back} months of #apps-ops2 messages')
    print('=' * 70)
    print()

    ingestion = SlackOpsIngestion()

    if not ingestion.is_configured():
        print('❌ Slack not configured')
        return 0

    total_messages = 0
    total_added = 0

    # Process each month
    for month_offset in range(months_back):
        end_days = 30 * month_offset
        start_days = end_days + 30

        end_date = datetime.now() - timedelta(days=end_days)
        start_date = datetime.now() - timedelta(days=start_days)

        month_str = start_date.strftime("%Y-%m")
        period_start = start_date.strftime("%Y-%m-%d")
        period_end = end_date.strftime("%Y-%m-%d")

        print(f'\n📅 Month {month_offset + 1}/{months_back}: {month_str}')
        print(f'   Period: {period_start} to {period_end}')

        try:
            # Fetch this month
            messages = ingestion.fetch_messages(days=start_days, limit=100000)

            # Filter to this month
            start_ts = start_date.timestamp()
            end_ts = end_date.timestamp()

            month_messages = [
                m for m in messages
                if start_ts <= float(m.get('ts', 0)) < end_ts
            ]

            print(f'   Fetched: {len(month_messages)} messages')
            total_messages += len(month_messages)

            if month_messages:
                # Add to vector store using existing method
                result = ingestion.ingest_to_vector_store(month_messages)
                added = result.get('added_count', 0)
                total_added += added
                print(f'   ✅ Added: {added} to vector store')

            time.sleep(3)

        except Exception as e:
            print(f'   ❌ Error: {e}')
            time.sleep(5)
            continue

    print()
    print('=' * 70)
    print(f'✅ Ops Messages Sync Complete')
    print(f'  Total Messages: {total_messages:,}')
    print(f'  Total Added: {total_added:,}')
    print(f'  Final Collection Size: {ingestion.ops_collection.count():,}')
    print('=' * 70)

    return total_added


if __name__ == '__main__':
    print('🚀 FIXED HISTORICAL SLACK SYNC - DIRECT TO VECTOR STORE')
    print('Bypassing CSV entirely, adding directly to ChromaDB')
    print()

    # Sync both collections
    alerts_count = sync_alerts_direct_to_vector(months_back=12)
    ops_count = sync_ops_direct_to_vector(months_back=12)

    print('\n' + '=' * 70)
    print('🎉 ALL HISTORICAL SYNCS COMPLETE')
    print('=' * 70)
    print(f'  Slack Alerts: {alerts_count:,} added')
    print(f'  Ops Messages: {ops_count:,} added')
    print(f'  Total: {alerts_count + ops_count:,} messages ingested')
    print('=' * 70)
