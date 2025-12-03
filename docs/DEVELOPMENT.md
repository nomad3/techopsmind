# CLAUDE.md - Integral SRE Assistant Repository Guide

This file provides guidance to Claude Code/Gemini CLI when working with the Integral SRE Assistant MCP server.

## Repository Overview

**Type**: MCP (Model Context Protocol) Server for SRE Operations
**Purpose**: AI-powered infrastructure monitoring, alert triage, and operational intelligence for Integral FX trading platform
**Infrastructure**: 800+ servers across 4 production regions (LDN, NYC, SG, TYO)
**Tools**: 19 MCP tools for comprehensive monitoring, alerting, and remote operations

## Architecture

```
MCP Client (Claude Code, Gemini CLI)
    ↓ stdio/JSON-RPC
MCP Server (integral_sre/mcp_server.py)
    ↓
19 Tools → Monitoring + SSH + Knowledge Base
    ↓
Infrastructure:
    • Prometheus (metrics)
    • SSH Jump Hosts (production access)
    • Confluence (documentation)
    • Slack (alerts)
    • ChromaDB (RAG knowledge base)
    • SQLite (historical data)
```

## Project Structure

```
gemini-sre-extension/
├── integral_sre/                    # Main package
│   ├── mcp_server.py               # MCP server - 19 tools (MAIN ENTRY POINT)
│   │
│   ├── # Alert Intelligence
│   ├── alert_context.py            # Pattern recognition (8 error families, 6 high-chatter services)
│   ├── alerts.py                   # Alert analysis with Gemini AI
│   │
│   ├── # Infrastructure Monitoring (NEW)
│   ├── infrastructure_monitoring.py # Disk/CPU/Memory/IOPS/Network monitoring
│   ├── jboss_monitoring.py         # JVM/JBoss health (heap, GC, threads, pools, caches)
│   ├── database_monitoring.py      # MySQL/MariaDB (replication, queries, InnoDB)
│   ├── haproxy_monitoring.py       # Load balancer monitoring
│   ├── messaging_monitoring.py     # MQ Series + RabbitMQ monitoring
│   │
│   ├── # SSH Infrastructure (NEW)
│   ├── ssh_helper.py               # Multi-hop SSH: Gateway → Backup → Target
│   ├── infrastructure.py           # SVN knowledge (hostname parsing, script discovery)
│   │
│   ├── # Knowledge & Data
│   ├── knowledge_base.py           # RAG system (ChromaDB vector store)
│   ├── historical_data.py          # SQLite tracking (incidents, capacity, deployments)
│   ├── confluence_digest.py        # Confluence API integration
│   ├── slack_alerts.py             # Slack alerting
│   ├── slack_ingestion.py          # Slack alert ingestion
│   │
│   ├── # Utilities
│   ├── triage.py                   # Service triage logic
│   ├── runbooks.py                 # Runbook management
│   ├── utils.py                    # Shared utilities & logging
│   │
│   └── data/
│       ├── alerts_context.yaml     # Alert pattern database
│       ├── alerts.csv              # Alert data
│       ├── incidents.csv           # Historical incidents
│       └── knowledge_base/         # ChromaDB vector store (116 docs + CLAUDE.md)
│
├── Master_Daily_Shift_Check.md    # Comprehensive shift runbook (v3.0)
├── .env.example                    # Configuration template (includes SSH credentials)
├── pyproject.toml                  # Poetry package (v0.5.0)
└── README.md                       # Main documentation (PRODUCTION FOCUSED)
```

## Core Capabilities

### 1. Infrastructure Monitoring (5 tools)

**Real-time monitoring with threshold-based alerting**:
- `check_server_health` - Disk usage (per-partition), IOPS, CPU, memory, swap
- `check_jboss_health` - JVM heap, GC performance, thread pools, connection pools, caches
- `check_database_health` - Replication lag, query performance, InnoDB metrics
- `check_haproxy_health` - Backend status, session utilization, response times
- `check_messaging_health` - MQ Series queue depths, RabbitMQ alarms

**Dual-mode operation**:
- **Prometheus Mode** (default): Query metrics from Prometheus exporters
- **SSH Mode** (`USE_SSH_MONITORING=true`): Direct command execution on servers

