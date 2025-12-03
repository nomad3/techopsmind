# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**OpsMind** - Company-agnostic SRE operations platform with AI-powered monitoring, plugin architecture for multi-company support, and comprehensive infrastructure observability via Model Context Protocol (MCP).

**Core Function**: MCP server exposing infrastructure monitoring, alert intelligence, and operational knowledge. Plugin-based architecture allows customization for different companies.

**Current Scale** (v1.0.0, Updated 2025-11-08):
- **Infrastructure**: 1,545 servers indexed across 6 datacenters (NY, LDN, TYO, SG, UAT, DR)
- **MCP Tools**: 33 tools (29 production + 4 SSH WIP)
- **Vector Store**: 341,264 total entries across 6 collections (synced 2025-11-08)
- **Monitoring**: Prometheus integration across 5 regional instances
- **Ops Intelligence**: 321,316 Slack alerts (1 year), 18,249 ops messages (1 year), 111 Confluence docs
- **Architecture**: Plugin-based (currently Integral plugin operational)

## Quick Start

```bash
# Install and configure
poetry install
cp .env.example .env
# Edit .env: Set GEMINI_API_KEY, SSH_GATEWAY_PASSWORD, CONFLUENCE_TOKEN

# Start MCP server (for Claude Code)
poetry run opsmind-server

# Web Stack (Development)
# Terminal 1 - Backend API
cd backend
poetry install
poetry run uvicorn main:app --reload  # Runs on http://localhost:8000

# Terminal 2 - Frontend
cd frontend
npm install
npm run dev          # Dev server at http://localhost:5173
npm run build        # Production build
npm run lint         # ESLint

# Dashboard (Go TUI)
cd dashboard && go build -o integral-sre-dashboard
./integral-sre-dashboard

# Run tests
poetry run pytest                                    # All tests
poetry run pytest tests/test_ssh_diagnostic.py       # Single test file
poetry run pytest -v                                 # Verbose output

# Code quality
poetry run black opsmind/ tests/                     # Format
poetry run ruff check opsmind/ tests/                # Lint
poetry run mypy opsmind/                             # Type check

# Vector store operations
poetry run python -m opsmind.knowledge_base sync                           # Sync Confluence
poetry run python -m opsmind.knowledge_base search "database replication"  # Search

# Bulk historical sync (one-time, takes ~3 hours)
poetry run python scripts/sync_historical_simple.py    # Sync 1 year of Slack alerts + ops messages

# Data backup (creates 710MB compressed archive)
cd integral_sre/data && tar -czf ../../opsmind-data-$(date +%Y%m%d).tar.gz knowledge_base/ alerts.csv

# Restore from backup
tar -xzf opsmind-data-20251107.tar.gz -C ./          # Extracts to ./knowledge_base/ and ./alerts.csv
# Files are placed at:
#   ./integral_sre/data/knowledge_base/       (ChromaDB collections directory)
#   ./integral_sre/data/alerts.csv            (Historical alerts data)

# Docker Deployment (Production)
./deploy.sh          # Deploy to techopsmind.com with SSL
docker-compose -f docker-compose.web.yml -p opsmind ps      # Check status
docker-compose -f docker-compose.web.yml -p opsmind logs -f # View logs
```

### MCP Server Configuration

Add to `~/.config/claude-code/mcp_config.json`:
```json
{
  "mcpServers": {
    "opsmind": {
      "command": "poetry",
      "args": ["run", "opsmind-server"],
      "cwd": "/path/to/opsmind"
    }
  }
}
```

## Architecture

### Multi-Component Design

**Python (opsmind/)**: MCP server with 31 modules, vector store, AI integrations
- Strength: Rich ecosystem (ChromaDB, sentence-transformers, Google AI, MCP SDK)
- Role: Backend intelligence, data processing, infrastructure operations
- Entry point: `opsmind/mcp_server.py`

**Go (dashboard/)**: Terminal dashboard with Bubbletea TUI
- Strength: Fast compilation, excellent concurrency, robust terminal UI libraries
- Role: Real-time monitoring interface for terminal users
- Communication: Spawns Python MCP server via direct tools client
- Status: ✅ Production Ready (v0.6.0)

