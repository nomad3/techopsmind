# OpsMind MCP Server - Production Deployment Guide

Complete deployment guide for mvfxiadp45 (UAT) and production servers.

## 📋 Overview

**Target Server**: mvfxiadp45 (UAT adapter)
**Deployment Path**: `/integral/apps/opsmind/`
**Access**: Gemini CLI via docker exec (stdio MCP protocol)
**DNS**: opsmind-uat.integral.com (to be configured)

## 🎯 What Gets Deployed

- **MCP Server**: 33 operational tools via Model Context Protocol
- **Vector Store**: 341,264 entries (321K alerts, 18K ops messages, 1,545 servers)
- **Data Size**: 1.6GB uncompressed (710MB compressed backup)
- **Services**: Single Docker container, stdio only, no network exposure

## 🚀 Deployment Steps

### Step 1: Prepare Data Archive (On Your Local Machine)

```bash
# Data archive should already exist
ls -lh opsmind-data-20251107.tar.gz
# Should show: 710M

# If not, create it:
cd integral_sre/data
tar -czf ../../opsmind-data-$(date +%Y%m%d).tar.gz knowledge_base/ alerts.csv historical.db
cd ../..
```

### Step 2: Transfer to mvfxiadp45

```bash
# Copy archive through gateway
scp opsmind-data-20251107.tar.gz aguileras@GATEWAY_HOST:/tmp/

# SSH to gateway
ssh aguileras@GATEWAY_HOST -p 2222

# From gateway, copy to mvfxiadp45
scp /tmp/opsmind-data-20251107.tar.gz mvfxiadp45:/tmp/

# SSH to mvfxiadp45
ssh mvfxiadp45
```

### Step 3: Setup Directory Structure on mvfxiadp45

```bash
# Create application directory
sudo mkdir -p /integral/apps/opsmind
sudo chown $(whoami):$(whoami) /integral/apps/opsmind

# Extract data archive
cd /integral/apps/opsmind
tar -xzf /tmp/opsmind-data-20251107.tar.gz

# Verify extraction
ls -lh data/
# Should show: knowledge_base/, alerts.csv, historical.db

# Verify vector store
du -sh data/knowledge_base/
# Should show: ~1.6G
```

### Step 4: Transfer Application Code

```bash
# On your local machine
# Create deployment package (code only, no data)
tar -czf opsmind-code.tar.gz \
  docker-compose.mcp.yml \
  Dockerfile.mcp \
  deploy-mcp.sh \
  .env.example \
  opsmind/ \
  integral_sre/ \
  core/ \
  plugins/ \
  config/ \
  docs/ \
  pyproject.toml \
  poetry.lock \
  README.md

# Transfer through gateway
scp opsmind-code.tar.gz aguileras@GATEWAY_HOST:/tmp/
ssh aguileras@GATEWAY_HOST -p 2222
scp /tmp/opsmind-code.tar.gz mvfxiadp45:/tmp/

# On mvfxiadp45
cd /integral/apps/opsmind
tar -xzf /tmp/opsmind-code.tar.gz
```

### Step 5: Configure Environment

```bash
# On mvfxiadp45
cd /integral/apps/opsmind

# Create .env from template
cp .env.example .env

# Edit with production values
nano .env

# Required values:
# - GEMINI_API_KEY=<your-key>
# - SSH_GATEWAY_PASSWORD=<password>
# - SLACK_BOT_TOKEN=<token>
# - CONFLUENCE_TOKEN=<token>

# Set secure permissions
chmod 600 .env
```

### Step 6: Deploy

```bash
# On mvfxiadp45
cd /integral/apps/opsmind

# Make deploy script executable
chmod +x deploy-mcp.sh

# Run deployment
./deploy-mcp.sh
```

The script will:
1. ✅ Check Docker requirements
2. ✅ Validate environment variables
3. ✅ Verify data directory exists
4. ✅ Build Docker image
5. ✅ Start MCP server container
6. ✅ Run health checks
7. ✅ Show deployment status