**Thresholds**: All monitoring matches Master_Daily_Shift_Check.md runbook values
- 🟢 OK: Within normal range
- 🟡 WARNING: Approaching threshold
- 🔴 CRITICAL: Threshold exceeded

### 2. SSH Remote Access (3 tools) - CRITICAL FOR PRODUCTION

**SSH is REQUIRED to access all production servers**

**Flow**: Gateway (GATEWAY_HOST:2222) → Backup (sudo su) → Target (as root)

Tools:
- `test_ssh_connection` - Validate connectivity + quick health check (load avg, memory)
- `execute_remote_command` - Run shell commands as root on target servers
- `tail_remote_log` - Retrieve log files from remote servers

**Configuration** (`.env`):
```bash
SSH_GATEWAY_HOST=GATEWAY_HOST
SSH_GATEWAY_PORT=2222
SSH_GATEWAY_USER=aguileras
SSH_GATEWAY_PASSWORD=@SebaSofi.2k25!!
SSH_BACKUP_HOST=backup
USE_SSH_MONITORING=true
```

**Implementation** (`ssh_helper.py`):
- Multi-hop SSH with nested command execution
- Legacy SSH algorithm support (`diffie-hellman-group1-sha1`, `ssh-rsa`)
- Automated password authentication via `sshpass`
- Proper command escaping for nested shells

### 3. Alert Intelligence (4 tools)

**Pattern recognition with 85% confidence noise detection**:
- `analyze_alerts` - AI-powered alert pattern analysis
- `query_alert_context` - Query 8 error families, 6 high-chatter services
- `triage_service` - Multi-source triage with infrastructure awareness
- `ingest_slack_alerts` - Fetch production alerts from Slack

**Alert Context Database** (`alerts_context.yaml`):
- **8 Error Families**: CLB-XX-029, UA-XX-008, FCC-XX-008, IOICLOB-XX-035, etc.
- **6 High-Chatter Services**: LClobVS1 (10-30/10m baseline), UA-GRP2-S3, ClbVS, etc.
- **4 Regional Patterns**: PROD-LDN, PROD-NYC, PROD-SG, PROD-TK

### 4. Infrastructure Knowledge (3 tools) - SVN Integration

**800+ servers, 65+ script categories, 2000+ operations scripts**

- `lookup_server_info` - Parse hostname (ppfxiadp1 → PROD FX Integral Adapter 1 London)
- `find_operations_scripts` - Search SVN scripts (restart, jboss, db, nagios, deploy, etc.)
- `get_affected_servers` - Get blast radius (LClobVS1 → 36 servers across 4 regions)

**Hostname Convention**:
```
[location][system][number]
pp = Production Primary (London)
lp = Production LMAX (London)
np = Production (NYC)
sp = Production (Singapore)
tp = Production (Tokyo)

fxiadp = FX Integral Adapter
fxiapp = FX Integral Application
fxidb = FX Integral Database
fxiclob = CLOB Server
```

**SVN Script Categories** (`/integral/ops/scripts/`):
- restart (81 scripts), jboss (96), db (251), nagios (54), deploy (45), backup (65), fxi (373)

### 5. Knowledge & Operations (4 tools)

- `search_knowledge` - Semantic search (116 docs + CLAUDE.md via ChromaDB)
- `get_runbook` - Fetch service runbooks from Confluence
- `get_incident_history` - Query historical incidents with timeline/resolution
- `shift_check` - Generate shift handover checklist

## Key Technical Decisions

### MCP Server Design (`mcp_server.py`)

**Entry Point**: `main()` → `async_main()` → stdio_server
**Tool Count**: 19 tools (streamlined from initial 16)
**Handler Pattern**: Each tool has `async def handle_<tool_name>(args: dict) -> list[TextContent]`

**Critical Guidelines**:
- Tool descriptions must be narrow and unambiguous (Anthropic MCP policy)
- Use `readOnlyHint` and `destructiveHint` annotations
- Token-efficient responses
- **NEVER write to stdout** (breaks stdio protocol) - use stderr for logging

**Tool Definition Pattern**:
```python
Tool(
    name="check_server_health",
    description="Narrow, specific description of what tool does",
    inputSchema={
        "type": "object",
        "properties": {
            "server": {"type": "string", "description": "..."},
            "server_type": {"type": "string", "enum": ["database", "application", ...]}
        },
        "required": ["server", "server_type"]
    }
)
```