**React (frontend/)**: Web dashboard with TypeScript + Vite
- Strength: Modern web UI, accessible to non-technical users
- Role: Web-based alternative to terminal dashboard
- Stack: React 19, TypeScript, Vite 7, TailwindCSS, React Query, React Router
- Status: ✅ Phase 3 Complete (Dashboard, Command Palette, Server Search, Real-time SSE)
- Components: 4 (CommandPalette, ServerTable, ToolRunner, + pages)
- Pages: Dashboard (real-time metrics), ServerList (search), Alerts (monitoring)

**FastAPI Backend (backend/)**: REST API for web frontend
- Stack: FastAPI, Pydantic, SSE-Starlette, Uvicorn
- Role: HTTP/SSE API layer wrapping MCP server
- Routes: Status, Search, Tools (5 endpoints), Events (SSE streaming)
- Integration: MCPService wrapper for opsmind MCP tools
- Status: ✅ Production Ready

### Full Stack Architecture Flow
```
Web Browser (https://techopsmind.com)
    ↓ HTTPS
Nginx Reverse Proxy
    ├─→ Frontend (React SPA)
    └─→ /api/* → FastAPI Backend
                    ↓
            MCPService Wrapper
                    ↓
Claude Code/AI Client ← → MCP Server (opsmind/mcp_server.py)
    ↓ stdio (JSON-RPC)
Infrastructure Layer
    • Prometheus (metrics)      • SSH (multi-hop)
    • ChromaDB (6 collections)  • Gemini AI (analysis)
    • Confluence (docs)         • OpsGenie (incidents)
    • SQLite (historical)       • Slack (alerts)
    ↓
1,545 Servers (6 datacenters: LDN, NYC, SG, TYO, UAT, DR)
```

### Python Module Organization (31 modules in opsmind/)

**Core**: `mcp_server.py` (main entry point, 33 tool definitions, 4,346 lines)

**Monitoring**: `infrastructure_monitoring.py`, `database_monitoring.py`, `jboss_monitoring.py`, `haproxy_monitoring.py`, `messaging_monitoring.py`, `prometheus_live_metrics.py`

**Data & Knowledge**: `knowledge_base.py` (ChromaDB vector store), `historical_data.py` (SQLite tracking), `confluence_digest.py`

**Infrastructure Access**: `ssh_helper.py` (multi-hop SSH), `infrastructure.py` (hostname parsing, SVN scripts), `resource_monitor.py` (memory tracking)

**Alert Management**: `alerts.py`, `alert_context.py` (AI pattern detection), `triage.py`, `triage_enhanced.py`, `slack_alerts.py`, `slack_ingestion.py`, `slack_ops_ingestion.py`, `slack_ops_analysis.py`, `slack_auto_ingestion.py`

**Integrations**: `opsgenie_integration.py`, `monitoring_urls.py`, `script_scanner.py`, `data_server_ingestion.py`

**Utilities**: `cli.py`, `digest.py`, `metrics.py`, `runbooks.py`, `utils.py`

### FastAPI Backend Organization (backend/)

**Entry Point**: `main.py` (FastAPI app with lifespan management, CORS, router registration)

**API Layer** (`api/`):
- `mcp_service.py` - MCPService wrapper class for opsmind MCP tools
- `routes/status.py` - System status and plugin info endpoints
- `routes/search.py` - Server inventory semantic search
- `routes/tools.py` - MCP tool execution endpoints (5 tools)
- `routes/events.py` - Server-Sent Events for real-time updates

**Key Pattern**: FastAPI wraps opsmind MCP server, exposing tools via REST API

### React Frontend Organization (frontend/src/)

**Entry Point**: `main.tsx` (React Query + React Router setup)

**Pages** (`pages/`):
- `Dashboard.tsx` - Real-time system status, plugins, quick tools (299 lines)
- `ServerList.tsx` - Server search with ServerTable component
- `Alerts.tsx` - Real-time alert monitoring (147 lines)

**Components** (`components/`):
- `CommandPalette.tsx` - Global Cmd+K interface with navigation (104 lines)
- `ServerTable.tsx` - Search results table with React Query (120+ lines)
- `ToolRunner.tsx` - Dynamic tool execution UI (198 lines)

**Library** (`lib/`):
- `api.ts` - API client with fetch wrapper, 10+ typed functions (215 lines)
- `types.ts` - TypeScript interfaces for all API responses (68 lines)

**Hooks** (`hooks/`):
- `useSSE.ts` - EventSource integration with React Query cache updates (77 lines)

**Key Pattern**: React Query for data fetching, SSE for real-time updates, TypeScript throughout

