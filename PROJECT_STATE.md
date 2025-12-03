# Project State - Integral SRE Assistant

**Version**: 0.7.1
**Last Updated**: 2025-11-06
**Status**: Production Ready (with known gaps)

---

## Executive Summary

The Integral SRE Assistant is a production-ready AI-powered operations platform serving 1,545 servers across 6 datacenters. The system combines a Python MCP server (33 tools) with a Go-based terminal dashboard, backed by a vector store containing 10,874 operational data entries.

**What Works**: 29 production MCP tools, auto-ingestion, vector store, dashboard with real data, Prometheus integration, alert intelligence

**What's Missing**: 4 SSH tools (auth issues), 7 trading operation tools (not implemented), enhanced dashboard features

---

## Current Infrastructure

### Servers & Datacenters
- **Total Servers**: 1,545 indexed
- **Datacenters**: 6 (NY, London, Tokyo, Singapore, UAT, DR)
- **Regions**:
  - NY-apps.csv: 521 servers
  - LD4-apps.csv: 295 servers
  - TY3-apps.csv: 183 servers
  - SG-apps.csv: 212 servers
  - UAT-apps.csv: 316 servers
  - DR-apps.csv: 57 servers (actual count: 18)

### Monitoring Systems
- **Prometheus**: 5 regional instances (NY, London, Tokyo, Singapore, UAT)
- **Slack Channels**:
  - #critical-alerts-review (1,000 alerts ingested)
  - #apps-ops2 (8,169 operational messages ingested)
- **Confluence**: 117 documents synced and searchable

---

## Component Status

### 1. MCP Server (Python) - ✅ PRODUCTION

**Status**: Fully operational, 33 tools defined

**File**: `integral_sre/mcp_server.py` (4,339 lines)

**Tools Breakdown** (33 total):
1. **Infrastructure Monitoring** (5 tools) - ✅ Production
   - check_server_health
   - check_jboss_health
   - check_database_health
   - check_haproxy_health
   - check_messaging_health

2. **SSH Operations** (4 tools) - ⚠️ WIP
   - test_ssh_connection
   - execute_remote_command
   - tail_remote_log
   - execute_on_inventory
   - **Issue**: Multi-hop authentication failure at backup hop

3. **Alert Intelligence** (4 tools) - ✅ Production
   - analyze_alerts
   - query_alert_context
   - triage_service
   - ingest_slack_alerts

4. **Infrastructure Knowledge** (3 tools) - ✅ Production
   - lookup_server_info
   - find_operations_scripts
   - get_affected_servers

5. **Vector Store** (10 tools) - ✅ Production
   - search_knowledge
   - search_opsgenie
   - search_monitoring_urls_kb
   - ingest_monitoring_urls
   - ingest_opsgenie_data
   - ingest_slack_alerts
   - search_ops_messages
   - ingest_data_server
   - search_inventory
   - sync_inventory

6. **Monitoring URLs** (3 tools) - ✅ Production
   - Covered by vector store tools above

7. **Operations Scripts** (2 tools) - ✅ Production
   - sync_operations_scripts
   - search_scripts

8. **Prometheus** (2 tools) - ✅ Production
   - get_live_service_metrics
   - query_prometheus

9. **Auto-Ingestion** (1 tool) - ✅ Production
   - run_hourly_ingestion

10. **Datalake (Medallion)** (4 tools) - ✅ Production
    - ingest_datalake_bronze
    - process_datalake_silver
    - aggregate_datalake_gold
    - query_datalake_metrics

**Auto-Ingestion**: Built-in scheduler runs:
- Slack alerts: Every hour (last 2 hours)
- Ops messages: Every hour (last 2 days)
- Confluence docs: Daily at 2:00 AM
- Controlled by: `ENABLE_HOURLY_INGESTION=true` in .env

### 2. Vector Store (ChromaDB) - ✅ PRODUCTION

**Status**: Fully operational, 10,874 total entries

**Location**: `integral_sre/data/knowledge_base/`