### Step 7: Verify Deployment

```bash
# Check container status
docker ps | grep opsmind-mcp

# View logs
docker logs opsmind-mcp

# Check health
docker inspect opsmind-mcp | grep -A 5 Health

# Test MCP server
docker exec -it opsmind-mcp poetry run python -c "from opsmind.knowledge_base import KnowledgeBase; kb = KnowledgeBase(); print(f'Vector store: {kb.client.get_collection(\"slack_messages\").count():,} alerts')"
```

Expected output: `Vector store: 321,316 alerts`

## 🔧 Gemini CLI Setup

### Install Gemini CLI (On mvfxiadp45)

```bash
# Install Gemini CLI (check official docs for latest method)
# Example:
pip install google-generativeai

# Or if provided by Google:
# curl -sSL https://gemini.google.com/install.sh | bash
```

### Configure MCP Server Connection

Create: `~/.config/gemini/mcp_servers.json`

```json
{
  "mcpServers": {
    "opsmind": {
      "command": "docker",
      "args": ["exec", "-i", "opsmind-mcp", "poetry", "run", "opsmind-server"],
      "description": "OpsMind SRE Operations Platform - 341K vector store entries",
      "autoApprove": ["search_knowledge", "lookup_server_info", "search_inventory"]
    }
  }
}
```

### Test MCP Connection

```bash
# Connect to MCP server
gemini mcp connect opsmind

# Test queries
> list tools
> check_server_health hostname=ppfxiapp1
> search_knowledge query="database replication"
> analyze_alerts service=tpapp025
```

## 👥 Team Access Instructions

### For SRE Team Members:

**Prerequisites:**
- Connected to company VPN
- SSH access to gateway (GATEWAY_HOST:2222)
- SSH access to mvfxiadp45

**Access Steps:**

```bash
# 1. SSH to mvfxiadp45 via gateway
ssh -J aguileras@GATEWAY_HOST:2222 mvfxiadp45

# 2. Configure Gemini CLI (one-time setup)
mkdir -p ~/.config/gemini
cat > ~/.config/gemini/mcp_servers.json <<'EOF'
{
  "mcpServers": {
    "opsmind": {
      "command": "docker",
      "args": ["exec", "-i", "opsmind-mcp", "poetry", "run", "opsmind-server"],
      "description": "OpsMind SRE Operations - 341K entries"
    }
  }
}
EOF

# 3. Run Gemini CLI
gemini mcp connect opsmind

# 4. Available commands (examples):
> check_server_health hostname=lpapp043
> search_knowledge query="JBoss heap memory"
> analyze_alerts service=tpapp025
> get_live_service_metrics region=LDN service=jboss
> search_ops_messages query="deployment issues"
```

## 📊 Available MCP Tools (33 Total)

### Infrastructure Monitoring (5 tools)
- `check_server_health` - CPU, memory, disk, processes
- `check_jboss_health` - JVM heap, GC, threads
- `check_database_health` - Connections, tablespace, replication
- `check_haproxy_health` - Backend status, session counts
- `check_messaging_health` - Queue depths, channel status

### Vector Store Search (10 tools)
- `search_knowledge` - Confluence docs (111 entries)
- `search_inventory` - Server search (1,545 servers)
- `search_slack_messages` - Alert history (321,316 alerts)
- `search_ops_messages` - Ops intelligence (18,249 messages)
- `search_monitoring_urls` - Dashboard URLs (43 entries)
- Plus ingestion tools for each collection

### Alert Intelligence (4 tools)
- `analyze_alerts` - AI-powered pattern detection
- `query_alert_context` - Historical alert context
- `triage_service` - Service-specific triage
- `ingest_slack_alerts` - Manual alert ingestion

### Infrastructure Knowledge (3 tools)
- `lookup_server_info` - Hostname parsing & details
- `find_operations_scripts` - SVN script search
- `get_affected_servers` - Impact analysis

