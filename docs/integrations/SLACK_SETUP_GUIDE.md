# Slack Integration Setup Guide

**App ID**: A09RD7SB2TA
**Status**: Credentials Saved - Bot Token Required

---

## Credentials Saved

✅ **App Configuration Credentials** (saved to .env):
- App ID: `A09RD7SB2TA`
- Client ID: `2250749406.9863264376928`
- Client Secret: `your-client-secret`
- Signing Secret: `your-signing-secret`
- Verification Token: `your-verification-token`

---

## Still Needed

To enable the Slack alerts ingestion tool, you need to get the **Bot User OAuth Token**:

### How to Get Bot User OAuth Token

1. **Go to Slack App Settings**:
   ```
   https://api.slack.com/apps/A09RD7SB2TA/oauth
   ```

2. **Navigate to "OAuth & Permissions"** (left sidebar)

3. **Copy "Bot User OAuth Token"**:
   - Starts with `xoxb-`
   - Example format: `xoxb-your-bot-token-here`

4. **Add to .env file**:
   ```bash
   SLACK_BOT_TOKEN=xoxb-your-token-here
   ```

### Get Alert Channel ID

1. **In Slack**, right-click the alerts channel (e.g., #fxcloudwatch-alert)

2. **Click "Copy link"**

3. **Extract Channel ID** from URL:
   ```
   https://integraldev.slack.com/archives/C07XXXXXXXX
                                            ^^^^^^^^^^^
                                            This is the Channel ID
   ```

4. **Add to .env file**:
   ```bash
   SLACK_ALERT_CHANNEL_ID=C07XXXXXXXX
   ```

---

## Required Permissions

Your Slack app needs these OAuth scopes (Bot Token Scopes):

**Required**:
- `channels:history` - Read messages from public channels
- `channels:read` - View basic channel info
- `chat:write` - Send messages (for posting results)

**Recommended**:
- `channels:join` - Auto-join channels
- `users:read` - Get user information

**To Add Scopes**:
1. Go to: https://api.slack.com/apps/A09RD7SB2TA/oauth
2. Scroll to "Scopes" → "Bot Token Scopes"
3. Add the required scopes above
4. Click "Reinstall App" to workspace (generates new token)
5. Copy the new Bot User OAuth Token

---

## Configuration Checklist

- [x] App ID saved
- [x] Client ID saved
- [x] Client Secret saved
- [x] Signing Secret saved
- [x] Verification Token saved
- [ ] **Bot User OAuth Token** (REQUIRED - get from OAuth & Permissions page)
- [ ] **Alert Channel ID** (REQUIRED - get from Slack channel link)
- [ ] Permissions configured (channels:history, channels:read)
- [ ] App installed to workspace

---

## Testing the Integration

Once you have the Bot Token and Channel ID:

### 1. Update .env
```bash
SLACK_BOT_TOKEN=xoxb-your-bot-token-here
SLACK_ALERT_CHANNEL_ID=C07XXXXXXXXX
```

### 2. Test Slack Connection
```bash
poetry run python -c "
from integral_sre.slack_ingestion import SlackAlertIngestion

slack = SlackAlertIngestion()

if slack.is_configured():
    print('✅ Slack configured')
    channel = slack.get_channel_name()
    print(f'   Channel: {channel}')

    # Test fetching messages
    messages = slack.fetch_messages(hours=1, limit=10)
    print(f'   Messages fetched: {len(messages)}')
else:
    print('❌ Slack not configured')
    print('   Missing: SLACK_BOT_TOKEN or SLACK_ALERT_CHANNEL_ID')
"
```

### 3. Test MCP Tool
```bash
# Via Claude Code or Python:
"Ingest Slack alerts from the last 24 hours"
```

Expected output:
```
✅ Ingested 127 alerts from #fxcloudwatch-alert
   Saved to: integral_sre/data/alerts.csv
   Time range: Last 24 hours
```

---

## Troubleshooting

### Error: "invalid_auth"
**Cause**: Bot token is incorrect or expired
**Fix**: Get a new Bot User OAuth Token from OAuth & Permissions page

### Error: "channel_not_found"
**Cause**: Channel ID is incorrect or bot not in channel
**Fix**:
1. Verify channel ID is correct
2. Invite bot to channel: `/invite @YourBotName`

### Error: "missing_scope"
**Cause**: Bot doesn't have required permissions
**Fix**: Add `channels:history` and `channels:read` scopes, then reinstall app

### No Messages Returned
**Cause**: No messages in time window or bot can't see messages
**Fix**:
1. Check channel has messages in the time range
2. Ensure bot is member of channel
3. Verify bot has `channels:history` permission

---

## Current Status

**Credentials**: ✅ App credentials saved
**Bot Token**: ❌ Not yet configured (required)
**Channel ID**: ❌ Not yet configured (required)
**Permissions**: ⚠️ Unknown (check app settings)

**Next Steps**:
1. Get Bot User OAuth Token from https://api.slack.com/apps/A09RD7SB2TA/oauth
2. Get Alert Channel ID from Slack
3. Update .env file
4. Test with `poetry run python` command above

---

## Quick Start (When Ready)

```bash
# 1. Add to .env
echo "SLACK_BOT_TOKEN=xoxb-your-token" >> .env
echo "SLACK_ALERT_CHANNEL_ID=C07XXXXX" >> .env

# 2. Test
poetry run python -c "from integral_sre.slack_ingestion import SlackAlertIngestion; s = SlackAlertIngestion(); print('Configured!' if s.is_configured() else 'Not configured')"

# 3. Use MCP tool
# "Ingest Slack alerts from last 24 hours"
```

---

**Document**: Slack Setup Guide
**App ID**: A09RD7SB2TA
**Status**: Awaiting Bot Token
**Created**: 2025-11-03
