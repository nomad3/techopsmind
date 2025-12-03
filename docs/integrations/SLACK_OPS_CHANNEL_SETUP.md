# Slack Ops Channel Integration Setup

**Purpose**: Enable ingestion of operational messages from #apps-ops2 for pattern analysis and knowledge extraction.

**Channel**: #apps-ops2 (C04TYT1R9UN)
**Use Case**: Analyze shift handoffs, recurring issues, and operational patterns

---

## Prerequisites

- Slack workspace admin access
- Slack app already created: `A09RD7SB2TA`
- Bot already added to #apps-ops2 channel

---

## Step 1: Update Slack App Permissions

The bot needs additional scopes to read private channel history.

### 1.1 Navigate to Slack App Settings

```
https://api.slack.com/apps/A09RD7SB2TA/oauth
```

### 1.2 Add Required Scopes

Go to **OAuth & Permissions** → **Scopes** → **Bot Token Scopes**

**Current Scopes**:
- ✅ `channels:history` - Read messages from public channels
- ✅ `channels:read` - View basic channel info
- ✅ `usergroups:read` - View user groups
- ✅ `chat:write` - Send messages

**Required Additional Scopes**:
- ❌ `groups:history` - Read messages from private channels **(REQUIRED)**
- ❌ `users:read` - View user information for attribution **(OPTIONAL but recommended)**

### 1.3 Reinstall App

After adding scopes:
1. Click **"Install to Workspace"** button
2. Approve the new permissions
3. Copy the new **Bot User OAuth Token**
4. Update `.env` file:
   ```bash
   SLACK_BOT_TOKEN=xoxb-your-new-token-here
   ```

---

## Step 2: Verify Bot Access

### 2.1 Check if Bot is in Channel

```bash
# Via Slack UI
1. Go to #apps-ops2
2. Click channel name → Integrations
3. Verify "Integral SRE Bot" is listed

# Via API
poetry run python -c "from slack_sdk import WebClient; \
  client = WebClient(token='$SLACK_BOT_TOKEN'); \
  print(client.conversations_members(channel='C04TYT1R9UN'))"
```

### 2.2 Test Connection

```bash
poetry run python -m integral_sre.slack_ops_ingestion stats
```

Expected output if properly configured:
```
📊 Ops Messages Statistics
(shows collection info or "No data" if not yet ingested)
```

---

## Step 3: Ingest Historical Data

### 3.1 Ingest 6 Months of Data

```bash
# Ingest last 180 days (6 months)
poetry run python -m integral_sre.slack_ops_ingestion ingest 180
```

Expected output:
```
✅ Ingestion Complete

Messages fetched: ~5000-10000 (varies by channel activity)
Messages stored: ~4000-9000 (after filtering short/empty messages)
Channel: #apps-ops2
Time window: 180 days
Collection: ops_channel_messages
```

### 3.2 Verify Ingestion

```bash
# Check statistics
poetry run python -m integral_sre.slack_ops_ingestion stats

# Search for specific topics
poetry run python -m integral_sre.slack_ops_ingestion search "database replication"
poetry run python -m integral_sre.slack_ops_ingestion search "incident"
poetry run python -m integral_sre.slack_ops_ingestion search "deployment"
```

---

## Step 4: Ongoing Daily Ingestion

### 4.1 Manual Daily Updates

Run daily to keep data fresh:
```bash
# Ingest last 2 days (overlap ensures no gaps)
poetry run python -m integral_sre.slack_ops_ingestion ingest 2
```

### 4.2 Automated Daily Ingestion (Cron Job)

Add to crontab:
```bash
# Run every day at 6 AM
0 6 * * * cd /path/to/gemini-sre-extension && /path/to/poetry run python -m integral_sre.slack_ops_ingestion ingest 2 >> /var/log/slack-ops-ingestion.log 2>&1
```

Or use systemd timer (recommended for servers):

**File: `/etc/systemd/system/slack-ops-ingestion.service`**
```ini
[Unit]
Description=Slack Ops Channel Daily Ingestion
After=network.target

[Service]
Type=oneshot
User=sre
WorkingDirectory=/path/to/gemini-sre-extension
Environment="PATH=/path/to/.local/bin:/usr/bin:/bin"
ExecStart=/path/to/poetry run python -m integral_sre.slack_ops_ingestion ingest 2
StandardOutput=journal
StandardError=journal
```