### Plugin Architecture (In Progress)

OpsMind is being refactored to support multiple companies via plugins:

**Current State**:
- All code in `opsmind/` directory (Integral-specific implementation)
- 33 MCP tools operational
- Server renamed to `opsmind-server` but core logic is Integral-focused

**Target State** (see README.md):
- Core framework in `core/` (company-agnostic)
- Company plugins in `plugins/integral/`, `plugins/your_company/`
- Each plugin provides: custom hostname parsing, thresholds, alert patterns, MCP tools
- Plugin discovery and loading system

**Branch**: `refactor/company-agnostic`
**Status**: Phase 1 complete (server functional, memory leaks fixed, resource monitoring active)
**Remaining Work**: Extract Integral-specific code into plugin, create plugin template

See README.md section "Creating a Plugin for Your Company" for plugin development guide.

## MCP Tools (33 Total)

**Infrastructure Monitoring** (5 tools) - ✅ PRODUCTION
- Dual-mode: Prometheus metrics OR SSH command execution
- Tools: check_server_health, check_jboss_health, check_database_health, check_haproxy_health, check_messaging_health
- Thresholds from production runbook (docs/RUNBOOK.md)

**SSH Operations** (4 tools) - ⚠️ WORK IN PROGRESS
- Tools: test_ssh_connection, execute_remote_command, tail_remote_log, execute_on_inventory
- **STATUS**: Implemented but not functional due to multi-hop authentication issue
- Gateway connection works; backup hop has host key verification failure

**Alert Intelligence** (4 tools) - ✅ PRODUCTION
- Tools: analyze_alerts, query_alert_context, triage_service, ingest_slack_alerts
- Uses alert_context.yaml: 8 error families, 6 high-chatter services
- 85% confidence noise detection with Gemini AI pattern analysis

**Vector Store** (10 tools) - ✅ PRODUCTION
- Tools: search_knowledge, search_opsgenie, search_monitoring_urls_kb, ingest_monitoring_urls, ingest_opsgenie_data, ingest_slack_alerts, search_ops_messages, ingest_data_server, search_inventory, sync_inventory
- Collections: confluence_docs (117), server_inventory (1,545), slack_messages (1,000), ops_channel_messages (8,169), monitoring_urls (43), alert_history (0)

**Operations Scripts** (2 tools) - ✅ PRODUCTION
- Tools: sync_operations_scripts, search_scripts
- Indexes bash/python/perl scripts from /integral/ops/scripts

**Infrastructure Knowledge** (3 tools) - ✅ PRODUCTION
- Tools: lookup_server_info, find_operations_scripts, get_affected_servers
- Hostname parsing: ppfxidb1 → Production Primary FX Integral Database 1 London
- SVN script discovery: 65+ categories, 2000+ scripts

**Ops Intelligence** (2 tools) - ✅ PRODUCTION
- Tools: search_ops_messages, get_ops_insights
- Analyzes operational experience from #apps-ops2 channel

**Prometheus** (2 tools) - ✅ PRODUCTION
- Tools: get_live_service_metrics, query_prometheus
- 5 regional instances (NY, LDN, TYO, SG, UAT)

**Auto-Ingestion** (1 tool) - ✅ PRODUCTION
- Tool: run_hourly_ingestion
- Built into MCP server: Hourly Slack + Daily Confluence (no cron needed)

## Key Technical Patterns

### Adding New MCP Tools

1. **Define tool** in `list_tools()` (~line 56-850 in mcp_server.py):
```python
Tool(
    name="your_tool_name",
    description="Specific description (avoid broad/generic)",
    inputSchema={...}
)
```

2. **Add handler route** in `call_tool()` (~line 853-950):
```python
elif name == "your_tool_name":
    result = await handle_your_tool_name(arguments)
```

3. **Implement handler** after other handlers (~line 2400+):
```python
async def handle_your_tool_name(args: dict) -> list[TextContent]:
    # Implementation
    return [TextContent(type="text", text=output)]
```

4. **Update documentation**: README.md, CLAUDE.md, pyproject.toml version

### Vector Store Integration

```python
from opsmind.knowledge_base import KnowledgeBase

kb = KnowledgeBase()

# Ingest data
result = kb.sync_from_<source>(...)  # Returns Dict with status, count, timestamp

# Search
results = kb.search_<collection>(query, n_results=10, filters={...})
# Returns List[Dict] with content, metadata, relevance_score
```