### Prometheus (2 tools)
- `get_live_service_metrics` - Real-time metrics
- `query_prometheus` - Custom PromQL queries

### Operations (3 tools)
- `sync_operations_scripts` - Index SVN scripts
- `search_scripts` - Find operational scripts
- `run_hourly_ingestion` - Manual data sync

### SSH Operations (4 tools - WIP)
- `test_ssh_connection` - Connection testing
- `execute_remote_command` - Remote execution
- `tail_remote_log` - Log tailing
- `execute_on_inventory` - Bulk operations

## 🔧 Management Commands

### Container Management
```bash
# View logs
docker logs opsmind-mcp -f

# Check status
docker ps | grep opsmind-mcp

# Restart
docker compose -f docker-compose.mcp.yml -p opsmind-mcp restart

# Stop
docker compose -f docker-compose.mcp.yml -p opsmind-mcp stop

# Start
docker compose -f docker-compose.mcp.yml -p opsmind-mcp start

# Full shutdown
docker compose -f docker-compose.mcp.yml -p opsmind-mcp down

# Rebuild and restart
docker compose -f docker-compose.mcp.yml -p opsmind-mcp up -d --build
```

### Data Management
```bash
# Check vector store counts
docker exec opsmind-mcp poetry run python -c "
from opsmind.knowledge_base import KnowledgeBase
kb = KnowledgeBase()
print(f'Alerts: {kb.client.get_collection(\"slack_messages\").count():,}')
print(f'Ops: {kb.client.get_collection(\"ops_channel_messages\").count():,}')
"

# Manual data sync (takes ~3 hours)
docker exec opsmind-mcp poetry run python scripts/sync_historical_simple.py

# Backup data
cd /integral/apps/opsmind
tar -czf opsmind-data-backup-$(date +%Y%m%d).tar.gz data/

# Copy backup to safe location
scp opsmind-data-backup-*.tar.gz backup-server:/backups/opsmind/
```

### Monitoring
```bash
# Resource usage
docker stats opsmind-mcp

# Health status
docker inspect opsmind-mcp | grep -A 10 Health

# Application logs
docker logs opsmind-mcp --tail 100 | grep ERROR

# Follow logs
docker logs opsmind-mcp -f
```

## 🔄 Updates

### Updating Code (No Data Changes)
```bash
# On mvfxiadp45
cd /integral/apps/opsmind

# Pull latest code (if git repo)
git pull

# Or transfer new code archive
# scp opsmind-code-new.tar.gz ...
# tar -xzf opsmind-code-new.tar.gz

# Rebuild and restart
docker compose -f docker-compose.mcp.yml -p opsmind-mcp up -d --build
```

### Updating Data
```bash
# Option A: Restore from backup
cd /integral/apps/opsmind
tar -xzf opsmind-data-NEW.tar.gz
docker compose -f docker-compose.mcp.yml -p opsmind-mcp restart

# Option B: Run sync script
docker exec opsmind-mcp poetry run python scripts/sync_historical_simple.py
```

## 🐛 Troubleshooting

### Container Won't Start
```bash
# Check logs
docker logs opsmind-mcp

# Common issues:
# - Missing .env file
# - Missing data directory
# - Memory limits exceeded

# Try interactive mode
docker compose -f docker-compose.mcp.yml -p opsmind-mcp run --rm opsmind-mcp bash
```

### Out of Memory
```bash
# Check memory usage
docker stats opsmind-mcp

# Adjust limits in docker-compose.mcp.yml:
# mem_limit: 8G  (increase from 6G)

# Restart
docker compose -f docker-compose.mcp.yml -p opsmind-mcp up -d --force-recreate
```

### MCP Connection Issues
```bash
# Test stdio connection
docker exec -it opsmind-mcp poetry run opsmind-server

# Should show MCP server initializing

# Test tool list
docker exec opsmind-mcp poetry run python -c "
from opsmind.mcp_server import server
print(f'Tools loaded: {len(server._tool_manager._tools)}')
"
```

