"""
Export FULL YEAR of Shift Update messages from #apps-ops2 channel
Uses Slack API with pagination to get complete history (not just vector store)
For Vikrant - Nov 2024 to Nov 2025 (1 year)
"""
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from datetime import datetime, timedelta
import json
import csv
import os

def export_full_year_shift_updates():
    """Export 1 year of shift updates with full Slack API pagination"""

    # Initialize Slack client
    slack_token = os.getenv("SLACK_BOT_TOKEN")
    if not slack_token:
        print("❌ ERROR: SLACK_BOT_TOKEN not found in environment")
        print("   Set it with: export SLACK_BOT_TOKEN=xoxb-...")
        return

    client = WebClient(token=slack_token)

    # Calculate date range (1 year)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)

    oldest_ts = start_date.timestamp()
    latest_ts = end_date.timestamp()

    print("=" * 80)
    print("FULL YEAR SHIFT UPDATES EXPORT")
    print("=" * 80)
    print(f"\nDate Range: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    print(f"Oldest timestamp: {oldest_ts}")
    print(f"Latest timestamp: {latest_ts}")

    # Use known channel ID for #apps-ops2
    apps_ops2_id = os.getenv("SLACK_OPS_CHANNEL_ID", "C04TYT1R9UN")
    print(f"\nUsing #apps-ops2 channel ID: {apps_ops2_id}")

    # Fetch ALL messages with pagination
    print("\nFetching messages with pagination...")
    print("-" * 80)

    all_messages = []
    cursor = None
    page = 0

    while True:
        page += 1
        print(f"Page {page}...", end=" ")

        try:
            response = client.conversations_history(
                channel=apps_ops2_id,
                oldest=str(oldest_ts),
                latest=str(latest_ts),
                limit=1000,  # Max per page
                cursor=cursor
            )

            messages = response['messages']
            all_messages.extend(messages)
            print(f"Got {len(messages)} messages (total so far: {len(all_messages)})")

            # Check if there are more pages
            if not response.get('has_more', False):
                print(f"\n✓ Reached end of history (no more pages)")
                break

            cursor = response['response_metadata'].get('next_cursor')
            if not cursor:
                print(f"\n✓ No more pages")
                break

        except SlackApiError as e:
            print(f"\n❌ Error: {e.response['error']}")
            break

    print(f"\n✓ Fetched {len(all_messages)} total messages from Slack API")

    # Filter for "Shift Update" messages
    print("\nFiltering for 'Shift Update' messages...")
    shift_updates = []

    for msg in all_messages:
        text = msg.get('text', '')

        # Check if message contains "Shift Update" (case insensitive)
        if "shift update" in text.lower():
            timestamp = float(msg.get('ts', 0))
            dt = datetime.fromtimestamp(timestamp)

            # Get user info
            user_id = msg.get('user', 'Unknown')

            shift_updates.append({
                "timestamp": dt.isoformat(),
                "timestamp_unix": timestamp,
                "user_id": user_id,
                "message": text,
                "is_thread": 'thread_ts' in msg,
                "thread_ts": msg.get('thread_ts'),
                "reactions": len(msg.get('reactions', [])),
                "raw_ts": msg.get('ts')
            })

    # Sort by timestamp descending (newest first)
    shift_updates.sort(key=lambda x: x["timestamp_unix"], reverse=True)

    print(f"✓ Found {len(shift_updates)} Shift Update messages\n")

    # Save to JSON
    output_dir = "exports"
    os.makedirs(output_dir, exist_ok=True)

    json_file = f"{output_dir}/shift_updates_full_year.json"
    with open(json_file, 'w') as f:
        json.dump(shift_updates, f, indent=2)

    print(f"✅ Exported to JSON: {json_file}")

    # Save to CSV
    csv_file = f"{output_dir}/shift_updates_full_year.csv"
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['timestamp', 'user_id', 'message', 'is_thread'])
        writer.writeheader()
        for update in shift_updates:
            writer.writerow({
                'timestamp': update['timestamp'],
                'user_id': update['user_id'],
                'message': update['message'][:1000],  # Longer for CSV
                'is_thread': update['is_thread']
            })

    print(f"✅ Exported to CSV: {csv_file}")

    # Print summary
    print(f"\n{'='*80}")
    print("EXPORT SUMMARY")
    print(f"{'='*80}\n")

    print(f"Total Messages Fetched: {len(all_messages):,}")
    print(f"Shift Updates Found: {len(shift_updates):,}")
    print(f"Date Range: {shift_updates[-1]['timestamp'][:10]} to {shift_updates[0]['timestamp'][:10]}")
    print(f"Coverage: {len(shift_updates)} updates over {(end_date - start_date).days} days")

    # Count by month
    print(f"\nShift Updates by Month:")
    by_month = {}
    for update in shift_updates:
        month = update['timestamp'][:7]  # YYYY-MM
        by_month[month] = by_month.get(month, 0) + 1

    for month in sorted(by_month.keys()):
        print(f"  {month}: {by_month[month]:3} updates")

    # Count by user
    print(f"\nShift Updates by User:")
    by_user = {}
    for update in shift_updates:
        user = update['user_id']
        by_user[user] = by_user.get(user, 0) + 1

    for user, count in sorted(by_user.items(), key=lambda x: x[1], reverse=True):
        print(f"  {user}: {count}")

    print(f"\n{'='*80}")
    print("Sample (Latest 3):")
    print(f"{'='*80}\n")

    for i, update in enumerate(shift_updates[:3], 1):
        print(f"{i}. [{update['timestamp'][:19]}] by {update['user_id']}")
        print(f"   {update['message'][:300]}...")
        print()

    return shift_updates

if __name__ == "__main__":
    shift_updates = export_full_year_shift_updates()
    print(f"\n✅ COMPLETE! Files ready for Vikrant:")
    print(f"   - exports/shift_updates_full_year.json ({len(shift_updates):,} messages)")
    print(f"   - exports/shift_updates_full_year.csv (for Excel)")
    print(f"\nThis export includes FULL 1-year history with pagination ✓")