**File: `/etc/systemd/system/slack-ops-ingestion.timer`**
```ini
[Unit]
Description=Daily Slack Ops Channel Ingestion Timer
Requires=slack-ops-ingestion.service

[Timer]
OnCalendar=daily
OnCalendar=06:00
Persistent=true

[Install]
WantedBy=timers.target
```

Enable timer:
```bash
sudo systemctl enable slack-ops-ingestion.timer
sudo systemctl start slack-ops-ingestion.timer
sudo systemctl status slack-ops-ingestion.timer
```

---

## Step 5: Pattern Analysis

Once data is ingested, run pattern analysis:

```bash
# Analyze patterns and generate report
poetry run python -m integral_sre.slack_ops_analysis
```

This will generate:
- Recurring issue patterns
- Most common incident types
- Peak incident times
- User contribution analysis
- Deployment patterns
- Resolution time analysis

---

## Troubleshooting

### Error: `missing_scope: groups:history`

**Solution**: Add `groups:history` scope (see Step 1.2 above)

### Error: `channel_not_found`

**Solution**: Verify channel ID is correct:
```bash
poetry run python -c "from slack_sdk import WebClient; \
  client = WebClient(token='$SLACK_BOT_TOKEN'); \
  channels = client.conversations_list(types='private_channel'); \
  print([c for c in channels['channels'] if 'ops' in c['name'].lower()])"
```

### Error: `not_in_channel`

**Solution**: Invite bot to channel:
1. Go to #apps-ops2
2. Type: `/invite @Integral SRE Bot`

### No Messages Fetched

**Possible causes**:
1. Bot not in channel → Invite bot
2. Wrong channel ID → Verify with `conversations.list`
3. Time window too narrow → Try longer period
4. Channel has no messages in time window → Check date range

---

## Data Structure

### Vector Store Collection: `ops_channel_messages`

**Metadata Fields**:
- `timestamp`: ISO format datetime
- `user_id`: Slack user ID
- `user_name`: Human-readable name
- `message_type`: incident | deployment | handoff | resolution | question | general
- `is_thread`: Boolean (true if reply in thread)
- `thread_ts`: Thread parent timestamp
- `channel`: "apps-ops2"
- `message_length`: Character count

**Message Types** (auto-detected):
- **incident**: Contains keywords: incident, outage, down, critical, p0, p1
- **deployment**: Contains keywords: deploy, deployment, release
- **handoff**: Contains keywords: handoff, shift, taking over
- **resolution**: Contains keywords: resolved, fixed, working, back up
- **question**: Contains "?"
- **general**: Everything else

---

## Usage Examples

### Search for Incidents

```bash
poetry run python -m integral_sre.slack_ops_ingestion search "database down" | grep incident
```

### Search for Deployment Issues

```bash
poetry run python -m integral_sre.slack_ops_ingestion search "deployment failed"
```

### Find Handoff Notes

```bash
poetry run python -m integral_sre.slack_ops_ingestion search "shift handoff"
```

---

## MCP Tool Integration

Once ingested, the ops messages are available via MCP tools:

```python
# From Claude Code or AI assistant
"Search ops channel messages for recurring database issues from last month"

# Uses MCP tool: search_ops_messages
# Returns: Top 10 relevant messages about database issues
```

See `docs/MCP_TOOLS.md` for complete tool reference.

---

## Environment Variables

Required in `.env`:
```bash
# Slack Bot Token (with groups:history scope)
SLACK_BOT_TOKEN=xoxb-your-token-here

# Ops Channel ID
SLACK_OPS_CHANNEL_ID=C04TYT1R9UN
```

---

## Status

**Current**: Awaiting `groups:history` scope addition to Slack app
**Next Steps**:
1. Add scope to Slack app
2. Reinstall app
3. Update SLACK_BOT_TOKEN in .env
4. Run initial ingestion (180 days)
5. Enable daily automation

---

**Document Version**: 1.0
**Last Updated**: 2025-11-04
**Owner**: SRE Team