**Tool Routing** (`call_tool()`):
```python
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    if name == "check_server_health":
        result = await handle_check_server_health(arguments)
    elif name == "test_ssh_connection":
        result = await handle_test_ssh_connection(arguments)
    # ... etc
```

### Monitoring Architecture

**Prometheus Integration**:
- All monitoring tools query Prometheus by default
- Exporters: node_exporter, jmx_exporter, mysqld_exporter, haproxy_exporter, MQ/RabbitMQ exporters
- Prometheus URL: Configurable via `PROMETHEUS_URL` env var
- Per-DC Prometheus instances: `prometheus-{ldn|nyc|sg|tyo}.integral.com:9090`

**SSH Fallback Mode**:
- When `USE_SSH_MONITORING=true`, monitoring tools execute commands via SSH
- Functions: `check_disk_usage_ssh()`, `check_cpu_usage_ssh()`, `check_memory_usage_ssh()`
- Commands: `df -h`, `top -bn1`, `free -m`, `iostat -x`

**Threshold Sources**: All thresholds match `Master_Daily_Shift_Check.md` runbook

### Data Storage

**ChromaDB** (RAG Knowledge Base):
- Collection: `integral_sre_docs` - 116 Confluence documents + CLAUDE.md
- Collection: `integral_sre_alerts` - Alert data for semantic search
- Embeddings: sentence-transformers
- Location: `integral_sre/data/knowledge_base/`

**SQLite** (Historical Tracking):
- Tables: tool_interactions, incidents, capacity_changes, deployments
- Purpose: Trend analysis, interaction logging, shift handoff tracking
- Location: `integral_sre/data/historical.db`

**YAML** (Alert Patterns):
- File: `integral_sre/data/alerts_context.yaml`
- Contains: 8 error families, 6 high-chatter services, regional patterns, noise baselines

### SSH Security Model

**Access Chain**:
1. VPN required to reach gateway (GATEWAY_HOST)
2. Gateway SSH with legacy algorithms (security exception for old infrastructure)
3. Gateway → Backup via SSH
4. Backup → sudo su (become root)
5. Backup (as root) → Target via SSH
6. Execute command on target

**Security Considerations**:
- Password stored in `.env` (NOT committed - in `.gitignore`)
- All commands execute with **root privileges** on production servers
- Use `execute_remote_command` with caution
- Prefer monitoring tools over direct command execution
- SSH helper includes command escaping for nested shells

**Prerequisites**:
- `sshpass` must be installed (`brew install esolitos/ipa/sshpass`)
- VPN connection active
- SSH credentials configured in `.env`

## Development Guidelines

### Adding New Monitoring Capabilities

1. **Create monitoring module** (`integral_sre/<feature>_monitoring.py`):
   ```python
   class FeatureMonitoring:
       def __init__(self, prometheus_url: str = "http://localhost:9090"):
           self.prometheus_url = prometheus_url

       def comprehensive_check(self, server: str) -> Dict[str, Any]:
           # Return structured dict with checks, status, critical_count, warning_count
   ```

2. **Add tool to mcp_server.py**:
   - Import module
   - Initialize in module initialization section
   - Add `Tool()` definition to `list_tools()`
   - Add handler function `async def handle_<tool_name>()`
   - Add routing in `call_tool()`

3. **Update documentation**:
   - README.md tool count and table
   - CLAUDE.md capabilities section
   - Master_Daily_Shift_Check.md if applicable

### Modifying SSH Functionality

**File**: `integral_sre/ssh_helper.py`

**Key Classes**:
- `SSHConfig` - Configuration dataclass (loads from env)
- `SSHJumpHost` - Main SSH execution class

**Adding New SSH Operations**:
```python
def new_operation(self, target_host: str) -> Optional[Dict[str, Any]]:
    command = "your bash command here"
    result = self.execute_command(target_host, command)
    if result["success"]:
        # Parse result["stdout"]
        return {...}
    return None
```

### Testing Changes

**Prerequisites**:
```bash
poetry install --with dev
```

**Run Tests**:
```bash
# All tests
poetry run pytest

# Specific test
poetry run pytest tests/test_mcp_end_to_end.py

# With coverage
poetry run pytest --cov=integral_sre
```