**Active Collections** (341,264 total entries as of 2025-11-08):
- `sync_from_confluence()` / `search()` - Documentation (111 docs)
- `sync_from_opsgenie()` / `search_opsgenie()` - Incidents (0 currently)
- `sync_monitoring_urls()` / `search_monitoring_urls()` - Dashboard URLs (43)
- `sync_inventory_from_csv()` / `search_inventory()` - Server inventory (1,545)
- `sync_ops_messages()` / `search_ops_messages()` - Ops channel messages (18,249 - full year)
- `ingest_slack_alerts()` / `search_slack_messages()` - Slack alerts (321,316 - full year)

### SSH Execution Pattern

```python
from opsmind.ssh_helper import get_ssh_helper

ssh = get_ssh_helper()  # Loads config from .env

result = ssh.execute_command(
    target_host="ppfxiapp1",
    command="systemctl status jboss",
    timeout=30
)
# Returns: {stdout, stderr, exit_code, success, target_host, command}
```

**Multi-hop chain**: sshpass → gateway (w/ legacy algos) → backup (sudo su) → target (as root)

### Adding New Monitoring Module

1. Create `opsmind/{component}_monitoring.py`:
```python
class ComponentMonitoring:
    def __init__(self, prometheus_url: str):
        self.prometheus_url = prometheus_url

    def check_health(self, instance: str) -> Dict:
        # Query Prometheus OR execute SSH commands
        # Return: {status: green/yellow/red, metrics: {...}, issues: [...]}
```

2. Add tool to mcp_server.py (follow pattern above)
3. Add thresholds to docs/RUNBOOK.md (must match runbook values)

### Adding Vector Store Collection

1. Add methods to `knowledge_base.py`:
```python
def sync_from_<source>(self) -> Dict:
    collection = self.client.get_or_create_collection(name="...")
    # Process data
    embeddings = self.embedding_model.encode(documents)
    collection.upsert(documents=..., embeddings=..., metadatas=..., ids=...)
    return {"status": "success", "synced_count": len(documents)}

def search_<collection>(self, query: str, n_results: int = 10) -> List[Dict]:
    # Generate query embedding and search
```

2. Add MCP tools for `ingest_<source>` and `search_<source>`
3. Update CLAUDE.md and README.md with new collection count

## Critical Constraints

### MCP Protocol Requirements
- **NEVER write to stdout** (breaks stdio JSON-RPC) - use stderr for logging
- Tool descriptions must be narrow/specific (Anthropic MCP policy)
- Use `TextContent(type="text", text=...)` for all responses
- Token efficiency: Summarize when possible, avoid verbose outputs

### SSH Operations
- **VPN required**: All SSH operations need active VPN to reach gateway
- **Root execution**: Commands run as root on target servers (use caution)
- **Legacy algorithms**: Gateway requires `diffie-hellman-group1-sha1`, `ssh-rsa`
- **sshpass required**: `brew install esolitos/ipa/sshpass` (macOS)

### Production Infrastructure Knowledge (Integral Plugin)
- **Hostname prefix = location**: `pp`=London Primary, `np`=NYC, `sp`=Singapore, `tp`=Tokyo
- **High-chatter alert baseline**: LClobVS1 can trigger 10-30 alerts/10min (NORMAL)
- **Cross-region replication lag**: <5s local, <60-90s cross-region
- **Trading hours**: Tokyo (00:00-09:00 GMT), Singapore (01:00-10:00), London (08:00-17:00), NYC (13:00-22:00)

### Vector Store
- **Embedding model**: `all-MiniLM-L6-v2` (loaded at startup, ~12s load time)
- **Batch size**: 100 documents for embedding generation
- **Filter syntax**: ChromaDB requires `{"$and": [filter1, filter2]}` for multiple filters
- **CSV parsing**: Use `on_bad_lines='skip'` for inventory files

## Environment Variables