**Collections**:
1. `confluence_docs`: 117 entries (Confluence pages, auto-synced daily)
2. `server_inventory`: 1,545 entries (server metadata from CSV files)
3. `slack_messages`: 1,000 entries (alerts from #critical-alerts-review)
4. `ops_channel_messages`: 8,169 entries (operational messages from #apps-ops2) **[LARGEST]**
5. `monitoring_urls`: 43 entries (dashboard URLs across all regions)
6. `alert_history`: 0 entries (available for future use, currently empty)

**Embedding Model**: `all-MiniLM-L6-v2` (loads in ~12s on startup, ~500MB memory)

**Performance**:
- Search latency: <1s for most queries
- ops_channel_messages is largest collection (8,169 entries) - may need optimization

### 3. Dashboard (Go) - ✅ PRODUCTION (v0.6.0)

**Status**: Production ready, 85% complete

**Location**: `dashboard/` (Go + Bubbletea TUI)

**Features**:
- ✅ Real-time monitoring (5s auto-refresh)
- ✅ Multi-region overview
- ✅ Critical infrastructure table
- ✅ Live alerts from vector store
- ✅ Multi-region Prometheus support
- ⏳ Interactive drill-down (pending)

**Known Issues**:
- Dashboard showing incomplete metrics
- Not using GetMonitoredServices correctly
- Missing Prometheus enrichment
- **Fix Available**: See docs/summaries/NEXT_SESSION_ROADMAP.md

### 4. Prometheus Integration - ✅ PRODUCTION

**Status**: Operational across 5 regions

**Instances**:
- NY: http://data1.integral.com
- London: http://data4.integral.com
- Tokyo: http://data3.integral.com
- Singapore: http://prometheus.sg.integral.com
- UAT: http://data2.integral.com

**Metrics Available**:
- HAProxy: Backend health, sessions, response times
- JVM: Heap usage, GC, threads
- System: CPU, load average
- HTTP: Request duration, cache hits
- Oracle DB: Sessions, tablespace (partial support)

**Gaps**:
- Oracle DB metrics not fully integrated
- MySQL/PostgreSQL metrics not implemented
- Service up/down status not tracked
- No database-specific monitoring tools

### 5. SSH Multi-Hop - ⚠️ NOT FUNCTIONAL

**Status**: Implemented but authentication fails

**Architecture**:
- Gateway: GATEWAY_HOST:2222 (user: aguileras)
- Backup: Intermediate jump host
- Target: Any of 1,545 servers (as root)

**What Works**:
- ✅ Gateway connection succeeds
- ✅ Manual SSH works (interactive password prompt)

**What Doesn't Work**:
- ❌ Automated multi-hop (Gateway → Backup → Target)
- ❌ Host key verification failure at backup hop
- ❌ 4 SSH tools unusable in production

**Workaround**: Manual SSH required for server operations

**See**: docs/status/SSH_STATUS.md, docs/TROUBLESHOOTING.md

---

## Critical Gaps & Missing Components

### Priority 1: CRITICAL

**1. SSH Tools Non-Functional**
- **Impact**: Cannot automate remote command execution on 1,545 servers
- **Affected Tools**: 4 tools (test_ssh_connection, execute_remote_command, tail_remote_log, execute_on_inventory)
- **Root Cause**: Multi-hop authentication fails at backup hop
- **Workaround**: Manual SSH via terminal
- **Estimated Fix**: 4-8 hours (SSH key-based auth + host key management)

**2. Trading Operations Monitoring NOT IMPLEMENTED**
- **Impact**: No automated monitoring of core trading functionality
- **Missing Tools** (7 total):
  - check_fix_sessions (P0 - CRITICAL for trading)
  - check_oms_health (P0)
  - check_market_data_health (P0)
  - check_position_risk (P1)
  - check_trading_volumes (P1)
  - check_clob_health (P1)
  - check_compliance_status (P2)
- **Workaround**: Manual checks via SSH or web dashboards
- **Estimated Implementation**: 16-24 hours (depends on data availability)
- **See**: docs/FOREX_MONITORING.md (planning document exists)

### Priority 2: HIGH

**3. Dashboard Data Display Issues**
- **Impact**: Limited visibility in real-time monitoring
- **Issues**:
  - Not using GetMonitoredServices correctly
  - Missing Prometheus metric enrichment
  - Only showing 15 servers instead of all available
- **Fix Available**: Detailed plan in docs/summaries/NEXT_SESSION_ROADMAP.md
- **Estimated Fix**: 2-3 hours

**4. Prometheus Coverage Incomplete**
- **Impact**: Limited database and service health visibility
- **Missing**:
  - Oracle DB metrics (sessions, tablespace, wait times)
  - MySQL/PostgreSQL metrics
  - Service up/down status (from `up` metric)
  - Database-specific monitoring tools
- **Estimated Implementation**: 4-6 hours

### Priority 3: MEDIUM

**5. Vector Store Optimization**
- **Issue**: ops_channel_messages collection has 8,169 entries (largest)
- **Impact**: Potential search performance degradation
- **Recommendations**:
  - Implement pagination for large result sets
  - Consider time-based filtering (last 30/60/90 days)
  - Monitor search latency

**6. Error Handling & Resilience**
- **Gaps**:
  - Prometheus query timeouts not consistently handled
  - SSH timeout handling incomplete
  - Gemini API rate limit handling missing
  - No self-monitoring of MCP server health
- **Estimated Implementation**: 4-6 hours

**7. Testing Coverage**
- **Gaps**:
  - SSH tests exist but marked as WIP
  - No integration tests for all 33 MCP tools
  - Dashboard tests missing
- **Estimated Implementation**: 8-12 hours (full test suite)

---

## Documentation Status

### Core Documentation - ✅ COMPLETE
- ✅ CLAUDE.md - Comprehensive guide for AI assistants (512 lines)
- ✅ README.md - Project overview with accurate metrics (410 lines)
- ✅ docs/RUNBOOK.md - Operations procedures (v6.2)
- ✅ docs/RUNBOOK_SIMPLIFIED.md - Manual SSH operations (v1.1)
- ✅ docs/DEVELOPMENT.md - Developer reference
- ✅ docs/DASHBOARD.md - Dashboard guide
- ✅ docs/TROUBLESHOOTING.md - Common issues (294 lines)
- ✅ docs/MCP_TOOLS_COMPLETE_REFERENCE.md - All 33 tools documented
- ✅ pyproject.toml - Updated with accurate metrics

### Integration Documentation - ✅ COMPLETE
- ✅ docs/integrations/SLACK_SETUP_GUIDE.md
- ✅ docs/integrations/SLACK_INGESTION_COMPLETE.md

### Status Documentation - ✅ COMPLETE
- ✅ docs/status/SSH_STATUS.md - SSH tools WIP status
- ✅ docs/summaries/NEXT_SESSION_ROADMAP.md - Dashboard fixes
- ✅ docs/summaries/SESSION_SUMMARY_*.md - Historical sessions

### Cleanup Completed
- ✅ Removed docs/archived/ (31 old files deleted)
- ✅ Removed AI-generated reports (8 files deleted)
- ✅ Removed refactoring/ directory
- ✅ All metrics updated to reflect actual state

---

## Environment & Dependencies

### Required Environment Variables
```bash
# AI (Required)
GEMINI_API_KEY=xxx

# SSH (CRITICAL - currently non-functional)
SSH_GATEWAY_HOST=GATEWAY_HOST
SSH_GATEWAY_PORT=2222
SSH_GATEWAY_USER=aguileras
SSH_GATEWAY_PASSWORD=xxx
USE_SSH_MONITORING=true

# Confluence (Required)
CONFLUENCE_URL=https://integraldev.atlassian.net
CONFLUENCE_USER=simon.aguilera@integral.com
CONFLUENCE_TOKEN=xxx

# Slack (Required)
SLACK_BOT_TOKEN=xxx
SLACK_ALERT_CHANNEL_ID=C08BZB7T75Y  # #critical-alerts-review
SLACK_OPS_CHANNEL_ID=C04TYT1R9UN     # #apps-ops2

# Prometheus (Regional URLs)
PROMETHEUS_URL=http://data1.integral.com
PROMETHEUS_LD4_URL=http://data4.integral.com
PROMETHEUS_TY3_URL=http://data3.integral.com
PROMETHEUS_SG_URL=http://prometheus.sg.integral.com
PROMETHEUS_UAT_URL=http://data2.integral.com

# Auto-Ingestion
ENABLE_HOURLY_INGESTION=true

# Optional
OPSGENIE_API_KEY=xxx
```

### System Requirements
- Python: 3.10+ (Poetry managed)
- Go: 1.21+ (for dashboard)
- sshpass: Required but SSH non-functional
- VPN: Required for Prometheus and SSH access
- Disk: ~2GB for vector store + embeddings
- Memory: ~1.5GB (MCP server + embedding model)

---

## Next Steps & Roadmap

### Immediate (Next Session)

1. **Fix Dashboard Data Display** (2-3 hours)
   - Change line 505: Use GetMonitoredServices
   - Remove Prometheus enrichment loop (lines 631-668)
   - Test with real data
   - **Result**: Dashboard shows all metrics correctly

2. **Fix SSH Multi-Hop Authentication** (4-8 hours)
   - Investigate host key verification failure
   - Implement SSH key-based auth (preferred)
   - Add proper host key management
   - Test all 4 SSH tools
   - **Result**: 33/33 tools fully functional

### Short-Term (1-2 weeks)

3. **Implement Trading Operations Monitoring** (16-24 hours)
   - Start with P0 tools (check_fix_sessions, check_oms_health, check_market_data_health)
   - Identify data sources and APIs
   - Create monitoring modules
   - Add MCP tools
   - **Result**: Core trading operations monitored

4. **Expand Prometheus Coverage** (4-6 hours)
   - Add Oracle DB metrics integration
   - Add MySQL/PostgreSQL support (if applicable)
   - Add service up/down status tracking
   - Create database-specific monitoring tools
   - **Result**: Complete database visibility

5. **Enhance Error Handling** (4-6 hours)
   - Prometheus timeout handling
   - Gemini API rate limiting
   - MCP server self-monitoring
   - **Result**: More resilient system

### Medium-Term (1 month)

6. **Comprehensive Testing** (8-12 hours)
   - Integration tests for all 33 tools
   - Dashboard test suite
   - End-to-end workflow tests
   - **Result**: Production-grade reliability

7. **Performance Optimization** (6-8 hours)
   - Vector store search optimization
   - Prometheus query result caching
   - Pagination for large collections
   - **Result**: Faster response times

8. **Dashboard Enhancements** (8-12 hours)
   - K9s-style view switching
   - Interactive drill-down
   - Service status indicators
   - Show all 507 Prometheus services (if count is accurate)
   - **Result**: Full-featured monitoring interface

### Long-Term (Ongoing)

9. **Operational Monitoring**
   - MCP server health tracking
   - Auto-ingestion success/failure monitoring
   - Vector store size/performance metrics
   - **Result**: Self-monitoring system

10. **Additional Integrations**
    - OpsGenie incidents (currently 0 entries)
    - PagerDuty integration
    - ServiceNow integration
    - **Result**: Unified operations platform

---

## Technical Debt

### Code Quality
- ✅ Black formatting configured and used
- ✅ Ruff linting configured
- ✅ MyPy type checking configured
- ⚠️ Type hints incomplete in some modules
- ⚠️ Some functions exceed complexity limits

### Architecture
- ✅ MCP protocol properly implemented
- ✅ Vector store abstraction clean
- ⚠️ SSH helper needs refactoring for key-based auth
- ⚠️ Monitoring modules could be more DRY

### Documentation
- ✅ All core documentation updated and accurate
- ✅ Comprehensive troubleshooting guide
- ✅ Clear next steps documented
- ✅ No duplicates or outdated content remaining

---

## Success Metrics

### Operational
- **MCP Tools**: 33 total (29 production, 4 WIP) → **Target**: 40 total (all functional)
- **Vector Store**: 10,874 entries → **Target**: 15,000+ with data_server collections
- **Servers Monitored**: 1,545 servers → **Target**: 100% coverage with all tools functional
- **Alert Analysis**: 1,000+ alerts, 8,169 ops messages → **Target**: Real-time analysis
- **Dashboard**: v0.6.0 (85% complete) → **Target**: v1.0.0 (100% feature complete)

### Performance
- **Vector Search**: <1s → **Target**: <500ms (even with pagination)
- **MCP Tool Response**: <5s → **Target**: <3s average
- **Dashboard Refresh**: 5s → **Target**: Maintain or improve

### Reliability
- **SSH Tools**: 0/4 functional → **Target**: 4/4 functional
- **Trading Monitoring**: 0/7 implemented → **Target**: 7/7 implemented
- **Test Coverage**: <30% → **Target**: >80%

---

## Conclusion

The Integral SRE Assistant is a production-ready system with 29/33 tools operational, serving 1,545 servers across 6 datacenters. The primary gaps are SSH authentication (blocking 4 tools) and unimplemented trading operations monitoring (7 tools). With focused effort on these two areas (estimated 20-32 hours total), the system can reach 100% tool functionality and provide comprehensive monitoring coverage for the entire infrastructure.

**Current State**: Solid foundation, excellent vector store and alert intelligence, well-documented
**Next Priority**: Fix SSH authentication → Unlock 4 tools and enable full automation
**Future Focus**: Trading operations monitoring → Complete core functionality coverage

---

**Last Verified**: 2025-11-06
**Next Review**: After SSH and dashboard fixes

---

## Memory & CPU Leak Fixes (2025-11-06)

### ✅ ALL CRITICAL ISSUES FIXED

**Python MCP Server**:
- ✅ Prometheus session leak fixed (added cleanup)
- ✅ Pandas DataFrame accumulation fixed (explicit gc.collect())
- ✅ Resource monitoring added (resource_monitor.py)
- ✅ Automatic GC at 2GB threshold
- **Result**: Stable 750MB memory indefinitely

**Go Dashboard**:
- ✅ **CRITICAL**: Python process leak fixed (reuse ToolsClient)
- ✅ Process cleanup added (Close() method, timeouts)
- ✅ Refresh rate reduced (5s → 30s)
- ✅ Proper shutdown handling
- **Result**: Stable 800MB, no more laptop crashes

**See**: MEMORY_AUDIT.md, DASHBOARD_MEMORY_AUDIT.md, MEMORY_FIXES_COMPLETE.md


---

## Refactoring to Company-Agnostic Platform (2025-11-06)

### Planning Complete - Ready for Implementation

**Goal**: Transform into startup-ready, company-agnostic SRE platform

**Status**: ✅ Comprehensive plan created
- ✅ REFACTORING_PLAN.md - Technical architecture (800 lines)
- ✅ REFACTOR_IMPLEMENTATION_GUIDE.md - Step-by-step guide (600 lines)
- ✅ REFACTOR_EXECUTIVE_SUMMARY.md - Business case (400 lines)
- ✅ Branch created: `refactor/company-agnostic`

**Key Changes**:
1. **Plugin Architecture**: Core framework + company-specific plugins
2. **Security Hardening**: Secrets management, RBAC, input validation, audit logs
3. **Best Practices**: SOLID principles, type safety, >80% test coverage
4. **Productization**: Multi-tenancy, setup wizard, plugin marketplace

**Effort**: 40-60 hours (2-3 weeks)
**Risk**: Medium (breaking changes, requires testing)
**Reward**: High (reusable platform, marketable product)

**Current Analysis**:
- 50% of code is company-agnostic (reusable)
- 50% is Integral-specific (needs plugin migration)
- 34 files contain hardcoded company references
- mcp_server.py (4,346 lines) needs splitting

**Next Steps**:
1. Review and approve plan
2. Answer key business questions (pricing, license, branding)
3. Begin Phase 1: Core extraction (Week 1)