**Manual MCP Server Testing**:
```bash
# Start server
poetry run integral-sre-server

# Test SSH
export SSH_GATEWAY_PASSWORD="..."
python -c "from integral_sre.ssh_helper import test_ssh_connection; print(test_ssh_connection('ppfxidb1'))"

# Test monitoring
python -m integral_sre.infrastructure_monitoring
```

## Environment Configuration

**Required Variables** (`.env`):
```bash
# AI
GEMINI_API_KEY=<your_key>

# SSH (CRITICAL for production)
SSH_GATEWAY_HOST=GATEWAY_HOST
SSH_GATEWAY_PORT=2222
SSH_GATEWAY_USER=aguileras
SSH_GATEWAY_PASSWORD=@SebaSofi.2k25!!
SSH_BACKUP_HOST=backup
USE_SSH_MONITORING=true

# Prometheus
PROMETHEUS_URL=http://localhost:9090  # Or per-DC: prometheus-ldn.integral.com:9090

# Confluence (optional for knowledge base sync)
CONFLUENCE_URL=https://yourcompany.atlassian.net
CONFLUENCE_USER=your.email@company.com
CONFLUENCE_TOKEN=<token>

# Slack (optional for alert ingestion)
SLACK_BOT_TOKEN=xoxb-...
SLACK_ALERT_CHANNEL_ID=C1234567890
```

## Key Files to Understand

**MOST IMPORTANT**:
1. `integral_sre/mcp_server.py` - All 19 tools defined and routed here
2. `integral_sre/ssh_helper.py` - SSH infrastructure (Gateway → Backup → Target)
3. `Master_Daily_Shift_Check.md` - Comprehensive runbook with all thresholds
4. `.env.example` - Complete configuration template

**Monitoring Modules**:
5. `integral_sre/infrastructure_monitoring.py` - Disk/CPU/Memory/IOPS/Network
6. `integral_sre/jboss_monitoring.py` - JVM/JBoss health
7. `integral_sre/database_monitoring.py` - MySQL/MariaDB
8. `integral_sre/haproxy_monitoring.py` - Load balancers
9. `integral_sre/messaging_monitoring.py` - MQ Series + RabbitMQ

**Infrastructure Knowledge**:
10. `integral_sre/infrastructure.py` - SVN integration (hostname parsing, script discovery)
11. `integral_sre/alert_context.py` - Alert intelligence (8 families, 6 services)
12. `integral_sre/data/alerts_context.yaml` - Alert pattern database

## Common Operations

### Start MCP Server
```bash
poetry run integral-sre-server
```

### Connect Claude Code
Add to `~/.config/claude-code/mcp_config.json`:
```json
{
  "mcpServers": {
    "integral-sre": {
      "command": "poetry",
      "args": ["run", "integral-sre-server"],
      "cwd": "/path/to/gemini-sre-extension",
      "env": {
        "GEMINI_API_KEY": "your_key_here"
      }
    }
  }
}
```

### Query Infrastructure
```bash
# Via MCP tools (from Claude Code/Gemini CLI)
check_server_health server=ppfxidb1 server_type=database
test_ssh_connection target_host=ppfxiapp1
execute_remote_command target_host=npfxidb1 command="df -h"
```

### Sync Knowledge Base
```bash
poetry run python -m integral_sre.knowledge_base sync
```

## Version & Status

**Current Version**: 0.5.0
**Status**: Production-ready
**Last Updated**: 2025-11-02
**Tool Count**: 19 (11 original + 5 monitoring + 3 SSH)
**Infrastructure**: 800+ servers across 4 regions
**Knowledge Base**: 116 documents + infrastructure guide

## When to Modify This Repository

**DO modify when**:
- Adding new monitoring capabilities (new server types, metrics)
- Enhancing SSH operations (new remote commands)
- Adding new MCP tools for operations
- Updating alert patterns (`alerts_context.yaml`)
- Improving triage logic

**DON'T modify**:
- Core MCP protocol implementation (already solid)
- SSH security model (production-validated)
- Tool naming/structure (breaking change for users)

**Use Claude Code/Gemini CLI for**:
- All modifications (follow patterns above)
- Adding new features
- Refactoring code
- Documentation updates
