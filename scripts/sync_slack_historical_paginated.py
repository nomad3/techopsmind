#!/usr/bin/env python3
"""
Sync historical Slack data using TIME-BASED pagination
Works around Slack API's 1000-message pagination limit by fetching month-by-month
"""

import sys
import os
import time
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from opsmind.slack_ops_ingestion import SlackOpsIngestion
from opsmind.knowledge_base import KnowledgeBase


def sync_alerts_by_month(months_back=12):
    """
    Sync Slack alerts month-by-month to avoid API limits

    Slack API limit: ~1000 messages per time range query
    Solution: Break 1 year into 12 monthly batches
    """
    print('🔄 Syncing Slack Alerts - Monthly Batches')
    print('=' * 70)
    print(f'Strategy: Fetch {months_back} months in monthly batches')
    print(f'Reason: Slack API pagination limit (~1000 msgs per time range)')
    print('=' * 70)
    print()

    from opsmind.slack_ingestion import SlackAlertIngestion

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

        hours_in_batch = 30 * 24  # 30 days = 720 hours

        month_str = start_date.strftime("%Y-%m")
        period_start = start_date.strftime("%Y-%m-%d")
        period_end = end_date.strftime("%Y-%m-%d")
        print(f'\n📅 Month {month_offset + 1}/{months_back}: {month_str}')
        print(f'   Period: {period_start} to {period_end}')

        try:
            # Fetch this month's messages
            # Note: We calculate hours from NOW, not from start_date
            # So we need hours = (now - start_date)
            hours_ago = int((datetime.now() - start_date).total_seconds() / 3600)

            messages = ingestion.fetch_messages(hours=hours_ago, limit=10000)

            # Filter to only messages in this month's range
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

            # Parse and add to vector store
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
                        'month': start_date.strftime('%Y-%m')
                    })
                    ids.append(f"alert_{alert.get('timestamp')}_{i}")

            # Add to vector store in batches
            if documents:
                batch_size = 100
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

                total_added += len(documents)
                print(f'   ✅ Added: {len(documents)} alerts to vector store')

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


def sync_ops_by_month(months_back=12):
    """
    Sync ops messages month-by-month using direct vector store integration
    """
    print('\n🔄 Syncing Ops Messages - Monthly Batches')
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
                # Add to vector store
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
    print('🚀 HISTORICAL SLACK SYNC - TIME-BASED PAGINATION')
    print('Fetching 1 year of data in monthly batches to avoid API limits')
    print()

    # Sync both collections
    alerts_count = sync_alerts_by_month(months_back=12)
    ops_count = sync_ops_by_month(months_back=12)

    print('\n' + '=' * 70)
    print('🎉 ALL HISTORICAL SYNCS COMPLETE')
    print('=' * 70)
    print(f'  Slack Alerts: {alerts_count:,} added')
    print(f'  Ops Messages: {ops_count:,} added')
    print(f'  Total: {alerts_count + ops_count:,} messages ingested')
    print('=' * 70)
