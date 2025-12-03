#!/usr/bin/env python3
"""
Simple historical sync using existing high-level methods
CSV bug is now fixed, so this should work properly
"""

import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from opsmind.slack_ingestion import SlackAlertIngestion
from opsmind.slack_ops_ingestion import SlackOpsIngestion


def sync_alerts_monthly(months_back=12):
    """Sync alerts using the working ingest_alerts() method"""
    print('🚀 Historical Slack Alerts Sync')
    print('=' * 70)
    print(f'Strategy: Call ingest_alerts() for each month (720 hours)')
    print('=' * 70)
    print()

    ingestion = SlackAlertIngestion()

    if not ingestion.is_configured():
        print('❌ Slack not configured')
        return 0

    total_fetched = 0
    total_parsed = 0

    # Sync month by month
    for month in range(months_back):
        hours = (month + 1) * 720  # 30 days = 720 hours

        month_date = datetime.now() - timedelta(hours=hours)
        month_str = month_date.strftime("%Y-%m")

        print(f'\n📅 Month {month + 1}/{months_back}: {month_str}')
        print(f'   Fetching last {hours} hours (up to this month)...')

        try:
            # Use the working high-level method
            result = ingestion.ingest_alerts(hours=hours, use_pagination=True)

            if result.get('status') == 'success':
                fetched = result.get('messages_fetched', 0)
                parsed = result.get('alerts_parsed', 0)
                total_fetched += fetched
                total_parsed += parsed
                print(f'   ✅ Fetched: {fetched:,} messages')
                print(f'   ✅ Parsed: {parsed:,} alerts')
                print(f'   ✅ Saved to CSV and vector store')
            else:
                error = result.get('error', 'Unknown error')
                print(f'   ❌ Error: {error}')

            # Rate limit
            time.sleep(3)

        except Exception as e:
            print(f'   ❌ Exception: {e}')
            time.sleep(5)
            continue

    print()
    print('=' * 70)
    print(f'✅ Slack Alerts Sync Complete')
    print(f'  Total Messages: {total_fetched:,}')
    print(f'  Total Alerts: {total_parsed:,}')
    print('=' * 70)

    return total_parsed


def sync_ops_monthly(months_back=12):
    """Sync ops messages using the working method"""
    print('\n🚀 Historical Ops Messages Sync')
    print('=' * 70)
    print(f'Strategy: Fetch and ingest month by month')
    print('=' * 70)
    print()

    ingestion = SlackOpsIngestion()

    if not ingestion.is_configured():
        print('❌ Slack not configured')
        return 0

    total_added = 0

    # Sync month by month
    for month in range(months_back):
        days = (month + 1) * 30

        month_date = datetime.now() - timedelta(days=days)
        month_str = month_date.strftime("%Y-%m")

        print(f'\n📅 Month {month + 1}/{months_back}: {month_str}')
        print(f'   Ingesting last {days} days (up to this month)...')

        try:
            # Use the working method
            result = ingestion.ingest_to_vector_store(days=days)

            if result.get('status') == 'success':
                added = result.get('added_count', 0)
                total_added += added
                print(f'   ✅ Added: {added:,} ops messages')
            else:
                error = result.get('error', 'Unknown error')
                print(f'   ❌ Error: {error}')

            time.sleep(3)

        except Exception as e:
            print(f'   ❌ Exception: {e}')
            time.sleep(5)
            continue

    print()
    print('=' * 70)
    print(f'✅ Ops Messages Sync Complete')
    print(f'  Total Added: {total_added:,}')
    print(f'  Final Collection Size: {ingestion.ops_collection.count():,}')
    print('=' * 70)

    return total_added


if __name__ == '__main__':
    print('🚀 SIMPLE HISTORICAL SYNC - Using Fixed Methods')
    print('CSV bug fixed, using high-level ingest methods')
    print()

    # Sync both
    alerts_count = sync_alerts_monthly(months_back=12)
    ops_count = sync_ops_monthly(months_back=12)

    print('\n' + '=' * 70)
    print('🎉 ALL SYNCS COMPLETE')
    print('=' * 70)
    print(f'  Slack Alerts: {alerts_count:,} parsed')
    print(f'  Ops Messages: {ops_count:,} added')
    print('=' * 70)