**Required for production operations**:
```bash
# AI (Required)
GEMINI_API_KEY=xxx

# SSH (CRITICAL - enables access to all 1,545 servers)
SSH_GATEWAY_HOST=GATEWAY_HOST
SSH_GATEWAY_PORT=2222
SSH_GATEWAY_USER=aguileras
SSH_GATEWAY_PASSWORD=xxx
USE_SSH_MONITORING=true

# Confluence (Required for docs)
CONFLUENCE_URL=https://integraldev.atlassian.net
CONFLUENCE_USER=simon.aguilera@integral.com
CONFLUENCE_TOKEN=xxx

# Slack (Required for alerts)
SLACK_BOT_TOKEN=xxx
SLACK_ALERT_CHANNEL_ID=C08BZB7T75Y  # #critical-alerts-review
SLACK_OPS_CHANNEL_ID=C04TYT1R9UN     # #apps-ops2

# Prometheus (Regional URLs)
PROMETHEUS_URL=http://data1.integral.com              # Primary/NY
PROMETHEUS_LD4_URL=http://data4.integral.com          # London
PROMETHEUS_TY3_URL=http://data3.integral.com          # Tokyo
PROMETHEUS_SG_URL=http://prometheus.sg.integral.com   # Singapore
PROMETHEUS_UAT_URL=http://data2.integral.com          # UAT

# Optional
OPSGENIE_API_KEY=xxx    # For incident history
ENABLE_HOURLY_INGESTION=true  # Auto-ingestion (default: true)
```

## Critical Infrastructure Components

### SSH Multi-Hop Architecture
- **Gateway**: GATEWAY_HOST:2222 (user: aguileras, requires VPN)
- **Backup**: Intermediate jump host (accessed from gateway)
- **Target**: Any of 1,545 servers (accessed as root from backup)
- **Auth**: Password-based (SSH_GATEWAY_PASSWORD in .env)
- **Algorithms**: Legacy support (`diffie-hellman-group1-sha1`, `ssh-rsa`)

**Current Issue**: Multi-hop authentication failing at backup hop (host key verification)
- Gateway connection: ✅ Works
- Manual SSH: ✅ Works (interactive password prompt)
- Automated multi-hop: ❌ Fails at Gateway → Backup → Target chain

### Vector Store Collections (ChromaDB)
**Total: 1,938 entries across 6 collections (synced 2025-11-07)**

1. `confluence_docs` - 111 Confluence pages (semantic search across 7 spaces)
2. `server_inventory` - 1,545 servers with auto-categorization
3. `slack_messages` - 176 alert messages for pattern analysis
4. `ops_channel_messages` - 63 operational messages from #apps-ops2
5. `monitoring_urls` - 43 dashboard URLs across all regions
6. `alert_history` - 0 entries (available for future use)

### Prometheus Integration
**5 Regional Instances**:
- NY: http://data1.integral.com
- London: http://data4.integral.com
- Tokyo: http://data3.integral.com
- Singapore: http://prometheus.sg.integral.com
- UAT: http://data2.integral.com

**Key Metrics Available**: HAProxy backends, JVM (heap, GC, threads), Oracle DB (sessions, tablespace), System (CPU, load), HTTP metrics

## Server Inventory & Data Sources

**Location**: `docs/data/*-apps.csv` (6 files, 1,545 total entries)
- NY-apps.csv
- LD4-apps.csv
- TY3-apps.csv
- SG-apps.csv
- UAT-apps.csv
- DR-apps.csv

**Format**: CSV with columns: `environment, hostname, service, ..., status`

**Auto-categorization** (in knowledge_base.py):
- Server types: database, application_server, adapter, clob_server, load_balancer, backup_server, ci_cd, monitoring
- Service categories: database, web_server, application, messaging, ci_cd, monitoring, container, security, proxy

**Updating inventory**:
```bash
# After updating CSV files in docs/data/
poetry run python -c "from opsmind.knowledge_base import KnowledgeBase; kb = KnowledgeBase(); print(kb.sync_inventory_from_csv('docs/data'))"
```

## Documentation Structure

### Core Documentation (in docs/)
- **RUNBOOK.md** (v6.2) - Comprehensive operations procedures
- **RUNBOOK_SIMPLIFIED.md** (v1.1) - Manual SSH operations for all 6 datacenters
- **DEVELOPMENT.md** - Technical reference and infrastructure knowledge
- **DASHBOARD.md** - Dashboard design + implementation status
- **TROUBLESHOOTING.md** - Common issues and solutions
- **MCP_TOOLS_COMPLETE_REFERENCE.md** - Detailed reference for all 33 MCP tools

### Integration Guides (docs/integrations/)
- **SLACK_SETUP_GUIDE.md** - Slack configuration
- **SLACK_INGESTION_COMPLETE.md** - Integration status

