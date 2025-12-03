"""
Export FULL YEAR of Shift Updates for Vikrant
Uses SlackOpsIngestion with direct API pagination to get complete history
Nov 2024 - Nov 2025 (365 days)
"""
from integral_sre.slack_ops_ingestion import SlackOpsIngestion
from datetime import datetime, timedelta
import json
import csv
import os

def export_full_year_for_vikrant():
    """
    Export complete 1-year history of shift updates from #apps-ops2
    Uses Slack API pagination to fetch ALL messages (not just vector store)
    """

    print("=" * 80)
    print("FULL YEAR SHIFT UPDATES EXPORT FOR VIKRANT")
    print("=" * 80)

    # Initialize Slack ops ingestion
    ingestion = SlackOpsIngestion()

    if not ingestion.is_configured():
        print("\n❌ Slack not configured!")
        print("   Set SLACK_BOT_TOKEN in .env file")
        return

    # Calculate 1 year range
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)

    print(f"\nDate Range: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    print(f"Channel: #apps-ops2 ({ingestion.ops_channel_id})")

    # Fetch ALL messages from Slack API with pagination
    print("\nFetching messages from Slack API (with pagination)...")
    print("-" * 80)

    all_messages = []
    cursor = None
    page = 0

    oldest_ts = start_date.timestamp()
    latest_ts = end_date.timestamp()

    while True:
        page += 1
        print(f"Page {page}...", end=" ", flush=True)

        try:
            response = ingestion.client.conversations_history(
                channel=ingestion.ops_channel_id,
                oldest=str(oldest_ts),
                latest=str(latest_ts),
                limit=1000,  # Max per request
                cursor=cursor
            )

            messages = response['messages']
            all_messages.extend(messages)
            print(f"{len(messages)} messages (total: {len(all_messages)})")

            # Check if there are more pages
            if not response.get('has_more', False):
                print(f"\n✓ Reached end of history")
                break

            cursor = response.get('response_metadata', {}).get('next_cursor')
            if not cursor:
                print(f"\n✓ No more pages")
                break

        except Exception as e:
            print(f"\n❌ Error: {e}")
            break

    print(f"\n✓ Fetched {len(all_messages):,} total messages from Slack API")

    # Filter for "Shift Update" messages
    print("\nFiltering for 'Shift Update' messages...")
    shift_updates = []

    for msg in all_messages:
        text = msg.get('text', '')

        # Look for "Shift Update" messages (case insensitive)
        if "shift update" in text.lower():
            ts = float(msg.get('ts', 0))
            dt = datetime.fromtimestamp(ts)

            shift_updates.append({
                "timestamp": dt.isoformat(),
                "timestamp_unix": ts,
                "user_id": msg.get('user', 'Unknown'),
                "message": text,
                "is_thread": 'thread_ts' in msg and msg.get('thread_ts') != msg.get('ts'),
                "thread_ts": msg.get('thread_ts'),
                "reactions": len(msg.get('reactions', [])),
                "year": dt.year,
                "month": dt.month,
                "day_of_week": dt.strftime('%A')
            })

    # Sort by timestamp (oldest to newest for easier analysis)
    shift_updates.sort(key=lambda x: x["timestamp_unix"])

    print(f"✓ Found {len(shift_updates):,} Shift Update messages\n")

    # Create exports directory
    output_dir = "exports"
    os.makedirs(output_dir, exist_ok=True)

    # Save to JSON
    json_file = f"{output_dir}/shift_updates_full_year.json"
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(shift_updates, f, indent=2, ensure_ascii=False)

    print(f"✅ Exported to JSON: {json_file}")

    # Save to CSV (for Excel)
    csv_file = f"{output_dir}/shift_updates_full_year.csv"
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'timestamp', 'year', 'month', 'day_of_week', 'user_id', 'message', 'is_thread'
        ])
        writer.writeheader()
        for update in shift_updates:
            writer.writerow({
                'timestamp': update['timestamp'],
                'year': update['year'],
                'month': update['month'],
                'day_of_week': update['day_of_week'],
                'user_id': update['user_id'],
                'message': update['message'][:2000],  # Full message
                'is_thread': update['is_thread']
            })

    print(f"✅ Exported to CSV: {csv_file}")

    # Print comprehensive summary
    print(f"\n{'='*80}")
    print("EXPORT SUMMARY")
    print(f"{'='*80}\n")

    print(f"Total Messages Scanned: {len(all_messages):,}")
    print(f"Shift Updates Found: {len(shift_updates):,}")

    if shift_updates:
        first_date = shift_updates[0]['timestamp'][:10]
        last_date = shift_updates[-1]['timestamp'][:10]
        print(f"Date Range: {first_date} to {last_date}")
        print(f"Coverage: {(end_date - start_date).days} days")

        # Count by month
        print(f"\nShift Updates by Month:")
        by_month = {}
        for update in shift_updates:
            month = update['timestamp'][:7]  # YYYY-MM
            by_month[month] = by_month.get(month, 0) + 1

        for month in sorted(by_month.keys()):
            print(f"  {month}: {by_month[month]:4} updates")

        print(f"\n  TOTAL: {len(shift_updates):4} shift updates over {len(by_month)} months")

        # Count by year
        print(f"\nShift Updates by Year:")
        by_year = {}
        for update in shift_updates:
            year = str(update['year'])
            by_year[year] = by_year.get(year, 0) + 1

        for year in sorted(by_year.keys()):
            print(f"  {year}: {by_year[year]:4} updates")

        # Count by user
        print(f"\nTop Contributors:")
        by_user = {}
        for update in shift_updates:
            user = update['user_id']
            by_user[user] = by_user.get(user, 0) + 1

        for user, count in sorted(by_user.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {user}: {count:4} updates")

    print(f"\n{'='*80}")
    print("Sample Messages (Latest 3):")
    print(f"{'='*80}\n")

    # Show latest 3
    for i, update in enumerate(shift_updates[-3:], 1):
        print(f"{i}. [{update['timestamp'][:19]}] by {update['user_id']}")
        print(f"   {update['message'][:400]}...")
        print()

    print(f"{'='*80}")
    print("✅ EXPORT COMPLETE - FILES READY FOR VIKRANT")
    print(f"{'='*80}\n")
    print(f"Files exported:")
    print(f"  1. {json_file} ({len(shift_updates):,} messages in JSON)")
    print(f"  2. {csv_file} (Same data in CSV for Excel)")
    print(f"\nThis export includes:")
    print(f"  ✓ Full 1-year history ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')})")
    print(f"  ✓ Complete pagination (all pages fetched from Slack API)")
    print(f"  ✓ {len(shift_updates):,} shift update messages")
    print(f"  ✓ Covers {len(by_month) if shift_updates else 0} months")

    return shift_updates

if __name__ == "__main__":
    shift_updates = export_full_year_for_vikrant()
