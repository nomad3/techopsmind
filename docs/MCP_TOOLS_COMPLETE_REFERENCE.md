# MCP Tools - Complete Reference

**Total Tools**: 30
**Status**: All Production Ready
**Vector Store**: 5,480 entries powering intelligent responses
**Last Updated**: 2025-11-04

---

## 📋 Table of Contents

1. [Alert Intelligence (4 tools)](#alert-intelligence)
2. [Incident Triage (1 tool)](#incident-triage)
3. [Infrastructure Monitoring (5 tools)](#infrastructure-monitoring)
4. [SSH Operations (4 tools - WIP)](#ssh-operations)
5. [Knowledge & Documentation (3 tools)](#knowledge--documentation)
6. [Server Discovery (3 tools)](#server-discovery)
7. [Monitoring URLs (2 tools)](#monitoring-urls)
8. [OpsGenie Integration (2 tools)](#opsgenie-integration)
9. [Operations Scripts (3 tools)](#operations-scripts)
10. [Ops Channel Intelligence (2 tools - NEW)](#ops-channel-intelligence)
11. [Auto-Ingestion (1 tool - NEW)](#auto-ingestion)

---

## Alert Intelligence

### 1. `analyze_alerts`
**Purpose**: AI-powered alert analysis with pattern detection

**What it does**:
- Analyzes recent alerts from #critical-alerts-review
- 85% confidence noise detection
- Pattern identification
- Historical context from 1,000 alerts in vector store
- Correlates with 8 known error families

**Vector Store Usage**:
- ✅ slack_messages (1,000 alerts)
- ✅ alert_context.yaml patterns

**Example**:
```
"Analyze alerts from last 12 hours"
"Show me Singapore alerts"
```

**Output**: Alert summary + patterns + recommendations + historical similar alerts

---

### 2. `query_alert_context`
**Purpose**: Query known alert patterns and get triage recommendations

**What it does**:
- Looks up alert codes in alert_context.yaml
- Provides baseline thresholds
- Triage recommendations
- Family/region insights

**Vector Store Usage**:
- ✅ Static alert context database

**Example**:
```
Query for: FCC-XX-008
→ Returns baseline (10-30/10min normal), tuning ideas, patterns
```

---

### 3. `ingest_slack_alerts`
**Purpose**: Manually refresh alert data from Slack

**What it does**:
- Fetches messages from #critical-alerts-review
- Parses alerts
- Stores in vector store

**Vector Store Usage**:
- ✅ Writes to slack_messages collection

**Note**: Now automated via `run_hourly_ingestion`

---

### 4. `get_incident_history`
**Purpose**: Search historical incidents

**What it does**:
- Searches OpsGenie incidents
- Filters by severity, date range
- Returns incident timeline

**Vector Store Usage**:
- ✅ opsgenie_data collection (when populated)

---

## Incident Triage

### 5. `triage_service`
**Purpose**: Comprehensive incident triage with full knowledge base

**What it does**:
- Server inventory lookup
- Historical incidents from ops messages (**NEW**)
- Restart history (**NEW**)
- Related alerts
- Confluence documentation
- Monitoring dashboard links
- AI-powered recommendations

**Vector Store Usage**:
- ✅ server_inventory (1,545 servers)
- ✅ slack_messages (1,000 alerts)
- ✅ ops_channel_messages (2,776 messages) **NEW**
- ✅ confluence_docs (116 pages)
- ✅ monitoring_urls (43 URLs)

**Example**:
```
"Triage lpmongo004"
→ Shows: 43 restarts, 15 historical incidents, related docs, recommendations
```

**Enhancement**: Now includes 6 months of operational history!

---

## Infrastructure Monitoring

### 6. `check_server_health`
**Purpose**: Comprehensive server health check

**What it does**:
- Prometheus metrics (CPU, memory, disk, IOPS)
- Threshold-based alerting
- Historical restart count (**NEW**)
- Incident mentions (**NEW**)
- Stability warnings (**NEW**)

**Vector Store Usage**:
- ✅ ops_channel_messages for history **NEW**

**Example**:
```
"Check health of ppfximondb2"
→ Shows: Current metrics + "Restarted 21 times in 6 months (HIGH risk)"
```

---

### 7. `check_database_health`
**Purpose**: Database-specific monitoring

**What it does**:
- Replication lag checks
- Connection pool monitoring
- Disk I/O for database partitions
- CPU/Memory thresholds

**Vector Store Usage**:
- Currently: Prometheus only
- **Can enhance**: Add database incident history

---

### 8. `check_jboss_health`
**Purpose**: JBoss/JVM application monitoring

**What it does**:
- Heap memory usage
- Garbage collection frequency
- Thread pool utilization
- Full GC warnings

**Vector Store Usage**:
- Currently: Prometheus only
- **Can enhance**: Add heap restart history (39 incidents identified)

---

### 9. `check_haproxy_health`
**Purpose**: Load balancer health monitoring

**What it does**:
- Backend status
- Session utilization
- Request rate monitoring
- Backend failures

**Vector Store Usage**:
- Currently: Prometheus only
- **Can enhance**: Add HAProxy incident history (55 incidents)

---

### 10. `check_messaging_health`
**Purpose**: RabbitMQ/messaging infrastructure monitoring

**What it does**:
- Queue depths
- Consumer status
- Message rates
- Connection monitoring

**Vector Store Usage**:
- Currently: Prometheus only

---

## SSH Operations

### 11. `test_ssh_connection`
**Purpose**: Test SSH connectivity to servers

**Status**: ⚠️ WIP - Authentication issues
**What it does**: Multi-hop SSH through gateway → backup → target

---

### 12. `execute_remote_command`
**Purpose**: Run commands on remote servers

**Status**: ⚠️ WIP - Authentication issues
**What it does**: Execute commands via SSH multi-hop

---

### 13. `tail_remote_log`
**Purpose**: Tail log files on remote servers

**Status**: ⚠️ WIP - Authentication issues
**What it does**: Real-time log tailing via SSH

---

### 14. `execute_on_inventory`
**Purpose**: Execute commands across multiple servers from inventory

**Status**: ⚠️ WIP - Authentication issues
**What it does**: Search inventory + execute on matches

---

## Knowledge & Documentation

### 15. `search_knowledge`
**Purpose**: Semantic search across Confluence documentation

**What it does**:
- Searches 116 Confluence pages
- Semantic similarity matching
- Returns relevant procedures/runbooks

**Vector Store Usage**:
- ✅ confluence_docs (116 pages, auto-synced daily)

**Example**:
```
"How to handle database replication lag"
→ Returns relevant Confluence pages
```

---

### 16. `get_runbook`
**Purpose**: Get runbook for specific service

**What it does**:
- Searches runbook documentation
- Service-specific procedures
- Troubleshooting steps

**Vector Store Usage**:
- ✅ confluence_docs
- **Can enhance**: Add ops message resolutions

---

### 17. `shift_check`
**Purpose**: Guided shift start/end procedures

**What it does**:
- Shift checklist (start/end)
- Monitoring dashboard links
- Sample critical servers
- Time-based risk assessment (**NEW**)
- Recent shift handoffs (**NEW**)
- Friday/peak hour warnings (**NEW**)

**Vector Store Usage**:
- ✅ server_inventory
- ✅ monitoring_urls
- ✅ confluence_docs
- ✅ ops_channel_messages **NEW**

**Example**:
```
"Start shift check"
→ Shows: Checklist + "HIGH RISK: Friday at 21:00 GMT (peak incident time)"
```

---

## Server Discovery

### 18. `lookup_server_info`
**Purpose**: Complete server profile with operational history

**What it does**:
- Hostname parsing (ppfxidb1 → Production Primary FX Integral Database 1 London)
- Inventory lookup
- Monitoring dashboard links
- Confluence docs
- **Operational statistics** (**NEW**):
  - Restart count
  - Incident mentions
  - Risk level
  - Last discussed date
  - Recent activity

**Vector Store Usage**:
- ✅ server_inventory
- ✅ monitoring_urls
- ✅ confluence_docs
- ✅ ops_channel_messages **NEW**

**Example**:
```
"Lookup lpmongo004"
→ Shows: Server info + "CRITICAL RISK: 43 restarts, last discussed 2 days ago"
```

---

### 19. `get_affected_servers`
**Purpose**: Find all servers running a specific service

**What it does**:
- Searches inventory by service name
- Lists all affected servers
- Groups by region
- Provides monitoring links

**Vector Store Usage**:
- ✅ server_inventory (1,545 servers)
- ✅ monitoring_urls

**Example**:
```
"Get all servers running JBoss"
→ Returns: 88 application servers across regions
```

---

### 20. `find_operations_scripts`
**Purpose**: Find SVN/Git operational scripts

**What it does**:
- Searches 65+ script categories
- Filters by error code, system type
- Returns relevant automation scripts

**Vector Store Usage**:
- ✅ operations_scripts collection (when synced)

---

## Monitoring URLs

### 21. `get_monitoring_urls`
**Purpose**: Get monitoring dashboard URLs for a region

**What it does**:
- Returns Prometheus, Grafana, Consul, Kong URLs
- Region-specific dashboards
- 43 URLs across all regions

**Vector Store Usage**:
- ✅ monitoring_urls (43 entries)

**Example**:
```
"Get monitoring URLs for London"
→ Returns: Prometheus, Grafana, Kong, Consul links for LD4
```

---

### 22. `search_monitoring_urls_kb`
**Purpose**: Semantic search for monitoring URLs

**What it does**:
- Search by service, region, category
- Returns relevant dashboard links

**Vector Store Usage**:
- ✅ monitoring_urls

---

### 23. `ingest_monitoring_urls`
**Purpose**: Sync monitoring URLs into vector store

**What it does**:
- Fetches from data.integral.com
- Indexes 43 dashboard URLs
- Categories by service/region

**Note**: One-time setup, already populated

---

## OpsGenie Integration

### 24. `ingest_opsgenie_data`
**Purpose**: Sync OpsGenie incidents to vector store

**What it does**:
- Fetches alerts and incidents
- Stores in opsgenie_data collection
- Enables historical search

**Vector Store Usage**:
- ✅ Writes to opsgenie_data

---

### 25. `search_opsgenie`
**Purpose**: Search OpsGenie incident history

**What it does**:
- Semantic search across incidents
- Filter by severity, date
- Returns similar past incidents

**Vector Store Usage**:
- ✅ opsgenie_data collection

---

## Operations Scripts

### 26. `sync_operations_scripts`
**Purpose**: Index operations scripts from SVN/Git

**What it does**:
- Scans /integral/ops/scripts
- Parses script metadata
- Indexes in vector store

**Vector Store Usage**:
- ✅ Writes to operations_scripts

---

### 27. `search_scripts`
**Purpose**: Search indexed operations scripts

**What it does**:
- Semantic search across scripts
- Filter by category, language
- Returns relevant automation

**Vector Store Usage**:
- ✅ operations_scripts collection

**Example**:
```
"Find database backup scripts"
→ Returns scripts with descriptions, paths, categories
```

---

## Ops Channel Intelligence

### 28. `search_ops_messages` (**NEW** - 2025-11-04)
**Purpose**: Search operational history from #apps-ops2

**What it does**:
- Searches 2,776 operational messages
- Filter by type (incident, deployment, handoff, etc.)
- Returns similar past incidents
- Shows who handled it and how

**Vector Store Usage**:
- ✅ ops_channel_messages (2,776 entries)

**Example**:
```
"Find past incidents about backup failures"
→ Returns: 86 backup-related incidents with resolutions
```

**Impact**: Learn from 6 months of team operational experience!

---

### 29. `get_ops_insights` (**NEW** - 2025-11-04)
**Purpose**: AI-powered operational pattern analysis

**What it does**:
- Analyzes 697 incidents
- Identifies 9 recurring issues
- Peak time/day analysis
- Top contributors
- Recommendations

**Vector Store Usage**:
- ✅ ops_channel_messages (full analysis)

**Example**:
```
"Show me operational insights"
→ Returns: Backup is #1 issue (31%), Friday is busiest (28%), etc.
```

---

## Auto-Ingestion

### 30. `run_hourly_ingestion` (**NEW** - 2025-11-04)
**Purpose**: Trigger data refresh for all sources

**What it does**:
- Ingests last 2 hours of critical alerts
- Ingests last 2 days of ops messages
- Optionally syncs Confluence docs
- Updates vector store

**Automatic**: Runs every hour when MCP server is running (ENABLE_HOURLY_INGESTION=true)

**Vector Store Usage**:
- ✅ Updates slack_messages
- ✅ Updates ops_channel_messages
- ✅ Updates confluence_docs (if requested)

**Example**:
```
"Run hourly Slack ingestion"
→ Fetches new messages, updates vector store
```

**Built-in**: No cron needed! Runs automatically in MCP server background.

---

## 🎯 Tool Categories Summary

| Category | Tools | Status | Uses Vector Store |
|----------|-------|--------|-------------------|
| **Alert Intelligence** | 4 | ✅ Production | Yes (1,000 alerts) |
| **Incident Triage** | 1 | ✅ **Enhanced** | Yes (all 5,480 entries) |
| **Infrastructure Monitoring** | 5 | ✅ **3 Enhanced** | Yes (ops history) |
| **SSH Operations** | 4 | ⚠️ WIP | No |
| **Knowledge & Docs** | 3 | ✅ **1 Enhanced** | Yes (116 docs) |
| **Server Discovery** | 3 | ✅ **1 Enhanced** | Yes (1,545 servers) |
| **Monitoring URLs** | 2 | ✅ Production | Yes (43 URLs) |
| **OpsGenie** | 2 | ✅ Production | Yes (when synced) |
| **Operations Scripts** | 3 | ✅ Production | Yes (when synced) |
| **Ops Intelligence** | 2 | ✅ **NEW Today** | Yes (2,776 messages) |
| **Auto-Ingestion** | 1 | ✅ **NEW Today** | Updates all |

**Total**: 30 tools, 26 production-ready, 4 WIP (SSH)

---

## 🆕 Tools Enhanced Today (2025-11-04)

### Major Enhancements

**1. triage_service** - Now includes:
- ✅ Historical incidents from ops channel
- ✅ Restart history
- ✅ Team discussion context
- ✅ Resolution patterns

**2. check_server_health** - Now includes:
- ✅ Restart frequency count
- ✅ Incident mention count
- ✅ Most recent operational activity
- ✅ Stability warnings

**3. lookup_server_info** - Now includes:
- ✅ Operational statistics (6 months)
- ✅ Restart events
- ✅ Incident/deployment mentions
- ✅ Risk level (LOW/MEDIUM/HIGH/CRITICAL)
- ✅ Recent activity

**4. shift_check** - Now includes:
- ✅ Time-based risk assessment
- ✅ Peak hour warnings (21:00 GMT = HIGH)
- ✅ Day-of-week patterns (Friday = 28% of incidents)
- ✅ Recent shift handoff notes

### New Tools Created

**5. search_ops_messages**
- Search 2,776 operational messages
- Find similar past incidents
- Learn from team experience

**6. get_ops_insights**
- Pattern analysis
- Recurring issues
- Team workload
- Recommendations

**7. run_hourly_ingestion**
- Auto-updates all data
- Runs in MCP server background
- No cron needed

---

## 📊 Vector Store Integration

### Data Sources Powering Tools

| Collection | Entries | Used By Tools |
|------------|---------|---------------|
| **server_inventory** | 1,545 | 8 tools |
| **slack_messages** | 1,000 | 3 tools |
| **ops_channel_messages** | 2,776 | 4 tools |
| **confluence_docs** | 116 | 4 tools |
| **monitoring_urls** | 43 | 4 tools |
| **opsgenie_data** | Variable | 2 tools |
| **operations_scripts** | Variable | 3 tools |

**Total**: 5,480+ entries across 6 active collections

---

## 🚀 Usage Examples

### Scenario 1: Server Having Issues

```
User: "lpmongo004 is slow, what's wrong?"

AI uses:
1. lookup_server_info → "CRITICAL: 43 restarts in 6 months"
2. search_ops_messages → "15 historical incidents found"
3. triage_service → "Stability issue, review needed"
4. search_knowledge → "MongoDB troubleshooting docs"

Result: Complete picture with historical context!
```

### Scenario 2: Starting Shift

```
User: "Start my shift"

AI uses:
1. shift_check → Shows checklist
2. Adds: "HIGH RISK: Friday at 21:00 GMT (peak time)"
3. Shows recent shift handoffs
4. Links to monitoring dashboards

Result: Data-driven shift priorities!
```

### Scenario 3: Alert Storm

```
User: "Lots of FCC-XX-008 alerts, is this normal?"

AI uses:
1. analyze_alerts → Detects pattern
2. query_alert_context → "10-30/10min is normal baseline"
3. search_ops_messages → "755 historical occurrences"
4. Verdict: "NOISE - 75% of all alerts, consider threshold adjustment"

Result: Smart noise detection!
```

---

## 💡 Best Practices

### When to Use Which Tool

**For Server Issues**:
1. `check_server_health` - Current metrics + history
2. `lookup_server_info` - Complete profile
3. `triage_service` - Full incident analysis
4. `search_ops_messages` - Learn from past

**For Alerts**:
1. `analyze_alerts` - Pattern detection
2. `query_alert_context` - Known patterns
3. `search_ops_messages` - How team handled before

**For Shift Operations**:
1. `shift_check` - Start/end procedures
2. `get_ops_insights` - Current trends
3. `search_ops_messages` - Recent handoffs

**For Documentation**:
1. `search_knowledge` - Confluence docs
2. `get_runbook` - Specific service procedures
3. `search_ops_messages` - Tribal knowledge

---

## 🔄 Automatic Background Operations

**When MCP Server Runs** (`poetry run integral-sre-server`):

✅ **Hourly (every 60 minutes)**:
- Ingest new Slack alerts (last 2 hours)
- Ingest new ops messages (last 2 days)
- Update vector store

✅ **Daily (2:00 AM)**:
- Sync Confluence documentation
- Update all pages

**No manual intervention needed!** Just keep the MCP server running.

---

## 📈 Tool Evolution

**Version History**:

- **v0.6.0** (Nov 3): 27 tools, basic vector store
- **v0.7.0** (Nov 4): 30 tools, ops intelligence added
- **v0.7.1** (Nov 4): Enhanced 4 tools with ops history
- **Current**: 30 tools, 5,480 vector entries, auto-ingestion

**Growth**: +3 tools, +2,780 vector entries in one day!

---

## 🎯 Future Tool Ideas

Based on the data we now have:

1. **get_server_restart_history** - Dedicated restart analysis
2. **compare_servers** - Side-by-side comparison
3. **get_team_insights** - Workload distribution
4. **predict_incident_risk** - Predictive alerting
5. **get_deployment_impact** - Deployment success tracking

---

**Document Version**: 1.0
**Total Tools**: 30 (26 production, 4 WIP)
**Vector Store**: 5,480 entries
**Auto-Ingestion**: Enabled by default
**Last Enhanced**: 2025-11-04