### Status & Summaries (docs/status/, docs/summaries/)
- **SSH_STATUS.md** - SSH tools WIP status
- **Session records and roadmaps** - Historical development notes

### Web Frontend (docs/plans/)
- **2025-11-06-techopsmind-web-frontend-design.md** - Design document
- **2025-11-06-web-frontend-implementation-plan.md** - Implementation timeline (5-6 weeks)

### Dashboard Project (Go)
- **dashboard/main.go** - Entry point using direct Python tools client
- **dashboard/mcp/** - MCP JSON-RPC client and protocol types
- **dashboard/ui/** - Bubbletea TUI implementation
- **dashboard/README.md** - Dashboard project guide

**Build**: `cd dashboard && go build -o integral-sre-dashboard`

### Frontend Project (React)
- **frontend/src/App.tsx** - Main application component
- **frontend/src/main.tsx** - Entry point
- **frontend/package.json** - Dependencies (React 19, Vite 7)
- **frontend/vite.config.ts** - Build configuration
- **frontend/README.md** - Vite template documentation

**Status**: Project scaffolding complete, implementation in progress

### Tests
- **tests/test_ssh_e2e.py** - End-to-end SSH connectivity test
- **tests/test_ssh_diagnostic.py** - SSH troubleshooting diagnostics
- **tests/test_mcp_end_to_end.py** - MCP server integration tests

## Important Notes & Known Issues

### Alert Context Patterns
Reference `opsmind/data/alerts_context.yaml`:
- **High-chatter services**: LClobVS1 (10-30/10min is NORMAL, not an issue)
- **Error families**: CLB-XX-029, UA-XX-008, FCC-XX-008 have known patterns
- **Noise detection**: 85% confidence threshold for filtering

### Runbook Integration
`docs/RUNBOOK.md` is the operational source of truth:
- Section 1.2.1: All monitoring dashboard URLs
- Section 1.2.2: Vector store quick lookup guide
- Section 1.4: Real server inventory (from vector store)

**All monitoring thresholds in code MUST match runbook values.**

### Auto-Ingestion
Built into MCP server (no cron needed):
- Slack alerts: Every hour (last 2 hours)
- Ops messages: Every hour (last 2 days)
- Confluence docs: Daily at 2:00 AM

Controlled by `ENABLE_HOURLY_INGESTION=true` in .env

## Docker Deployment

### Production Deployment (techopsmind.com)

**One-command deployment:**
```bash
./deploy.sh
```

This script:
1. Checks Docker/Docker Compose requirements
2. Pulls latest code from git
3. Validates .env configuration
4. Builds Docker images (backend + frontend)
5. Starts all services with docker-compose
6. Obtains SSL certificates from Let's Encrypt
7. Runs health checks
8. Shows deployment status

### Docker Architecture

**Services:**
- `backend` - FastAPI on port 8000 (Python 3.11-slim)
- `frontend` - React SPA served by Nginx (multi-stage build)
- `nginx` - Reverse proxy on ports 80/443 with SSL
- `certbot` - Automatic SSL certificate renewal

**Volumes:**
- `backend-data` - Persistent data (knowledge base, historical DB)
- `certbot-conf` - SSL certificates
- `certbot-data` - Certbot challenges
- `nginx-cache` - Nginx cache

**Configuration Files:**
- `docker-compose.web.yml` - Service orchestration
- `backend/Dockerfile` - Backend container (Poetry + dependencies)
- `frontend/Dockerfile` - Frontend multi-stage (build with Node → serve with Nginx)
- `nginx/nginx.conf` - Main nginx config
- `nginx/conf.d/techopsmind.conf` - Domain-specific routing with SSL
- `.env.production.example` - Production environment template
- `DEPLOYMENT.md` - Complete deployment guide

### Management Commands

```bash
# View logs
docker-compose -f docker-compose.web.yml -p opsmind logs -f [service]

# Check status
docker-compose -f docker-compose.web.yml -p opsmind ps

# Restart service
docker-compose -f docker-compose.web.yml -p opsmind restart backend

# Stop all
docker-compose -f docker-compose.web.yml -p opsmind down

# Update deployment
git pull && ./deploy.sh
```

### Nginx Routing

- `GET /` → Frontend (React SPA)
- `POST /api/*` → Backend (FastAPI)
- `GET /api/events/stream` → SSE (24h timeout, no buffering)
- `GET /docs` → API documentation (Swagger UI)
- `GET /redoc` → API documentation (ReDoc)
- `GET /health` → Health check endpoint

**SSL Configuration:**
- Auto-redirect HTTP → HTTPS
- TLS 1.2, TLS 1.3 only
- Modern cipher suites
- HSTS enabled (1 year)
- Certificate auto-renewal every 12 hours

## Version Information

When updating tool count or version:
1. Update `README.md` (header, components table, version section)
2. Update `CLAUDE.md` (this file)
3. Update `pyproject.toml` (version + description)
4. Update `docs/RUNBOOK.md` (if MCP tools affected)

**Current Status** (v1.0.0 OpsMind, 2025-11-08):
- MCP Server: ✅ Production Ready
- MCP Tools: 33 total (29 production + 4 SSH WIP)
- Go Dashboard: v0.6.0 ✅ Production Ready (Bubbletea TUI)
- **FastAPI Backend: ✅ Production Ready (4 routers, 13 endpoints, SSE streaming)**
- **React Frontend: ✅ Phase 3 Complete (Dashboard, Command Palette, Server Search, Real-time)**
- **Docker Deployment: ✅ Production Ready (SSL/TLS, auto-renewal, health checks)**
- Vector Store: 6 collections, **341,264 total entries** (321K alerts, 18K ops msgs, 1,545 servers, 111 docs, 43 URLs)
- Infrastructure: 100% coverage (6 datacenters, 1,545 servers)
- Auto-Ingestion: ✅ Operational
- **Bulk Historical Sync: ✅ COMPLETE (321,316 alerts + 18,249 ops messages - full year)**
- Slack Integration: ✅ Operational with bulk historical data
- Confluence Integration: ✅ Auto-syncs daily (111 docs)
- Prometheus Monitoring: ✅ 5 regional instances
- Plugin Architecture: ✅ Phase 1 Complete (Integral plugin operational)
- **Web Stack: 11 frontend files (React/TS), 9 backend files (FastAPI)**

## Project Evolution

**Previous**: Integral SRE Assistant (v0.7.1) - Single-company implementation
**Current**: OpsMind (v1.0.0) - Multi-company platform with plugin architecture
**Branch**: `refactor/company-agnostic`

**Key Changes (2025-11-07)**:
- Renamed from `integral_sre` → `opsmind` package
- Server command: `integral-sre-server` → `opsmind-server`
- Plugin system introduced (Integral as first plugin)
- Added resource monitoring and memory leak fixes
- **Web frontend fully implemented** (React 19 + TypeScript + Vite)
- **FastAPI backend created** (REST API + SSE streaming)
- **Docker deployment ready** (docker-compose.web.yml + deploy.sh)
- **Production domain**: techopsmind.com with SSL/TLS

## Critical Gaps & Next Steps

### 1. SSH Tools (Priority: CRITICAL)
- Status: 4 tools implemented but non-functional
- Issue: Multi-hop authentication fails at backup hop
- Impact: Cannot automate remote command execution
- Workaround: Manual SSH required for server operations
- See: docs/status/SSH_STATUS.md, docs/TROUBLESHOOTING.md

### 2. Plugin Extraction (Priority: HIGH)
- Current: All code in `opsmind/` (Integral-specific)
- Target: Extract to `plugins/integral/` with company-agnostic core
- Impact: Required for true multi-company support
- See: README.md section on plugin architecture

### 3. Web Frontend Implementation (Priority: MEDIUM) - ✅ COMPLETED
- Status: ✅ Phase 3 complete (Dashboard, Command Palette, Server Search, SSE)
- Components: CommandPalette, ServerTable, ToolRunner, Dashboard, Alerts, ServerList
- Backend API: 13 endpoints across 4 routers (status, search, tools, events)
- Features: Real-time SSE updates, tool execution, semantic search, Cmd+K navigation
- See: DEPLOYMENT.md for deployment guide

### 4. Trading Operations Monitoring (Priority: HIGH)
- Status: NOT IMPLEMENTED (7 tools planned but not built)
- Missing: FIX sessions, OMS health, market data, position/risk monitoring
- Impact: No automated monitoring of core trading functionality
- Workaround: Manual checks via SSH or dashboard access

### 5. Dashboard Data Display (Priority: MEDIUM)
- Status: Go dashboard functional but showing incomplete data
- Issue: Not using GetMonitoredServices, missing some Prometheus metrics
- Enhancement opportunity: Improve data completeness
