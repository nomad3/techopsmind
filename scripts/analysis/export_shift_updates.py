"""
Export Shift Update messages from ops-apps-2 channel
For Vikrant - extracts all "Shift Update" messages with timestamps
"""
from integral_sre.slack_ops_ingestion import SlackOpsIngestion
from datetime import datetime
import json

def export_shift_updates():
    """Export all Shift Update messages to JSON"""

    ingestion = SlackOpsIngestion()

    print("Searching for 'Shift Update' messages in ops-apps-2...")

    # Get all messages from vector store
    all_data = ingestion.ops_collection.get(include=['documents', 'metadatas'])

    # Filter for shift update messages
    shift_updates = []

    for i in range(len(all_data["documents"])):
        content = all_data["documents"][i]
        metadata = all_data["metadatas"][i]

        # Check if message contains "Shift Update"
        if "shift update" in content.lower():
            # Extract clean message (remove timestamp prefix added during ingestion)
            clean_content = content.split("] ", 1)[-1] if "]" in content else content
            # Remove "User: " prefix
            if ": " in clean_content:
                clean_content = clean_content.split(": ", 1)[-1]

            shift_updates.append({
                "timestamp": metadata.get("timestamp"),
                "user": metadata.get("user_name"),
                "user_id": metadata.get("user_id"),
                "message": clean_content,
                "message_type": metadata.get("message_type"),
                "is_thread": metadata.get("is_thread"),
                "thread_ts": metadata.get("thread_ts"),
                "raw_content": content  # Include raw for reference
            })

    # Sort by timestamp descending (newest first)
    shift_updates.sort(key=lambda x: x["timestamp"], reverse=True)

    print(f"Found {len(shift_updates)} Shift Update messages\n")

    # Save to JSON
    output_file = "shift_updates_export.json"
    with open(output_file, 'w') as f:
        json.dump(shift_updates, f, indent=2)

    print(f"✅ Exported to: {output_file}")

    # Also create a CSV for easier viewing
    import csv
    csv_file = "shift_updates_export.csv"
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['timestamp', 'user', 'message'])
        writer.writeheader()
        for update in shift_updates:
            writer.writerow({
                'timestamp': update['timestamp'],
                'user': update['user'],
                'message': update['message'][:500]  # Truncate for CSV
            })

    print(f"✅ Also exported to CSV: {csv_file}")

    # Print summary
    print(f"\n{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}\n")

    print(f"Total Shift Updates: {len(shift_updates)}")
    print(f"Date Range: {shift_updates[-1]['timestamp'][:10]} to {shift_updates[0]['timestamp'][:10]}")

    # Count by user
    by_user = {}
    for update in shift_updates:
        user = update['user']
        by_user[user] = by_user.get(user, 0) + 1

    print(f"\nShift Updates by User:")
    for user, count in sorted(by_user.items(), key=lambda x: x[1], reverse=True):
        print(f"  {user}: {count}")

    print(f"\n{'='*80}")
    print("Sample (First 3):")
    print(f"{'='*80}\n")

    for i, update in enumerate(shift_updates[:3], 1):
        print(f"{i}. [{update['timestamp'][:19]}] by {update['user']}")
        print(f"   {update['message'][:200]}...")
        print()

    return shift_updates

if __name__ == "__main__":
    shift_updates = export_shift_updates()
    print(f"\n✅ Done! Files ready for Vikrant:")
    print(f"   - shift_updates_export.json ({len(shift_updates)} messages)")
    print(f"   - shift_updates_export.csv (for Excel)")