### Data Not Found
```bash
# Verify mount
docker inspect opsmind-mcp | grep -A 10 Mounts

# Check data exists on host
ls -lh /integral/apps/opsmind/data/

# If missing, extract backup
cd /integral/apps/opsmind
tar -xzf opsmind-data-20251107.tar.gz
docker compose -f docker-compose.mcp.yml -p opsmind-mcp restart
```

## 🔐 Security Notes

### Access Control
- **VPN Required**: Server only accessible from company VPN
- **SSH Gateway**: Multi-hop authentication via GATEWAY_HOST:2222
- **No Public Ports**: MCP server stdio only, no network exposure
- **No Authentication**: Relies on SSH/VPN for access control

### Data Protection
- Sensitive credentials in `/integral/apps/opsmind/.env` (chmod 600)
- Vector store contains: server hostnames, alert history, ops messages
- No PII or customer data
- SSH passwords encrypted in .env

### Audit Trail
- All MCP tool calls logged in container logs
- Docker logs retained: 10MB x 5 files = 50MB max
- Host logs: `/integral/apps/opsmind/logs/`

## 📈 Monitoring

### Health Checks
```bash
# Container health
docker inspect opsmind-mcp --format='{{.State.Health.Status}}'

# Memory usage
docker stats opsmind-mcp --no-stream

# Resource monitor (built-in)
docker exec opsmind-mcp poetry run python -c "
from opsmind.resource_monitor import get_resource_monitor
monitor = get_resource_monitor()
print(monitor.get_stats())
"
```

### Alerts
- Container OOM: `docker events | grep oom`
- Unhealthy state: Check health status every 60s
- Restart loops: `docker ps -a | grep Restarting`

## 🎓 Training & Usage Examples

### Example 1: Check Server Health
```bash
gemini mcp connect opsmind
> check_server_health hostname=lpapp043

# Returns: CPU, memory, disk, network, top processes
```

### Example 2: Search Historical Alerts
```bash
> search_slack_messages query="tpapp025 FCC-XX-008" n_results=10

# Returns: 10 most relevant alerts from 321K historical alerts
```

### Example 3: Analyze Service Patterns
```bash
> analyze_alerts service=tpapp025 hours=168

# AI analyzes last week of alerts for patterns
```

### Example 4: Find Affected Servers
```bash
> get_affected_servers service_type=jboss region=TOK

# Returns: All Tokyo JBoss servers from inventory
```

### Example 5: Search Ops Knowledge
```bash
> search_ops_messages query="deployment rollback procedure" n_results=5

# Returns: Relevant messages from 18K ops channel history
```

## 📚 Additional Resources

- **Design Document**: `docs/plans/2025-11-19-mvfxiadp45-mcp-deployment-design.md`
- **MCP Tools Reference**: `docs/MCP_TOOLS_COMPLETE_REFERENCE.md`
- **Troubleshooting**: `docs/TROUBLESHOOTING.md`
- **Main README**: `README.md`

## 🆘 Support

### Common Issues

**"Container keeps restarting"**
- Check: `docker logs opsmind-mcp --tail 50`
- Usually: Missing .env or data directory

**"Gemini CLI can't connect"**
- Verify container running: `docker ps | grep opsmind-mcp`
- Check config: `cat ~/.config/gemini/mcp_servers.json`
- Test direct: `docker exec -it opsmind-mcp poetry run opsmind-server`

**"Vector store returns no results"**
- Verify data: `docker exec opsmind-mcp ls -lh /app/integral_sre/data/knowledge_base/`
- Check counts: See "Data Management" section above

### Contact

- **Repository**: https://github.com/your-org/opsmind (if applicable)
- **Internal Docs**: Confluence SRE space
- **Slack**: #sre-tools or #apps-ops2

---

**Deployment Guide Version**: 1.0.0
**Last Updated**: 2025-11-19
