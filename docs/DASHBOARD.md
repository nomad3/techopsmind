# Integral SRE Dashboard - Complete Guide

## Table of Contents
1. [Overview](#overview)
2. [Technology Stack](#technology-stack)
3. [Architecture](#architecture)
4. [Design & Wireframes](#design--wireframes)
5. [Implementation Guide](#implementation-guide)
6. [Development](#development)
7. [Deployment](#deployment)

---

## Overview

The **Integral SRE Dashboard** is a terminal-based, real-time monitoring interface that serves as the **master control plane** for Integral FX infrastructure operations. It provides a unified view of 800+ servers across 4 production regions, aggregating data from all 25 MCP tools (21 production-ready + 4 SSH tools in development).

### Goals

- **Standardize Operations**: Replace manual shift checks with automated monitoring
- **Unified Interface**: Single dashboard for all infrastructure visibility
- **Real-Time Insights**: 5-second refresh with AI-powered alert analysis
- **CLI-Native Experience**: Fast, responsive, feels like k9s/htop
- **Reduce Toil**: Cut daily shift checks from 30 minutes to 5 minutes

### Key Features

- 🌍 **Multi-Region View**: Real-time status for LDN, NYC, SG, TYO
- 🖥️ **1,545 Servers Indexed**: Complete infrastructure inventory with live status
- 🚨 **Intelligent Alerting**: Pattern detection with 85% noise filtering + OpsGenie integration
- ⚡ **Fast Refresh**: Sub-5 second updates via async data aggregation
- 🔧 **Interactive**: Drill-down, monitoring URLs, inventory search
- 📊 **Services Monitoring**: JBoss, Database, HAProxy, Messaging aggregates
- 🗄️ **Vector Store**: Semantic search across 1,588 entries (servers, URLs, docs)

---

## Technology Stack

### Decision: Go + Bubbletea with MCP Protocol

After evaluating Python (Rich/Textual), Go (Bubbletea), and Rust (ratatui), we chose **Go with Bubbletea** communicating directly with the MCP server via JSON-RPC over stdio.

### Why Go + MCP Direct?

✅ **CLI-Native Feel** - Matches k9s, lazydocker, dive (DevOps standard)
✅ **Single Binary** - No Python runtime required for end users
✅ **Fast** - Sub-second refresh, instant key response
✅ **Lightweight** - 20-50MB memory vs 150-200MB for Python
✅ **No HTTP Layer** - Direct stdio communication with MCP server
✅ **Simple Integration** - Reuses existing MCP JSON-RPC protocol

### Technology Comparison

| Aspect | Python + Rich | Go + Bubbletea (CHOSEN) | Rust + ratatui |
|--------|---------------|-------------------------|----------------|
| **Development Time** | 6 weeks | 6-8 weeks | 12+ weeks |
| **Performance** | Good (5s) | Excellent (1s) | Excellent (1s) |
| **Memory** | 150-200MB | 20-50MB ✅ | 10-30MB |
| **CLI Feel** | Good | Native ✅ | Native |
| **Integration** | Direct | stdio/JSON-RPC ✅ | stdio/JSON-RPC |
| **Distribution** | poetry install | Single binary ✅ | Single binary |
| **Learning Curve** | Easy | Moderate | Steep |

### Tech Stack Components

**Frontend** (Go):
- **Bubbletea** - TUI framework (Elm-inspired architecture)
- **Bubbles** - Pre-built UI components (tables, spinners)
- **Lipgloss** - Terminal styling library

**Backend** (Python):
- **MCP Server** - 25 tools (21 production + 4 SSH WIP) via JSON-RPC
- **Vector Store** - ChromaDB with 1,588 entries (servers, URLs, docs)
- **Prometheus** - Metrics collection
- **OpsGenie** - Incident management integration
- **SSH** - Remote command execution (WIP - host key verification issue)

**Communication**:
- **JSON-RPC 2.0** over stdio (standard MCP protocol)
- Go spawns Python MCP server as subprocess
- Bidirectional communication via stdin/stdout

---

## Architecture

### System Overview

```
┌─────────────────────────────────────────────────────┐
│  Go Dashboard (Bubbletea TUI)                       │
│  ├── Spawn MCP server as subprocess                 │
│  ├── Communicate via JSON-RPC (stdin/stdout)        │
│  ├── Native terminal rendering (60 FPS)             │
│  └── Single binary: integral-sre-dashboard          │
└────────────────────┬────────────────────────────────┘
                     │ JSON-RPC over stdio
                     │ (Request/Response)
┌────────────────────▼────────────────────────────────┐
│  Python MCP Server (subprocess)                     │
│  ├── 25 MCP tools (21 production + 4 SSH WIP)      │
│  ├── JSON-RPC protocol handler                      │
│  ├── Vector Store (1,588 entries - 5 collections)  │
│  │   • Server inventory (1,545 servers)             │
│  │   • Monitoring URLs (43 dashboards)              │
│  │   • Confluence docs (116 pages)                  │
│  │   • OpsGenie incidents (variable)                │
│  │   • Alert history (variable)                     │
│  ├── Prometheus queries                             │
│  ├── OpsGenie API integration                       │
│  └── Alert intelligence (AI)                        │
└─────────────────────────────────────────────────────┘
```

### Data Flow

```
User Keyboard Input
        ↓
Bubbletea Event Handler
        ↓
JSON-RPC Request → MCP Server
        ↓
Tool Execution (check_server_health, analyze_alerts, etc.)
        ↓
Prometheus/SSH/Database Query
        ↓
JSON-RPC Response ← MCP Server
        ↓
Bubbletea Model Update
        ↓
Terminal Render (View)
```

### MCP Protocol Example

**Request** (Go → Python):
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "check_server_health",
    "arguments": {
      "server": "ppfxidb1",
      "server_type": "database"
    }
  }
}
```

**Response** (Python → Go):
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\"cpu\": {\"usage_percent\": 45.2}, \"memory\": {\"used_percent\": 62.1}, \"status\": \"healthy\"}"
      }
    ]
  }
}
```

### Vector Store Integration (NEW - v0.6.0)

The MCP server now includes a **complete vector store** with semantic search capabilities that the dashboard can leverage:

**5 Collections Available**:

| Collection | Entries | Dashboard Use Case |
|------------|---------|-------------------|
| **server_inventory** | 1,545 | Auto-complete server names, show live status, filter by region/type |
| **monitoring_urls** | 43 | Quick links to Prometheus/Grafana per region, one-click dashboard access |
| **confluence_docs** | 116 | Context-sensitive help, troubleshooting guides, runbook search |
| **opsgenie_data** | Variable | Historical incident correlation, similar issue search |
| **alert_history** | Variable | Alert pattern analysis, noise detection |

**Dashboard Integration Opportunities**:

1. **Server Autocomplete**: Type "ppfxi" → suggests ppfximondb2, ppfxiapp4, etc. from inventory
2. **Smart Search**: Search "MySQL databases NY" → Shows actual servers with status
3. **Quick Links**: Region card → Click to open Prometheus/Grafana for that region
4. **Contextual Help**: Select server → Show relevant Confluence docs
5. **Similar Incidents**: View alert → Search OpsGenie for similar past incidents
6. **Server Details**: Hover over server → Show service, status, region from inventory

**MCP Tools for Dashboard**:
- `search_inventory(query, region, server_type)` - Server discovery
- `search_monitoring_urls_kb(query, region)` - Dashboard URLs
- `lookup_server_info(hostname)` - Complete server details (enhanced with inventory)
- `search_opsgenie(query)` - Historical incident search
- `search_knowledge(query)` - Confluence documentation

**Example Dashboard Flow**:
```
User clicks spfxiclob5 in critical servers list
  ↓
Dashboard calls: lookup_server_info("spfxiclob5")
  ↓
Returns: Service (CLOB), Status (RUNNING), Monitoring URLs, Related docs
  ↓
Dashboard shows popup with:
- Server details from inventory
- One-click links to Prometheus/Grafana
- Relevant troubleshooting guides
- Similar past incidents
```

---

## Design & Wireframes

### Dashboard Layout (160x50 terminal minimum)

```
╔══════════════════════════════════════════════════════════════════════════════════════════════╗
║ INTEGRAL FX SRE DASHBOARD                     2025-11-02 14:23:45 | Refresh: 5s | 🟢 98.2%  ║
╠══════════════════════════════════════════════════════════════════════════════════════════════╣
║ REGION OVERVIEW                                                                              ║
║ ┌─────────────┬─────────────┬─────────────┬─────────────┬──────────────────────────────┐   ║
║ │ 🇬🇧 LDN      │ 🇺🇸 NYC      │ 🇸🇬 SG       │ 🇯🇵 TYO      │ GLOBAL                       │   ║
║ │ 🟢 HEALTHY  │ 🟢 HEALTHY  │ 🟡 WARNING  │ 🟢 HEALTHY  │ Servers: 812                 │   ║
║ │ 245/248     │ 198/200     │ 183/187     │ 186/189     │ Alerts: 3🔴 9🟡              │   ║
║ │ 0🔴 2🟡     │ 0🔴 1🟡     │ 1🔴 5🟡     │ 0🔴 1🟡     │ Services: 156/160 UP         │   ║
║ │ CPU: 45%    │ CPU: 52%    │ CPU: 68%    │ CPU: 41%    │ Trade: 1.2M/min              │   ║
║ └─────────────┴─────────────┴─────────────┴─────────────┴──────────────────────────────┘   ║
╠══════════════════════════════════════════════════════════════════════════════════════════════╣
║ CRITICAL INFRASTRUCTURE (Top 15)                               [i] Full List  [s] Services  ║
║ ┌─────────┬────────┬────────┬─────────┬──────────┬──────────┬──────┬─────────────────────┐ ║
║ │ HOST    │ REGION │ TYPE   │ STATUS  │ CPU      │ MEMORY   │ DISK │ ISSUES              │ ║
║ ├─────────┼────────┼────────┼─────────┼──────────┼──────────┼──────┼─────────────────────┤ ║
║ │ spfxi.. │ SG     │ CLOB   │ 🔴 CRIT │ 89% ▓▓▓▓ │ 87% ▓▓▓▓ │ 78%  │ High CPU, Memory... │ ║
║ │ spfxi.. │ SG     │ DB     │ 🟡 WARN │ 71% ▓▓▓░ │ 81% ▓▓▓▓ │ 45%  │ Replication lag:12s │ ║
║ │ ppfxi.. │ LDN    │ APP    │ 🟡 WARN │ 68% ▓▓▓░ │ 74% ▓▓▓░ │ 32%  │ JVM heap: 85%       │ ║
║ │ npfxi.. │ NYC    │ ADAP   │ 🟡 WARN │ 58% ▓▓░░ │ 69% ▓▓▓░ │ 28%  │ Conn pool: 98%      │ ║
║ │ ppfxi.. │ LDN    │ DB     │ 🟢 OK   │ 52% ▓▓░░ │ 65% ▓▓▓░ │ 42%  │ -                   │ ║
║ └─────────┴────────┴────────┴─────────┴──────────┴──────────┴──────┴─────────────────────┘ ║
╠══════════════════════════════════════════════════════════════════════════════════════════════╣
║ REAL-TIME ALERTS (Last 10 minutes)                                        [a] All Alerts    ║
║ ┌──────────┬────────┬──────────────┬────────────────────────────────────────────────────┐   ║
║ │ TIME     │ SEV    │ SERVICE      │ DESCRIPTION                                        │   ║
║ ├──────────┼────────┼──────────────┼────────────────────────────────────────────────────┤   ║
║ │ 14:23:12 │ 🔴 CRIT│ spfxiclob5   │ CLB-XX-029: High CPU 89% (threshold: 75%)         │   ║
║ │ 14:21:45 │ 🟡 WARN│ spfxidb3     │ DB Replication lag: 12s (threshold: 5s)           │   ║
║ │ 14:20:33 │ 🟡 WARN│ ppfxiapp7    │ JVM heap 85%, Full GC: 2/hour                     │   ║
║ └──────────┴────────┴──────────────┴────────────────────────────────────────────────────┘   ║
╠══════════════════════════════════════════════════════════════════════════════════════════════╣
║ [q] Quit │ [r] Refresh │ [p] Pause │ [↑↓] Navigate │ [Enter] Details │ [/] Search          ║
╚══════════════════════════════════════════════════════════════════════════════════════════════╝
```

### UI Components

1. **Header Bar** - Dashboard title, timestamp, health status, refresh rate
2. **Region Overview** - 4 regional cards + global stats
3. **Infrastructure Table** - Top 15 unhealthy servers with metrics
4. **Alerts Panel** - Recent alerts with pattern detection
5. **Navigation Bar** - Keyboard shortcuts

### Color Scheme

- **Status**: 🟢 Green (OK) | 🟡 Yellow (Warning) | 🔴 Red (Critical)
- **Progress Bars**: `▓▓▓▓` (0-25% ▓░░░, 25-50% ▓▓░░, 50-75% ▓▓▓░, 75-100% ▓▓▓▓)
- **Severity Icons**: 🔴 Critical, 🟡 Warning, 🟢 Info

---

## Implementation Guide

### Prerequisites

**Go Environment**:
```bash
# Install Go 1.21+
brew install go  # macOS
# or
sudo apt install golang-go  # Ubuntu
```

**Python Environment** (already set up):
```bash
# Existing MCP server
poetry install
```

### Project Structure

```
dashboard/
├── go.mod
├── go.sum
├── main.go                 # Entry point
├── mcp/
│   ├── client.go          # MCP JSON-RPC client
│   ├── protocol.go        # Protocol types
│   └── tools.go           # Tool wrappers (25 tools: 21 production + 4 SSH)
├── ui/
│   ├── dashboard.go       # Bubbletea app
│   ├── components.go      # UI components
│   └── styles.go          # Styling
└── models/
    └── data.go            # Data structures
```

### Step 1: Initialize Go Project

```bash
mkdir dashboard
cd dashboard

# Initialize module
go mod init integral-sre-dashboard

# Install dependencies
go get github.com/charmbracelet/bubbletea@latest
go get github.com/charmbracelet/bubbles/table@latest
go get github.com/charmbracelet/bubbles/spinner@latest
go get github.com/charmbracelet/lipgloss@latest
```

### Step 2: Implement MCP Client

**File**: `mcp/client.go`

Key responsibilities:
- Spawn Python MCP server as subprocess
- Manage stdio communication (stdin/stdout)
- Send JSON-RPC requests
- Receive and route responses
- Handle process lifecycle

**Core Functions**:
```go
// NewClient spawns MCP server and connects
func NewClient() (*Client, error)

// CallTool invokes an MCP tool
func (c *Client) CallTool(name string, args map[string]interface{}) (*ToolCallResult, error)

// Close terminates MCP server
func (c *Client) Close() error
```

### Step 3: Create Tool Wrappers

**File**: `mcp/tools.go`

Typed wrappers for all 19 MCP tools:
```go
type ToolsClient struct {
    client *Client
}

// Infrastructure Monitoring
func (tc *ToolsClient) CheckServerHealth(server, serverType string) (*ServerHealth, error)
func (tc *ToolsClient) CheckJBossHealth(server string) (*JBossHealth, error)
func (tc *ToolsClient) CheckDatabaseHealth(server string, isMaster bool) (*DatabaseHealth, error)

// Alert Intelligence
func (tc *ToolsClient) AnalyzeAlerts(region string, limit int) (*AlertsResult, error)
func (tc *ToolsClient) QueryAlertContext(errorCode string) (*AlertContext, error)

// SSH Remote Access
func (tc *ToolsClient) TestSSHConnection(targetHost string) (bool, error)
func (tc *ToolsClient) ExecuteRemoteCommand(targetHost, command string) (*CommandResult, error)

// Infrastructure Knowledge
func (tc *ToolsClient) LookupServerInfo(hostname string) (*ServerInfo, error)
func (tc *ToolsClient) GetAffectedServers(serviceName string) (*AffectedServers, error)

// ... etc for all 19 tools
```

### Step 4: Build Bubbletea Dashboard

**File**: `ui/dashboard.go`

**The Elm Architecture** (Bubbletea pattern):
```go
type model struct {
    mcpClient   *mcp.Client
    toolsClient *mcp.ToolsClient
    data        *DashboardData
    serverTable table.Model
    // ... other state
}

// Init: Initialize model and start first commands
func (m model) Init() tea.Cmd

// Update: Handle messages (keyboard, data updates)
func (m model) Update(msg tea.Msg) (tea.Model, tea.Cmd)

// View: Render current state to terminal
func (m model) View() string
```

**Message Types**:
```go
type tickMsg time.Time              // Periodic refresh
type dataLoadedMsg *DashboardData   // Data fetched
type errMsg error                   // Error occurred
type tea.KeyMsg                     // Keyboard input
```

### Step 5: Implement Data Aggregation

**Async Data Fetching**:
```go
func fetchData(tc *mcp.ToolsClient) tea.Cmd {
    return func() tea.Msg {
        // Fetch in parallel using goroutines
        var wg sync.WaitGroup
        data := &DashboardData{}

        // Fetch servers
        wg.Add(1)
        go func() {
            defer wg.Done()
            for _, hostname := range criticalServers {
                health, _ := tc.CheckServerHealth(hostname, "database")
                data.Servers = append(data.Servers, health)
            }
        }()

        // Fetch alerts
        wg.Add(1)
        go func() {
            defer wg.Done()
            alerts, _ := tc.AnalyzeAlerts("", 10)
            data.Alerts = alerts
        }()

        wg.Wait()
        return dataLoadedMsg(data)
    }
}
```

### Step 6: Build and Run

```bash
# Development
go run .

# Build binary
go build -o integral-sre-dashboard

# Install
sudo cp integral-sre-dashboard /usr/local/bin/

# Run (spawns MCP server automatically)
integral-sre-dashboard
```

---

## Development

### Development Workflow

```bash
# Terminal 1: Run dashboard
cd dashboard
go run .

# Terminal 2: Test MCP server directly
cd ../mcp-server
poetry run integral-sre-server
# Then send JSON-RPC requests via stdin
```

### Debugging

**Enable MCP Server Logs**:
```bash
# Redirect MCP server stderr to file
# Modify client.go:
cmd.Stderr = os.Create("mcp-server.log")
```

**Go Debugging**:
```bash
# Install delve
go install github.com/go-delve/delve/cmd/dlv@latest

# Debug
dlv debug .
```

### Testing

**Unit Tests** (MCP client):
```go
// mcp/client_test.go
func TestCallTool(t *testing.T) {
    client, err := NewClient()
    require.NoError(t, err)
    defer client.Close()

    result, err := client.CallTool("check_server_health", map[string]interface{}{
        "server": "ppfxidb1",
        "server_type": "database",
    })

    assert.NoError(t, err)
    assert.NotNil(t, result)
}
```

**Integration Tests**:
```bash
# Test with real MCP server
go test -v ./...
```

### Performance Optimization

**Strategies**:
1. **Parallel Data Fetching** - Use goroutines for independent calls
2. **Response Caching** - Cache server info (5-10s TTL)
3. **Batch Requests** - Group similar queries
4. **Connection Pooling** - Reuse MCP server process
5. **Lazy Loading** - Fetch only visible data

**Targets**:
- Initial load: < 2 seconds
- Refresh cycle: < 5 seconds (800 servers)
- Key response: < 20ms
- Memory: < 50MB

---

## Deployment

### Build for Production

```bash
# Build for current platform
go build -ldflags="-s -w" -o integral-sre-dashboard

# Cross-compile for Linux
GOOS=linux GOARCH=amd64 go build -o integral-sre-dashboard-linux

# Create release tarball
tar czf integral-sre-dashboard-v1.0.0.tar.gz integral-sre-dashboard README.md
```

### Installation

**System-wide Installation**:
```bash
# Copy binary
sudo cp integral-sre-dashboard /usr/local/bin/

# Make executable
sudo chmod +x /usr/local/bin/integral-sre-dashboard

# Verify
integral-sre-dashboard --version
```

**User Installation**:
```bash
# Copy to user bin
cp integral-sre-dashboard ~/.local/bin/

# Add to PATH if needed
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
```

### Running in Production

**Direct Execution**:
```bash
# Run dashboard
integral-sre-dashboard
```

**In tmux** (recommended):
```bash
# Create persistent session
tmux new -s dashboard

# Run dashboard
integral-sre-dashboard

# Detach: Ctrl+B, D
# Reattach: tmux attach -t dashboard
```

**As Systemd Service** (optional):
```ini
[Unit]
Description=Integral SRE Dashboard
After=network.target

[Service]
Type=simple
User=sre
WorkingDirectory=/opt/integral-sre
ExecStart=/usr/local/bin/integral-sre-dashboard
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### Configuration

**MCP Server Path**:
```bash
# Set in environment
export INTEGRAL_MCP_SERVER_PATH="/opt/integral-sre/mcp-server"

# Or pass as flag
integral-sre-dashboard --mcp-server-path /opt/integral-sre/mcp-server
```

**Refresh Rate**:
```bash
# Default: 5 seconds
integral-sre-dashboard --refresh 3

# Pause auto-refresh (press 'p' in UI)
```

---

## Timeline & Roadmap

### Phase 1: Core Infrastructure (Weeks 1-2)
- ✅ MCP JSON-RPC client (stdio communication)
- ✅ Protocol types and tool wrappers
- ✅ Basic Bubbletea skeleton
- ✅ Test with 5 sample tools

### Phase 2: Dashboard UI (Weeks 3-4)
- ⏳ Region overview panel
- ⏳ Infrastructure table with sorting
- ⏳ Alerts panel with real-time updates
- ⏳ Keyboard navigation

### Phase 3: Interactive Features (Weeks 5-6)
- ⏳ Server drill-down (details modal)
- ⏳ SSH command execution
- ⏳ Log tailing view
- ⏳ Search and filtering

### Phase 4: Polish & Deploy (Week 7-8)
- ⏳ Performance optimization
- ⏳ Error handling and recovery
- ⏳ User documentation
- ⏳ Production deployment

**Total: 8 weeks to production**

---

## Appendix

### MCP Tools Reference

Complete list of 25 tools available (21 production + 4 SSH WIP):

**Infrastructure Monitoring (5)** - ✅ Production:
- `check_server_health` - CPU, memory, disk, IOPS
- `check_jboss_health` - JVM heap, GC, threads, connections
- `check_database_health` - Replication, queries, InnoDB
- `check_haproxy_health` - Backends, sessions, response times
- `check_messaging_health` - MQ queues, RabbitMQ alarms

**SSH Remote Access (4)** - ⚠️ WIP (host key verification issue):
- `test_ssh_connection` - Validate connectivity
- `execute_remote_command` - Run shell commands
- `tail_remote_log` - Retrieve log files
- `execute_on_inventory` - Bulk operations on inventory search results

**Alert Intelligence (4)** - ✅ Production:
- `analyze_alerts` - AI pattern analysis
- `query_alert_context` - Error family lookup
- `triage_service` - Multi-source triage (enhanced with inventory + docs)
- `ingest_slack_alerts` - Fetch from Slack

**Infrastructure Knowledge (3)** - ✅ Production:
- `lookup_server_info` - Parse hostname (enhanced with inventory + monitoring URLs + docs)
- `find_operations_scripts` - Search SVN scripts
- `get_affected_servers` - Service blast radius (enhanced with inventory + monitoring URLs + docs)

**Knowledge & Operations (4)** - ✅ Production:
- `search_knowledge` - RAG semantic search (116 Confluence docs)
- `get_runbook` - Fetch runbooks
- `get_incident_history` - Query incidents
- `shift_check` - Generate checklist (enhanced with real server counts + monitoring URLs)

**Monitoring URLs (3)** - ✅ Production:
- `get_monitoring_urls` - Get dashboard URLs by region
- `ingest_monitoring_urls` - Sync URLs to vector store
- `search_monitoring_urls_kb` - Semantic search for dashboards

**OpsGenie Integration (2)** - ✅ Production:
- `ingest_opsgenie_data` - Sync alerts/incidents to vector store
- `search_opsgenie` - Semantic search historical incidents

**Total**: 25 tools (21 production-ready + 4 SSH in development)

### Resources

**Go + Bubbletea**:
- Bubbletea Tutorial: https://github.com/charmbracelet/bubbletea/tree/master/tutorials
- k9s Source Code: https://github.com/derailed/k9s (production reference)
- Bubbles Components: https://github.com/charmbracelet/bubbles

**MCP Protocol**:
- Model Context Protocol: https://modelcontextprotocol.io
- JSON-RPC 2.0: https://www.jsonrpc.org/specification

**Tools**:
- Go Docs: https://go.dev/doc/
- Lipgloss Styling: https://github.com/charmbracelet/lipgloss

---

## Current Status (2025-11-03)

**Dashboard**: ✅ Scaffolded - Basic structure implemented
**Implementation Status**: Initial v0.1.0 - Builds successfully
**MCP Server**: v0.6.0 - Production ready with enhancements
**Tools**: 25 total (21 production + 4 SSH WIP)
**Vector Store**: 5 collections with 1,588 entries operational
**Last Updated**: 2025-11-03

### Implementation Progress

**✅ Complete** (v0.1.0):
- [x] Go project initialized (`dashboard/`)
- [x] MCP JSON-RPC client (`mcp/client.go`)
- [x] Protocol types (`mcp/protocol.go`)
- [x] Bubbletea UI skeleton (`ui/dashboard.go`)
- [x] Terminal styling (`ui/styles.go`)
- [x] Entry point (`main.go`)
- [x] Dependencies installed (Bubbletea, Bubbles, Lipgloss)
- [x] Builds successfully

**🚧 Next Steps**:
- [ ] Implement real MCP tool calls (replace mock data)
- [ ] Server inventory integration (1,545 servers)
- [ ] Monitoring URL quick links (43 URLs)
- [ ] Vector store search integration
- [ ] Interactive navigation
- [ ] Alert fetching from MCP
- [ ] Region drill-down views

### Recent MCP Server Enhancements (v0.6.0)

**New Capabilities**:
- ✅ **Server Inventory**: 1,545 servers indexed from CSV (6 regional files)
- ✅ **Monitoring URLs**: 43 dashboard URLs indexed (Prometheus, Grafana, Kong, etc.)
- ✅ **OpsGenie Integration**: Alert/incident ingestion and semantic search
- ✅ **Tool Enhancements**: 4 tools enhanced with vector store integration
  - `lookup_server_info`: Now includes actual inventory data + monitoring URLs + docs
  - `get_affected_servers`: Combines SVN + inventory + monitoring URLs + docs
  - `shift_check`: Real server counts + monitoring URLs + critical server examples
  - `triage_service`: Inventory + monitoring URLs + Confluence docs

**Vector Store Collections**:
1. `server_inventory` - 1,545 servers (NY: 521, LD4: 295, TY3: 183, SG: 212, UAT: 316, DR: 57)
2. `monitoring_urls` - 43 URLs (6 regions + operations tools)
3. `confluence_docs` - 116 documentation pages
4. `opsgenie_data` - Variable alerts/incidents
5. `alert_history` - Variable historical alerts

**SSH Status**:
- ⚠️ 4 SSH tools implemented but not functional (host key verification issue on gateway)
- Gateway connection works, backup hop has stale host key
- Workaround: Use Prometheus-based monitoring (no SSH needed)

**Production Readiness**: 21/25 tools (84%) fully functional for operations

---

**Dashboard Version**: 1.0 (Design)
**MCP Server Version**: 0.6.0 (Production)
