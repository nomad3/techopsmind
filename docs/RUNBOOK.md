# Integral Operations - Daily Shift Runbook

**Purpose:** Senior SRE shift handover and system health verification for FX trading platform
**Frequency:** Start of shift (24/7 operations)
**Duration:** 20-30 minutes
**Scope:** Global FX trading platform - 1,545 servers across 6 datacenters

**Trading Context:** Pre-settlement operations (order execution, pricing, risk). Settlement handled externally.

---

## Status Indicators

- 🟢 **GREEN** - All systems operational
- 🟡 **YELLOW** - Degraded performance or warnings requiring monitoring
- 🔴 **RED** - Critical issue requiring immediate action
- ⚠️ **MISSING** - Critical component not yet monitored (requires new MCP tool)

---

## 1. Pre-Shift Preparation (5 min)

### 1.1 Review Handoff Documentation

- [ ] Read previous shift notes in `#apps-ops2` Slack channel
- [ ] Review `#fxcloudwatch-alert` for overnight production alerts
- [ ] Check for ongoing incidents or active investigations
- [ ] Note scheduled maintenance windows for current shift
- [ ] Review assigned action items

### 1.2 Verify Access & Tooling

- [ ] VPN connection active (required for SSH gateway access)
- [ ] SSH gateway access: `ssh -p 2222 aguileras@GATEWAY_HOST`
- [ ] Nagios dashboard accessible: http://nagios.integral.com/nagios/
- [ ] Zenoss monitoring console accessible: http://zenoss.integral.com/
- [ ] Prometheus dashboards accessible (per region)
- [ ] Slack notifications functioning (`#fxcloudwatch-alert`, `#apps-ops2`)
- [ ] SVN repository accessible: `cd /integral/ops/scripts/ && svn status`
- [ ] MCP tools available (if using Claude Code/Gemini CLI)

**Key Monitoring Systems:**
- **Nagios**: Primary monitoring (1,545 servers)
- **Zenoss**: Alert management and automation
- **Prometheus**: Per-region metrics (LDN, NYC, SG, TYO, UAT)
- **MCP Tools**: AI-powered monitoring and operations (33 tools total: 29 production-ready + 4 SSH in development)

### 1.2.1 Monitoring Dashboard URLs

Quick access links to monitoring dashboards by region/environment. **VPN required** for all URLs.

#### 🇺🇸 NY4 (New York - Production)
- **Prometheus**: `http://data1.integral.com/graph` - Metrics & time-series data
- **Consul**: `http://data1.integral.com/ui` - Service discovery & health
- **Kong Admin**: `http://data6.integral.com/` - API gateway admin
- **Grafana**: `http://grafana.nyc.integral.com` - Visualization dashboards
- **FXCloudWatch**: `http://fxcloudwatch.integral.com` - FXI Grid monitoring
- **Nagios**: `http://nynagios.integral.com/nagios/` - Infrastructure monitoring
- **Jenkins**: `http://nyjenkin.integral.com/` - CI/CD pipeline

#### 🧪 UAT (User Acceptance Testing)
- **Prometheus**: `http://data2.integral.com/graph` - Metrics & time-series data
- **Consul**: `http://data2.integral.com/ui` - Service discovery & health
- **Kong Admin**: `http://data5.integral.com/` - API gateway admin (Kong 2.x)
- **Konga**: `http://uatkonga.integral.com/` - Kong UI for Kong 3.5.0
- **Kong 3.5.0 Manager**: `http://uatkong350.integral.com/` - Kong 3.5 management
- **Grafana**: `http://grafana.uat.integral.com` - Visualization dashboards
- **FXCloudWatch**: `http://fxcloudwatch.uat.integral.com` - FXI Grid monitoring
- **Jenkins**: `http://uatjenkin.integral.com/` - CI/CD pipeline

#### 🇯🇵 TY3 (Tokyo - Production)
- **Prometheus**: `http://data3.integral.com/graph` - Metrics & time-series data
- **Consul**: `http://data3.integral.com/ui` - Service discovery & health
- **Kong Admin**: `http://data9.integral.com/` - API gateway admin
- **Grafana**: `http://grafana.tyo.integral.com` - Visualization dashboards
- **FXCloudWatch**: `http://fxcloudwatch.tok.integral.com` - FXI Grid monitoring
- **Jenkins**: `http://tyojenkin.integral.com/` - CI/CD pipeline

#### 🇬🇧 LD4 (London - Production)
- **Prometheus**: `http://data4.integral.com/graph` - Metrics & time-series data
- **Consul**: `http://data4.integral.com/ui` - Service discovery & health
- **Kong Admin**: `http://data8.integral.com/` - API gateway admin
- **Grafana**: `http://grafana.ldn.integral.com` - Visualization dashboards
- **FXCloudWatch**: `http://fxcloudwatch.ldn.integral.com` - FXI Grid monitoring
- **Nagios**: `http://lpnagios.integral.com/nagios/` - Infrastructure monitoring
- **Jenkins**: `http://ldnjenkin.integral.com/` - CI/CD pipeline

#### 🇸🇬 SG (Singapore - Production)
- **Prometheus**: `http://prometheus.sg.integral.com/graph` - Metrics & time-series data
- **Kong Admin**: `http://data7.integral.com/` - API gateway admin
- **Grafana**: `http://grafana.sg.integral.com` - Visualization dashboards
- **FXCloudWatch**: `http://fxcloudwatch.sg.integral.com` - FXI Grid monitoring
- **Jenkins**: `http://sgjenkin.integral.com/` - CI/CD pipeline

#### 🔄 DR (Disaster Recovery)
- **Kong Admin**: `http://data10.integral.com/` - API gateway admin

#### 🐳 Operations Data Server
- **Main Portal**: `http://data.integral.com/` - Operations data server home
- **Docker Services**: `http://data.integral.com/docker.html` - Container admin URLs
- **Support Utilities**: `http://data.integral.com/support.html` - Business support tools
- **FXLog Viewer**: `http://data/domainMonitor/index.jsp` - Centralized log viewer
- **Application Inventory**: `http://data.integral.com/appsinventory.html` - App & server info
- **Hardware Inventory**: Various per region (nyinventory.html, ld4inventory.html, ty3inventory.html, etc.)
- **Capacity Metrics**: `http://data.integral.com/capacity/index.html` - Capacity & metrics info

#### 🔧 Additional Tools
- **Solar Winds**: `http://SOLARWINDS_IP:8787/Orion/Login.aspx` - Network monitoring
- **Packet Capture**: `http://capture.ops.integral.com:8005` - Traffic analysis
- **Wazuh**: `https://WAZUH_IP/app/login` - Security monitoring
- **Cloudflare**: `https://dash.cloudflare.com/login` - CDN management
- **AWS Console**: `https://aws.amazon.com/` - Cloud infrastructure

**Quick Health Check Workflow:**
1. Start with **Prometheus** - Check for firing alerts and metrics gaps
2. Verify **Consul** - Ensure all services registered and healthy
3. Review **Kong Admin** - API gateway health, upstream status, error rates
4. Check **Grafana** - Custom dashboards for application-specific metrics

### 1.2.2 Using MCP Vector Store for Quick Lookups

**The MCP server now has a complete inventory of 1,545 servers indexed in the vector store!**

**Quick Lookup Examples** (via Claude Code/Gemini CLI with MCP):
```
"Find MySQL databases in New York"
"Show me application servers in London"
"Get Prometheus URL for Tokyo"
"Find all backup servers"
"List Jenkins infrastructure"
```

**Or use Python API directly:**
```python
from integral_sre.knowledge_base import KnowledgeBase
kb = KnowledgeBase()

# Search inventory
kb.search_inventory("MySQL databases", region="NY")
kb.search_monitoring_urls("Prometheus in London")
```

**What's in the Vector Store:**
- ✅ **1,545 server/service inventory entries** (all regions)
- ✅ **43 monitoring dashboard URLs** (Prometheus, Grafana, Kong, etc.)
- ✅ **116 Confluence documentation pages**
- ✅ **Operations scripts** from /integral/ops/scripts (SVN, when synced)
- ✅ **Historical alerts** for pattern analysis
- ✅ **OpsGenie incidents** (when ingested)

### 1.3 Trading Hours Context

**Current Trading Session:**

| Session | Hours (GMT) | Peak Volume | Status |
|---------|-------------|-------------|--------|
| 🇯🇵 Tokyo | 00:00-09:00 | 01:00-05:00 | _____ |
| 🇸🇬 Singapore | 01:00-10:00 | 02:00-06:00 | _____ |
| 🇬🇧 London | 08:00-17:00 | 08:00-12:00 | _____ |
| 🇺🇸 New York | 13:00-22:00 | 13:00-17:00 (overlap with LDN) | _____ |

**Session-Specific Monitoring:**
- [ ] During trading hours: Zero tolerance for downtime, aggressive alerting
- [ ] After hours (22:00-08:00 GMT): Relaxed thresholds, maintenance windows allowed
- [ ] Session overlap (13:00-17:00 GMT): Peak volume period, extra monitoring

---

## 1.4 Quick Server Inventory Reference

**From Vector Store** (1,545 servers indexed, searchable via MCP):

### Critical Database Servers (MySQL)
| Region | Database Servers |
|--------|------------------|
| **NY (New York)** | ppfximondb2, ppmisdb1, ppfxistdb2, ppmisstdb1 |
| **LD4 (London)** | lpfxianldb1, lpnyanldb1, lpfxistdb1 |
| **SG (Singapore)** | sgfxistdb1, sgfxidb1 |
| **TY3 (Tokyo)** | Check inventory (limited data) |

### Application Servers (JBoss)
| Region | Application Servers |
|--------|---------------------|
| **NY (New York)** | ppfxiapp4, ppfxiapp9 |
| **LD4 (London)** | lpapp003, lpapp013, lpapp024, lpapp049 |
| **SG (Singapore)** | Check inventory |
| **TY3 (Tokyo)** | Check inventory |

### Backup & Infrastructure Servers
| Server | Service | Region |
|--------|---------|--------|
| backup | httpd | NY |
| backup10g | Apache, httpd | NY |

### CI/CD Infrastructure
| Server | Service | Region |
|--------|---------|--------|
| ppjenkvm001 | Jenkins | NY |
| ppfxiadp65 | Jenkins | NY |
| tpjenkvm001 | Jenkins | TY3 |
| ldnha1 | Jenkins | LD4 |
| mvfxiadp43 | Jenkins | UAT |
| cujenkvm01 | Jenkins | UAT |

**💡 Tip**: Use MCP tools for dynamic inventory queries:
```
"Find all MySQL databases in production"
"Show me application servers in Singapore"
"List all backup infrastructure"
```

---

## 2. Multi-Region Infrastructure Health (10 min)

### 2.1 Production Region Status

#### 🇬🇧 London (LDN) - Primary Production

**Automated Health Check (via MCP):**
```bash
# Using Claude Code or Gemini CLI with MCP tools
"Check health of London infrastructure: ppfxidb1, ppfxiapp1-5, ppfxiadp1-3, ppfxiclob1-5"
# Uses: check_server_health, check_jboss_health, check_database_health
```

**Manual Health Check (SSH):**
```bash
# SSH via gateway (multi-hop)
ssh -p 2222 aguileras@GATEWAY_HOST
# Then: ssh backup
# Then: sudo su
# Then: ssh ppfxiapp1

# Quick ping test
for host in ppfxiadp1 ppfxiapp1 ppfxiclob1 ppfxidb1; do
  ping -c 2 $host && echo "$host: UP" || echo "$host: DOWN"
done
```

| Component | Servers | Check Method | Threshold |
|-----------|---------|--------------|-----------|
| **FX Integral Adapters** | `ppfxiadp1-9` | MCP: check_server_health | CPU <70%, Mem <85% |
| **Application Servers** | `ppfxiapp1-16` | MCP: check_jboss_health | Heap <80%, Full GC <1/hr |
| **CLOB Cluster** | `ppfxiclob1-9`, `lpfxiclob1-9` | MCP: check_server_health + Nagios | CPU <75%, Mem <90% |
| **Primary Databases** | `ppfxidb1-3` | MCP: check_database_health | Repl lag <5s, CPU <60% |
| **Load Balancers** | `ldn-haproxy-1/2/3` | MCP: check_haproxy_health | Backends UP, Session <80% |

**Health Checks:**
- [ ] All hosts responding (ping/SSH via gateway)
- [ ] Nagios: No critical alerts
- [ ] MCP check_server_health: All servers 🟢 OK
- [ ] MCP check_haproxy_health: All backends UP, session utilization <80%
- [ ] **LClobVS1 alerts**: Within baseline (10-30/10min, 🔴 if >80)
  - Known high-chatter service, alert noise expected
  - Use MCP analyze_alerts to filter noise
- [ ] Database replication: All replicas <5s lag

**CLOB-Specific Monitoring:**
```bash
# CLOB servers require special attention (NVMe SSD, high IOPS)
# MCP tool check
"Check CLOB health for ppfxiclob1-9: disk IOPS, memory, CPU"

# Manual IOPS check (if MCP not available)
ssh ppfxiclob1 'iostat -x 5 3'
# Look for: await time <2ms (🔴 if >5ms)
```

**Prometheus Queries (London):**
```
# Access: http://prometheus-ldn.integral.com:9090

# Infrastructure
node_cpu_seconds_total{instance=~"ppfxi.*"}
node_memory_MemAvailable_bytes{instance=~"ppfxi.*"}

# JBoss/JVM
jvm_memory_used_bytes{area="heap"}
jvm_gc_collection_seconds_count

# Database
mysql_global_status_threads_running
mysql_slave_status_seconds_behind_master

# HAProxy
haproxy_backend_up{backend=~"fxi.*"}
haproxy_backend_response_time_average_seconds
```

#### 🇺🇸 New York (NYC)

**Automated Health Check (via MCP):**
```bash
"Check health of NYC infrastructure: npfxidb1-2, npfxiapp1-5, npfxiadp1-6, npfxiclob1-6"
```

**Manual Health Check:**
```bash
for host in npfxiadp1 npfxiapp1 npfxiclob1 npfxidb1; do
  ping -c 2 $host && echo "$host: UP" || echo "$host: DOWN"
done
```

| Component | Servers | Threshold |
|-----------|---------|-----------|
| **FX Integral Adapters** | `npfxiadp1-6` | CPU <70%, Mem <85% |
| **Application Servers** | `npfxiapp1-12` | Heap <80%, Full GC <1/hr |
| **CLOB Cluster** | `npfxiclob1-6` | CPU <75%, Mem <90% |
| **Databases** | `npfxidb1-2` (replicas) | Repl lag <60s, CPU <60% |
| **Load Balancers** | `ny-haproxy-1/2` | Backends UP, Session <80% |

**Health Checks:**
- [ ] All hosts responding
- [ ] Nagios: No critical alerts
- [ ] Database replication from LDN: <60s lag (🔴 if >300s)
- [ ] Cross-Atlantic latency: <100ms to LDN (check section 2.2)
- [ ] Prometheus: http://prometheus-nyc.integral.com:9090

#### 🇸🇬 Singapore (SG)

**Automated Health Check (via MCP):**
```bash
"Check health of Singapore infrastructure: spfxidb1-2, spfxiapp1-5, spfxiadp1-6, spfxiclob1-9"
```

| Component | Servers | Threshold |
|-----------|---------|-----------|
| **FX Integral Adapters** | `spfxiadp1-6` | CPU <70%, Mem <85% |
| **Application Servers** | `spfxiapp1-12` | Heap <80%, Full GC <1/hr |
| **CLOB Cluster** | `spfxiclob1-9` | CPU <75%, Mem <90% |
| **Databases** | `spfxidb1-2` (replicas) | Repl lag <90s, CPU <60% |
| **Load Balancers** | `sg-haproxy-1/2` | Backends UP, Session <80% |

**Health Checks:**
- [ ] All hosts responding
- [ ] Nagios: No critical alerts
- [ ] **UA-GRP2-S3 alerts**: Check baseline in Nagios (high-chatter service)
- [ ] Database replication from LDN: <90s lag (🔴 if >300s)
- [ ] Asia-Pacific trading hours (20:00-05:00 UTC): Extra monitoring
- [ ] Prometheus: http://prometheus-sg.integral.com:9090

#### 🇯🇵 Tokyo (TYO)

**Automated Health Check (via MCP):**
```bash
"Check health of Tokyo infrastructure: tpfxidb1-2, tpfxiapp1-5, tpfxiadp1-5, tpfxiclob1-7"
```

| Component | Servers | Threshold |
|-----------|---------|-----------|
| **FX Integral Adapters** | `tpfxiadp1-5` | CPU <70%, Mem <85% |
| **Application Servers** | `tpfxiapp1-10` | Heap <80%, Full GC <1/hr |
| **CLOB Cluster** | `tpfxiclob1-7` | CPU <75%, Mem <90% |
| **Databases** | `tpfxidb1-2` (replicas) | Repl lag <90s, CPU <60% |
| **Load Balancers** | `tyo-haproxy-1/2` | Backends UP, Session <80% |

**Health Checks:**
- [ ] All hosts responding
- [ ] Nagios: No critical alerts
- [ ] Database replication from LDN: <90s lag (🔴 if >300s)
- [ ] Japan trading hours (23:00-08:00 UTC): Active monitoring
- [ ] Prometheus: http://prometheus-tyo.integral.com:9090

### 2.2 Cross-Region Connectivity

**Network Latency Check (Manual):**
```bash
# Test cross-region latency from monitoring server or jump host
ping -c 20 npfxiapp1  # LDN -> NYC
ping -c 20 spfxiapp1  # LDN -> SG
ping -c 20 tpfxiapp1  # LDN -> TYO

# Check packet loss (CRITICAL)
ping -c 100 npfxiapp1 | grep "packet loss"
```

**Latency Thresholds:**
- [ ] LDN ↔ NYC: <100ms avg (🔴 if >120ms)
- [ ] LDN ↔ SG: <200ms avg (🔴 if >220ms)
- [ ] LDN ↔ TYO: <250ms avg (🔴 if >270ms)
- [ ] NYC ↔ SG: <250ms avg
- [ ] NYC ↔ TYO: <200ms avg
- [ ] SG ↔ TYO: <100ms avg
- [ ] **Packet loss: <0.1%** (🔴 if >0.5%)

**Database Replication Sync:**
```bash
# MCP tool check (recommended)
"Check database replication status for all regions"
# Uses: check_database_health for each replica

# Manual check
ssh ppfxidb2 'mysql -e "SHOW SLAVE STATUS\G" | grep "Seconds_Behind_Master"'
ssh npfxidb1 'mysql -e "SHOW SLAVE STATUS\G" | grep "Seconds_Behind_Master"'
```

- [ ] All replicas: `Slave_IO_Running=Yes`, `Slave_SQL_Running=Yes`
- [ ] Replication lag within thresholds (see per-region sections)
- [ ] No replication errors

---

## 3. Critical Services Deep Dive (10 min)

### 3.1 JBoss Application Tier

**Automated Health Check (via MCP):**
```bash
# Recommended approach using MCP tools
"Check JBoss health for ppfxiapp1-5, npfxiapp1-5: heap, GC, threads, connection pools"
# Uses: check_jboss_health

# Returns: Heap usage, GC frequency, thread pool status, connection pool status, deadlocks
```

**Cluster-Wide Health (Existing Scripts):**
```bash
# ✅ Existing scripts - use these for manual verification
/integral/ops/scripts/jboss/check-server-caches.sh
/integral/ops/scripts/jboss/check-jdk-gc-memory.sh
/integral/ops/scripts/jboss/report-heap-usage.sh
```

**Per-Region JBoss Status:**
```bash
# Manual check if MCP not available
for host in ppfxiapp1 ppfxiapp2 ppfxiapp3 ppfxiapp4 ppfxiapp5; do
  ssh $host "ps aux | grep '[j]boss' && netstat -ln | grep ':8080 ' && echo 'JBoss OK on $host'"
done
```

**JVM Health Thresholds:**
- [ ] **Heap usage**: <80% of Xmx (🔴 if >90%)
  - MCP check_jboss_health provides: heap_used_percent, heap_max_mb
- [ ] **Old Gen usage**: <70% (🔴 if >85%, risk of Full GC)
- [ ] **Minor GC frequency**: <10/min (🔴 if >30/min)
- [ ] **Full GC frequency**: <1/hour (🔴 if >5/hour)
  - MCP provides: gc_full_per_hour
- [ ] **Thread pools**: Active <280/300 (http-executor)
  - MCP provides: thread_pool_active, thread_pool_max
- [ ] **Connection pools**: <80% utilization
  - MCP provides: connection_pool_active, connection_pool_max
- [ ] **Deadlocks**: 0 detected (🔴 if any)
  - MCP checks for deadlocks
- [ ] **No heap dumps**: `ls -lh /integral/heapdumps/` (should be empty)

**Application Logs Review:**
```bash
# Check for errors in application logs
ssh ppfxiapp1 'grep -i "error\|exception\|OutOfMemory" /integral/logs/jboss/*/server.log | tail -20'

# ✅ Existing log size script
/integral/ops/scripts/jboss/check-app-logsize.sh
```

- [ ] No OutOfMemoryError in last 24h
- [ ] Exception rate: <100/hour (🔴 if >500/hour)
- [ ] ERROR log rate: <50/hour (🔴 if >200/hour)

**Prometheus Queries (JVM):**
```promql
# Heap usage
jvm_memory_used_bytes{area="heap"} / jvm_memory_max_bytes{area="heap"} * 100

# GC frequency
rate(jvm_gc_collection_seconds_count[5m]) * 60

# Thread pool
jboss_undertow_active_sessions
```

### 3.2 Database Tier

**Automated Health Check (via MCP):**
```bash
# Primary database
"Check database health for ppfxidb1 as master: replication, connections, queries, InnoDB"

# Replicas
"Check database health for ppfxidb2, npfxidb1, spfxidb1, tpfxidb1 as replicas"
# Uses: check_database_health (is_master parameter)

# Returns: Replication lag, QPS, slow queries, connections, InnoDB buffer pool, deadlocks
```

**Master/Replica Health:**

**Primary (London):**
- [ ] **ppfxidb1** (Master):
  - Status: MASTER
  - Connections: <300 of 500 max (🔴 if >450)
  - QPS: Monitor for baseline
  - Slow queries: <10/hour (🔴 if >100/hour)
  - InnoDB buffer pool hit ratio: >99%

- [ ] **ppfxidb2/3** (Read Replicas):
  - Replication lag: <5s (🔴 if >30s)
  - `Slave_IO_Running=Yes`, `Slave_SQL_Running=Yes`
  - No replication errors

**Remote Replicas:**
- [ ] **NYC** (`npfxidb1/2`): Lag <60s (🔴 if >300s)
- [ ] **Singapore** (`spfxidb1/2`): Lag <90s (🔴 if >300s)
- [ ] **Tokyo** (`tpfxidb1/2`): Lag <90s (🔴 if >300s)

**Replication Status Checks:**
```bash
# MCP provides all replication metrics automatically

# Manual verification if needed
mysql -e "SHOW SLAVE STATUS\G" | grep -E "Slave_IO_Running|Slave_SQL_Running|Seconds_Behind_Master|Last_.*_Error"
```

**Performance Metrics:**
```bash
# MCP check_database_health provides:
# - slow_queries_per_hour
# - connections_active
# - innodb_buffer_pool_hit_ratio
# - deadlocks

# Manual slow query check
ssh ppfxidb1 'tail -100 /var/lib/mysql/slow-query.log | grep "Query_time"'

# Manual connection check
ssh ppfxidb1 'mysql -e "SHOW PROCESSLIST" | wc -l'
```

**Thresholds (from MCP):**
- [ ] Slow queries (>5s): <10/hour (🔴 if >100/hour)
- [ ] Active connections: <300 of 500 max (🔴 if >450)
- [ ] Threads running: <50 (🔴 if >100)
- [ ] InnoDB buffer pool hit ratio: >99% (🔴 if <95%)
- [ ] Deadlocks: 0 (🔴 if any detected)

**Backup Status:**
```bash
# ✅ Check backup directory
ls -lht /integral/backup/mysql/ | head -5

# Verify recent backups exist
find /integral/backup/mysql/ -name "*.sql.gz" -mtime -1 | wc -l
```

- [ ] Last full backup: <24 hours (🔴 if >36h)
- [ ] Backup files exist with reasonable size

**Prometheus Queries (Database):**
```promql
# Replication lag
mysql_slave_status_seconds_behind_master

# Connections
mysql_global_status_threads_connected

# Slow queries
rate(mysql_global_status_slow_queries[5m]) * 3600

# InnoDB buffer pool
mysql_global_status_innodb_buffer_pool_read_requests /
(mysql_global_status_innodb_buffer_pool_read_requests + mysql_global_status_innodb_buffer_pool_reads) * 100
```

### 3.3 Load Balancers (HAProxy)

**Automated Health Check (via MCP):**
```bash
"Check HAProxy health for ldn-haproxy-1/2/3, ny-haproxy-1/2: backends, sessions, response times"
# Uses: check_haproxy_health

# Returns: Backend status (UP/DOWN), session utilization, response times p95
```

**Per-Region Status:**

| Region | HAProxy Instances | Backends Expected | Check Method |
|--------|-------------------|-------------------|--------------|
| London | `ldn-haproxy-1/2/3` | ~50 per instance | MCP: check_haproxy_health |
| NYC | `ny-haproxy-1/2` | ~30 per instance | MCP: check_haproxy_health |
| Singapore | `sg-haproxy-1/2` | ~30 per instance | MCP: check_haproxy_health |
| Tokyo | `tyo-haproxy-1/2` | ~25 per instance | MCP: check_haproxy_health |

**Health Checks (via MCP):**
- [ ] **All backends UP**: No backends in DOWN state (🔴 if any DOWN)
  - MCP provides: backends_up, backends_down with server names
- [ ] **Session utilization**: <80% of limit (🔴 if >90%)
  - MCP provides: session_utilization_percent
- [ ] **Response times**: p95 <100ms (🔴 if >200ms)
  - MCP provides: response_time_p95_ms

**Manual Stats Page Check:**
```bash
# Access HAProxy stats page
curl -s http://ldn-haproxy-1:8080/stats | grep -E "FRONTEND|BACKEND|UP|DOWN"

# Or via browser for detailed view:
# http://ldn-haproxy-1:8080/stats
# http://ny-haproxy-1:8080/stats
```

**Thresholds:**
- [ ] Frontend sessions: <80% of limit (🔴 if >90%)
- [ ] Backend response time: <100ms avg (🔴 if >200ms)
- [ ] Connection errors: <10/min (🔴 if >50/min)
- [ ] Backend servers: All marked UP (green), none DOWN (red)

**Prometheus Queries (HAProxy):**
```promql
# Backend status
haproxy_backend_up{backend=~"fxi.*|clob.*"}

# Response times
haproxy_backend_response_time_average_seconds

# Session utilization
haproxy_frontend_current_sessions / haproxy_frontend_limit_sessions * 100
```

### 3.4 Messaging Infrastructure

#### IBM MQ Series

**MCP Tool Check:**
```bash
# ⚠️ Currently no MCP tool for MQ - use manual checks
# Potential future tool: check_messaging_health (includes MQ + RabbitMQ)
```

**Queue Manager Status:**
```bash
# ✅ Existing MQ scripts
/integral/ops/scripts/mqseries/check-mqm-queue-length.sh
/integral/ops/scripts/mqseries/check-mqm-channel-status-*.sh

# Manual queue manager check
ssh ppfxiadp1 'echo "display qmgr" | runmqsc QMGR.LDN.FXI.01'
```

**Per-Region Queue Managers:**
- [ ] London: `QMGR.LDN.FXI.01/02`, `QMGR.LDN.CLOB.01` - Status RUNNING
- [ ] NYC: `QMGR.NYC.FXI.01/02` - Status RUNNING
- [ ] Singapore: `QMGR.SG.FXI.01/02` - Status RUNNING
- [ ] Tokyo: `QMGR.TYO.FXI.01/02` - Status RUNNING

**Queue Depth Thresholds:**
```bash
# Manual queue depth check
echo "display queue(FXI.TRADE.REQUEST) curdepth" | runmqsc QMGR.LDN.FXI.01
echo "display queue(SYSTEM.DEAD.LETTER.QUEUE) curdepth" | runmqsc QMGR.LDN.FXI.01
```

- [ ] `FXI.TRADE.REQUEST`: <100 msgs (🔴 if >1000)
- [ ] `FXI.ORDER.NEW`: <200 msgs (🔴 if >2000)
- [ ] `CLOB.MATCH.IN`: <500 msgs (🔴 if >5000)
- [ ] `SYSTEM.DEAD.LETTER.QUEUE`: 0 msgs (🔴 if >10)

**Channel Health:**
```bash
# Check channel status
echo "display chstatus(*) status" | runmqsc QMGR.LDN.FXI.01 | grep -E "RUNNING|RETRYING|STOPPED"
```

- [ ] All sender/receiver channels: RUNNING
- [ ] No channels in RETRYING state (🔴 if any)
- [ ] Cluster channels: All connected

#### RabbitMQ

**MCP Tool Check:**
```bash
# ⚠️ Currently no dedicated MCP tool for RabbitMQ
# Future tool: check_messaging_health would include RabbitMQ cluster status
```

**Cluster Status:**
```bash
# ✅ Existing RabbitMQ scripts
/integral/ops/scripts/rabbitmq/check-rabbitmq-status.sh
/integral/ops/scripts/rabbitmq/check-rabbitmq-errors.sh

# Manual cluster check
ssh rmq-ldn-01 'rabbitmqctl cluster_status'
ssh rmq-ldn-01 'rabbitmqctl list_queues name messages'
ssh rmq-ldn-01 'rabbitmqctl alarms'  # CRITICAL check
```

**Per-Region Clusters:**
- [ ] London: `rabbit@rmq-ldn-01/02/03` - All running, no partitions
- [ ] NYC: `rabbit@rmq-nyc-01/02/03` - All running
- [ ] Singapore: `rabbit@rmq-sg-01/02` - All running
- [ ] Tokyo: `rabbit@rmq-tyo-01/02` - All running

**Health Checks:**
```bash
# Network partitions (CRITICAL - can cause data loss)
ssh rmq-ldn-01 'rabbitmqctl cluster_status' | grep -i partition

# Queue depths
ssh rmq-ldn-01 'rabbitmqctl list_queues name messages | grep fxi.alerts'
```

- [ ] **No network partitions** (🔴 CRITICAL if detected)
- [ ] Memory alarm: NOT triggered (🔴 if triggered)
- [ ] Disk space alarm: NOT triggered (🔴 if triggered)
- [ ] Queue depth: `fxi.alerts.*` queues <100 msgs (🔴 if >1000)

---

## 4. Trading Operations Health (CRITICAL - Currently Missing)

⚠️ **WARNING**: The following trading-specific components are **NOT currently monitored** by MCP tools or scripts. These require manual checks until new MCP tools are implemented.

### 4.1 FIX Sessions (P0 - MOST CRITICAL) ⚠️

**Status**: ❌ **NO AUTOMATED MONITORING**
**Impact**: If all FIX sessions down = **NO TRADING POSSIBLE**
**Response Time**: <30 seconds for all sessions down

**Manual Check Required:**
```bash
# Check FIX session status manually
# Access FIX monitoring dashboard (if available) or check logs

# Example log locations (verify actual paths):
# /integral/logs/fix/INTEGRAL_FX_CITI.log
# /integral/logs/fix/INTEGRAL_FX_JPM.log

# Check for recent heartbeats and logon status
tail -100 /integral/logs/fix/*.log | grep -E "Logon|Heartbeat|35=0|35=A"
```

**Liquidity Provider Sessions to Monitor:**

| LP | FIX Session ID | Priority | Expected Uptime | Manual Check |
|----|---------------|----------|-----------------|--------------|
| Citibank | `INTEGRAL_FX_CITI` | HIGH | 99.9% | Check logs for heartbeats |
| JPMorgan | `INTEGRAL_FX_JPM` | HIGH | 99.9% | Check logs for heartbeats |
| HSBC | `INTEGRAL_FX_HSBC` | MEDIUM | 99.5% | Check logs for heartbeats |
| Deutsche | `INTEGRAL_FX_DB` | MEDIUM | 99.5% | Check logs for heartbeats |

**Required Checks** (Manual until tool available):
- [ ] All FIX sessions: Status UP/Logged on
- [ ] Heartbeat received: <30 seconds ago for all sessions
- [ ] Message latency: <10ms (check logs if available)
- [ ] No sequence gaps detected
- [ ] Reject rate: <5%

**Alert Thresholds:**
- 🔴 **CRITICAL**: Any session DOWN or heartbeat missed for >1 minute
- 🔴 **CRITICAL**: All sessions DOWN (P0 - NO TRADING)
- 🟡 **WARNING**: Message latency >25ms
- 🟡 **WARNING**: Reject rate >5%

**Future MCP Tool**: `check_fix_sessions` (P0 priority to implement)

### 4.2 Order Management System (OMS) ⚠️

**Status**: ❌ **NO AUTOMATED MONITORING**
**Impact**: OMS down = **NO ORDER PROCESSING**

**Manual Check Required:**
```bash
# Check OMS service status
ssh ppfxiapp1 'ps aux | grep -i "oms\|order"'

# Check OMS logs for order flow
tail -100 /integral/logs/oms/orders.log | grep -E "NewOrder|Fill|Reject"

# Check order queue depth (if queue exists)
# Location varies - verify with team
```

**Required Metrics** (Manual until tool available):
- [ ] **Order Latency**: <10ms for market orders (🔴 if >100ms)
- [ ] **Order Throughput**: 5,000-10,000/sec sustained (🔴 if <2,000/sec)
- [ ] **Order Rejection Rate**: <0.1% (🔴 if >1%)
- [ ] **Order Queue Depth**: <1,000 (🔴 if >5,000)
- [ ] **Fill Rate**: >99.5% (🔴 if <95%)
- [ ] **Execution Latency**: <50ms (🔴 if >200ms)

**Alert Thresholds:**
- 🔴 **CRITICAL**: OMS service down or not processing orders
- 🔴 **CRITICAL**: Order latency >200ms
- 🔴 **CRITICAL**: Fill rate <95%
- 🟡 **WARNING**: Order throughput <3,000/sec
- 🟡 **WARNING**: Rejection rate >0.5%

**Future MCP Tool**: `check_oms_health` (P0 priority to implement)

### 4.3 Market Data Feeds ⚠️

**Status**: ❌ **NO AUTOMATED MONITORING**
**Impact**: Feed down = **NO PRICING** = Cannot quote customers

**Manual Check Required:**
```bash
# Check market data service status
ssh ppfxiapp1 'ps aux | grep -i "marketdata\|price\|feed"'

# Check for recent price updates in logs
tail -100 /integral/logs/marketdata/feed.log | grep -E "EUR/USD|GBP/USD|USD/JPY"

# Check timestamp of last price update
```

**Currency Pairs to Monitor** (Top 10 by volume):

| Pair | Tier | Update Frequency | Spread | Manual Check |
|------|------|------------------|--------|--------------|
| EUR/USD | 1 | >100 updates/sec | <1 pip | Check log timestamps |
| GBP/USD | 1 | >80 updates/sec | <1 pip | Check log timestamps |
| USD/JPY | 1 | >100 updates/sec | <1 pip | Check log timestamps |
| USD/CHF | 1 | >60 updates/sec | <2 pips | Check log timestamps |
| AUD/USD | 1 | >60 updates/sec | <2 pips | Check log timestamps |
| USD/CAD | 1 | >50 updates/sec | <2 pips | Check log timestamps |
| NZD/USD | 2 | >40 updates/sec | <3 pips | Check log timestamps |
| EUR/GBP | 2 | >50 updates/sec | <2 pips | Check log timestamps |
| EUR/JPY | 2 | >60 updates/sec | <2 pips | Check log timestamps |
| GBP/JPY | 2 | >50 updates/sec | <2 pips | Check log timestamps |

**Required Metrics** (Manual until tool available):
- [ ] **Feed Latency**: <5ms from LP (🔴 if >50ms)
- [ ] **Price Staleness**: <1s (🔴 if >5s, 🟡 if >2s)
- [ ] **Update Frequency**: Within expected range per pair
- [ ] **Spread**: Within thresholds per pair
- [ ] **No missing pairs**: All expected pairs publishing

**Alert Thresholds:**
- 🔴 **CRITICAL**: Market data feed disconnected (all pairs)
- 🔴 **CRITICAL**: Major pair (EUR/USD, GBP/USD, USD/JPY) stale >5s
- 🔴 **CRITICAL**: Feed latency >50ms
- 🟡 **WARNING**: Price staleness >2s
- 🟡 **WARNING**: Spread >5 pips on major pairs

**Future MCP Tool**: `check_market_data_health` (P0 priority to implement)

### 4.4 Position & Risk (Pre-Settlement) ⚠️

**Status**: ❌ **NO AUTOMATED MONITORING**

**Manual Check Required:**
```bash
# Check risk management service
ssh ppfxiapp1 'ps aux | grep -i "risk\|position"'

# Check position reports (if available)
ls -lt /integral/reports/positions/ | head -5

# Check for risk limit breaches in logs
grep -i "limit\|breach\|var" /integral/logs/risk/risk.log | tail -20
```

**Required Metrics** (Manual until tool available):
- [ ] **Net Position per Currency**: <$30M (🟡), <$50M (🔴)
- [ ] **Real-Time P&L**: Check for losses >$100k/minute (🔴)
- [ ] **VaR Utilization**: <80% (🟡), >150% (🔴)
- [ ] **Pre-Trade Risk Checks**: Latency <5ms (🔴 if >20ms)
- [ ] **Risk Check Bypass**: 0 instances (🔴 if any)

**Alert Thresholds:**
- 🔴 **CRITICAL**: VaR breach >150%
- 🔴 **CRITICAL**: Real-time P&L loss >$100k/minute
- 🔴 **CRITICAL**: Risk check bypassed or failed
- 🟡 **WARNING**: Net position >$30M for any currency
- 🟡 **WARNING**: VaR utilization >80%

**Future MCP Tool**: `check_position_risk` (P1 priority to implement)

### 4.5 Trading Volumes ⚠️

**Status**: ❌ **NO AUTOMATED MONITORING**

**Manual Check Required:**
```bash
# Check trading volume logs/reports
ls -lt /integral/reports/volume/ | head -5

# Query database for recent trades (if direct DB access allowed)
mysql -h ppfxidb1 -e "SELECT COUNT(*) as trades_last_hour FROM trades WHERE timestamp > NOW() - INTERVAL 1 HOUR"

# Check business metrics dashboard (if available)
```

**Required Metrics** (Manual until tool available):
- [ ] **Current Volume vs. Expected**: Check against daily average
- [ ] **Zero Volume Detection**: No trades for 10 min during market hours (🔴 CRITICAL)
- [ ] **Volume by Pair**: Major pairs trading actively
- [ ] **Volume by Customer**: No unusual patterns (5x normal = investigate)

**Alert Thresholds:**
- 🔴 **CRITICAL**: Zero volume for 10 minutes during market hours (08:00-22:00 GMT)
  - **This means trading is broken - immediate investigation required**
- 🟡 **WARNING**: Volume <50% of daily average during peak hours
- 🟢 **INFO**: Customer trading 5x normal volume (notify sales desk)

**Future MCP Tool**: `check_trading_volumes` (P1 priority to implement)

### 4.6 Compliance & Reporting ⚠️

**Status**: ❌ **NO AUTOMATED MONITORING**

**Manual Check Required:**
```bash
# Check trade reporting service status
ssh ppfxiapp1 'ps aux | grep -i "report\|mifid\|dodd"'

# Check for recent report submissions
ls -lt /integral/reports/regulatory/ | head -10

# Check for rejected reports
grep -i "reject\|error" /integral/logs/reporting/mifid.log | tail -20
```

**Required Metrics** (Manual until tool available):
- [ ] **Trade Reporting Lag**: <15 minutes (MiFID II requirement) (🔴 if >15min)
- [ ] **Report Rejection Rate**: <0.1% (🔴 if any rejections)
- [ ] **Missing Reports**: 0 (🔴 if any executed trades without reports)
- [ ] **Audit Trail Completeness**: All order modifications logged

**Alert Thresholds:**
- 🔴 **CRITICAL**: Trade reporting lag >15 minutes (regulatory breach)
- 🔴 **CRITICAL**: Report rejected by regulator
- 🔴 **CRITICAL**: Missing trade reports detected
- 🟡 **WARNING**: Reporting service showing errors

**Future MCP Tool**: `check_compliance_status` (P2 priority to implement)

---

## 5. Known Alert Patterns (5 min)

### 5.1 Expected Noise Baseline

**Using MCP Alert Intelligence:**
```bash
# Analyze recent alerts with AI-powered pattern detection
"Analyze alerts from the last hour across all regions, identify patterns and filter noise"
# Uses: analyze_alerts (provides 85% confidence noise detection)

# Query specific error family context
"Query alert context for error code CLB-XX-029"
# Uses: query_alert_context

# Triage specific service
"Triage LClobVS1 service with infrastructure awareness"
# Uses: triage_service
```

**Manual Review (Nagios/Zenoss):**
- Nagios: http://nagios.integral.com/nagios/
- Zenoss: http://zenoss.integral.com/
- Slack: `#fxcloudwatch-alert`

**Known Error Families** (8 families with patterns):

| Error Family | Component | Baseline | Noise Threshold | Action |
|--------------|-----------|----------|-----------------|--------|
| **CLB-XX-029** | CLOB matching | 10-30/10min (LDN) | 🔇 Normal if <80/10min | Monitor, likely noise |
| **UA-XX-008** | User Auth/Adapter | Varies by region | 🔇 Check baseline | Review if spike detected |
| **DB-XX-015** | Database replication | Occasional | 🔇 <5/hour | Investigate if persistent |
| **FCC-XX-008** | FCC component | Known pattern | 🔇 Normal | Monitor |
| **IOICLOB-XX-035** | IOI CLOB | Region-specific | 🔇 Expected | Monitor |
| **NW-XX-012** | Network | Rare | 🔴 Investigate | Network issue |
| **MQ-XX-045** | MQ queues | Occasional | 🔴 if sustained | Queue buildup |
| **JVM-XX-021** | JVM/Heap | Rare | 🔴 Immediate | Memory pressure |

**High-Chatter Services** (6 services with high alert volume):

| Service | Location | Baseline (alerts/10min) | Threshold | Notes |
|---------|----------|-------------------------|-----------|-------|
| **LClobVS1** | London CLOB | 10-30 | 🔴 if >80 | Price updates cause high alert volume |
| **ClbVS** | Multi-region | Similar to LClobVS1 | 🔴 if >80 | CLOB matching activity |
| **UA-GRP2-S3** | Singapore adapters | 5-15 | 🔴 if >50 | Adapter connection churn |
| **FXI-APP-POOL** | App connection pool | 2-10 | 🔴 if >30 | Connection pool cycling |
| **DB-REPL-LAG** | Cross-region DB | 1-5 | 🔴 if >20 | Network latency spikes |
| **MQ-CHAN-RETRY** | MQ channels | 0-5 | 🔴 if >15 | Channel reconnection |

### 5.2 Alert Volume Analysis

**MCP-Powered Analysis:**
```bash
# Get comprehensive alert analysis with AI insights
"Analyze last 2 hours of alerts: total volume, patterns, noise detection, regional distribution"
# Uses: analyze_alerts
# Returns: recent_alerts, patterns_detected, noisy_services, recommendations

# Expected output:
# - Total alerts: ~200 (varies by time of day)
# - Critical alerts: <5 (requiring immediate action)
# - Noise alerts: ~150 (85% confidence filtering)
# - Actionable alerts: ~45
# - Error families detected: List of patterns
# - High-chatter services: Services exceeding baseline
# - Regional pattern: Any region showing unusual activity
# - Recommendations: AI-powered next steps
```

**Manual Review Checklist:**
- [ ] Review `#fxcloudwatch-alert` Slack channel (last hour)
- [ ] Check Nagios dashboard for critical alerts
- [ ] Filter known noise patterns (CLB-XX-029, LClobVS1)
- [ ] Identify actionable alerts requiring investigation
- [ ] Note any regional patterns (one region showing more issues)

**Current Shift Metrics:**
- Total alerts (last hour): ________ (baseline varies by trading session)
- Critical alerts: ________ (expected: <5)
- Filtered noise alerts: ________ (use MCP analyze_alerts)
- Actionable alerts: ________ (requiring investigation)
- Error families detected: ________ (use MCP query_alert_context)
- Regional pattern: ________ (any region showing unusual activity)

---

## 6. Infrastructure Resource Monitoring (5 min)

### 6.1 Disk Space

**Automated Check (via MCP):**
```bash
# MCP provides disk usage per partition automatically
"Check disk space for all critical servers: ppfxidb1-3, ppfxiapp1-5, ppfxiclob1-5"
# Uses: check_server_health (includes disk_usage per partition)

# Returns: root_used_percent, data_used_percent, logs_used_percent, backup_used_percent
```

**Manual Check (Existing Scripts):**
```bash
# ✅ Existing capacity scripts
/integral/ops/scripts/capacity/disk-space-check-apps-servers.sh
/integral/ops/scripts/capacity/report-disk-usage.sh

# Manual check on key servers
ssh ppfxidb1 'df -h | grep -E "(data|logs|backup)"'
```

**Thresholds by Server Type:**
- [ ] **Database servers**: `/integral/data/mysql/` >30% free (🔴 if <20%)
- [ ] **App servers**: `/integral/logs/jboss/` >30% free (🔴 if <15%)
- [ ] **CLOB servers**: `/integral/clob/data/` >25% free (🔴 if <15%)
- [ ] **Backup directories**: Space available for next backup

### 6.2 Network Performance

**Manual Network Checks:**
```bash
# Cross-region latency (from section 2.2)
ping -c 20 npfxiapp1  # LDN -> NYC

# Packet loss check (CRITICAL)
ping -c 100 npfxiapp1 | grep "packet loss"

# Network errors on interfaces
ssh ppfxiapp1 'ifconfig | grep -E "errors|dropped"'

# Advanced tool if available
mtr -r -c 20 npfxiapp1  # MTR report for latency and jitter
```

**Thresholds:**
- [ ] Cross-region latency: Within thresholds (see section 2.2)
- [ ] **Packet loss: <0.1%** (🔴 if >0.5%)
- [ ] Jitter: <5ms (🔴 if >10ms)
- [ ] Interface errors: <10/min (🔴 if >100/min)

### 6.3 Disk I/O Performance

**Automated Check (via MCP):**
```bash
# MCP provides IOPS metrics
"Check disk IOPS for database and CLOB servers: ppfxidb1-3, ppfxiclob1-5"
# Uses: check_server_health (includes iops_read, iops_write, iops_await)

# Returns: read_iops, write_iops, await_ms
```

**Manual IOPS Check:**
```bash
# Run on database servers
ssh ppfxidb1 'iostat -x 5 3'

# Look for:
# - await time (should be <10ms for DB, <2ms for CLOB)
# - %util (should be <70%)
# - avgqu-sz (should be <5)
```

**Thresholds:**

**Database Servers** (SSD RAID 10):
- [ ] Await time: <10ms (🔴 if >20ms)
- [ ] I/O utilization: <70% (🔴 if >85%)
- [ ] Queue length: <5 (🔴 if >10)

**CLOB Servers** (NVMe SSD - Ultra-low latency required):
- [ ] **Await time: <2ms** (🔴 if >5ms)
- [ ] I/O utilization: <60% (🔴 if >80%)
- [ ] Queue length: <3 (🔴 if >8)

### 6.4 CPU & Memory

**Automated Check (via MCP):**
```bash
# MCP provides CPU and memory metrics
"Check CPU and memory for all servers in London region"
# Uses: check_server_health (includes cpu_usage_percent, memory_used_percent, swap_used_mb)

# Returns: cpu_percent, memory_percent, swap_usage
```

**Manual Resource Check:**
```bash
# ✅ Existing capacity script
/integral/ops/scripts/capacity/report-cpu.sh

# Manual checks
ssh ppfxidb1 'top -b -n 1 | head -20'
ssh ppfxidb1 'free -h'
ssh ppfxidb1 'vmstat 1 5'

# Check for swapping (CRITICAL if detected)
ssh ppfxidb1 'swapon -s'
```

**Thresholds (by server type):**
- [ ] **Database servers**: CPU <60% avg (🔴 if >85%), memory <80%, **0 swap**
- [ ] **App servers**: CPU <70% avg (🔴 if >90%), memory <85%, **0 swap**
- [ ] **CLOB servers**: CPU <75% avg (🔴 if >90%), memory <90%
- [ ] **⚠️ Swap usage: 0 MB across ALL servers** (🔴 CRITICAL if ANY swapping detected)

**Prometheus Queries (Resources):**
```promql
# CPU usage
100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)

# Memory usage
(node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) / node_memory_MemTotal_bytes * 100

# Swap usage (CRITICAL if >0)
node_memory_SwapTotal_bytes - node_memory_SwapFree_bytes
```

---

## 7. Recent Changes & Deployments (3 min)

### 7.1 Deployment Review

**Check Recent Activity:**
```bash
# SVN log for recent changes
cd /integral/config
svn log -l 5 -v

# Check deployment logs
ls -lht /integral/deploy/logs/ | head -10

# ✅ Existing deploy scripts (for reference)
ls /integral/ops/scripts/deploy/run-build-*.sh
ls /integral/ops/scripts/deploy/rsync*.sh
```

**Deployment Checklist:**
- [ ] Last deployment timestamp: __________ (check SVN log)
- [ ] Deployment status: Success / Failed (check logs)
- [ ] Post-deployment validation: Completed (verify services restarted)
- [ ] Rollback plan available if needed
- [ ] No errors in application logs post-deployment

### 7.2 Configuration Changes

**SVN Activity Review:**
```bash
# Recent config changes
cd /integral/config
svn log -l 5 -v

# Check for HAProxy config changes
svn diff -r PREV:HEAD haproxy/

# Validate HAProxy syntax if changed
ssh ldn-haproxy-1 'haproxy -c -f /etc/haproxy/haproxy.cfg'
```

**Configuration Checklist:**
- [ ] Review last 5 config changes in `/integral/config/`
- [ ] HAProxy config syntax validated (if changed)
- [ ] Database config changes reviewed
- [ ] No unauthorized changes detected
- [ ] Change tickets exist for all modifications

### 7.3 Scheduled Maintenance

**Sunday Restart Schedule:**
```bash
# ✅ Check Sunday restart schedule
ls /integral/ops/scripts/sundayrestart/

# Review planned restarts
cat /integral/ops/scripts/sundayrestart/README* 2>/dev/null
```

**Maintenance Windows:**
- [ ] Sunday maintenance window: 02:00-10:00 GMT (check for upcoming)
- [ ] Change freeze periods: Check team calendar/Confluence
- [ ] Upcoming scheduled work: __________ (note any planned changes)
- [ ] Pre-market validation: Sunday 19:00 GMT (before Monday open)

---

## 8. Shift Handoff Preparation (2 min)

### 8.1 Status Summary

**Overall Health:** 🟢 / 🟡 / 🔴

**Per-Region Status:**
- London (LDN): 🟢 / 🟡 / 🔴
- New York (NYC): 🟢 / 🟡 / 🔴
- Singapore (SG): 🟢 / 🟡 / 🔴
- Tokyo (TYO): 🟢 / 🟡 / 🔴

**Shift Metrics:**
- Total alerts reviewed: __________
- Critical alerts: __________ (expected: <5)
- Known noise filtered: __________ (use MCP analyze_alerts)
- Issues requiring follow-up: __________
- Deployments this shift: __________
- Configuration changes: __________

**Trading Operations Status:**
- ⚠️ FIX Sessions: __________ (manual check - no automation)
- ⚠️ OMS Health: __________ (manual check - no automation)
- ⚠️ Market Data: __________ (manual check - no automation)
- ⚠️ Trading Volume: __________ (manual check - no automation)

### 8.2 Handoff Items

**Document in `#apps-ops2` Slack:**

**Ongoing Investigations:**
```
[Document any active investigations with context and current status]
```

**Watch Items:**
```
[Servers or services near thresholds requiring monitoring]
Examples:
- ppfxidb2: Replication lag trending up (currently 4s, watch for >5s)
- spfxiclob5: CPU at 72% (below threshold but trending up)
```

**Pending Items:**
```
[Deployments, changes, or maintenance scheduled for next shift]
```

**Action Items:**
```
[Tasks carried forward that require completion]
```

**Notes for Next Shift:**
```
[Any additional context, unusual patterns, or important information]
```

---

## 9. Sign-Off Checklist

### 9.1 Infrastructure Verification

- [ ] All 4 production regions checked (LDN, NYC, SG, TYO)
- [ ] All regions: Servers responding, no critical Nagios alerts
- [ ] Cross-region connectivity: Latency within thresholds, <0.1% packet loss
- [ ] Critical services verified:
  - [ ] JBoss: Heap <80%, GC healthy, no deadlocks
  - [ ] Database: Replication lag within thresholds, all replicas running
  - [ ] HAProxy: All backends UP, sessions <80%
  - [ ] MQ: Queue managers running, channels connected, queues healthy
  - [ ] RabbitMQ: No partitions, no alarms, cluster healthy

### 9.2 Alert & Monitoring Verification

- [ ] Alert patterns reviewed using MCP analyze_alerts
- [ ] Known error families identified and filtered
- [ ] High-chatter services (LClobVS1, UA-GRP2-S3) within baseline
- [ ] Actionable alerts documented with follow-up plan
- [ ] No unexpected regional patterns

### 9.3 Resource Verification

- [ ] Disk space: >20% free on all critical servers
- [ ] CPU/Memory: Within thresholds by server type
- [ ] **Swap usage: 0 MB across all servers** (CRITICAL)
- [ ] Network: Latency and packet loss within thresholds
- [ ] IOPS: Await times within thresholds (DB <10ms, CLOB <2ms)

### 9.4 Trading Operations (Manual Checks)

- [ ] ⚠️ FIX sessions: Manually verified all LPs connected
- [ ] ⚠️ OMS: Manually verified order processing functional
- [ ] ⚠️ Market data: Manually verified price feeds active
- [ ] ⚠️ Trading volume: Verified trades occurring (no zero-volume period)
- [ ] ⚠️ Position/risk: No breach alerts in logs

### 9.5 Documentation & Handoff

- [ ] Recent changes reviewed (deployments, config)
- [ ] Scheduled maintenance noted
- [ ] Handoff notes documented in `#apps-ops2`
- [ ] Critical issues escalated if needed
- [ ] Action items assigned with owners

---

**Shift Engineer:** ________________________

**Date/Time:** ________________________

**Overall Status:** 🟢 / 🟡 / 🔴

**Trading Hours Active:** YES / NO (Current session: ________)

**Critical Issues:** ________________________

**Escalations:** ________________________

**Notes for Next Shift:**
```
[Document any important context, ongoing investigations, or items requiring attention]

Example:
- spfxidb3 showing higher than normal replication lag (12s) - monitoring
- LClobVS1 alert volume at upper end of baseline (28/10min) - normal for time of day
- Deployment scheduled for 02:00 GMT - verify post-deployment
- FIX session to HSBC had brief disconnect at 14:23 but recovered - monitor
```

---

## Quick Reference

### MCP Tools Available (19 tools)

**Infrastructure Monitoring (5):**
```bash
check_server_health       # CPU, memory, disk, IOPS, swap
check_jboss_health        # JVM heap, GC, threads, connections
check_database_health     # Replication, queries, InnoDB
check_haproxy_health      # Backends, sessions, response times
check_messaging_health    # MQ/RabbitMQ (if implemented)
```

**SSH Access (3):**
```bash
test_ssh_connection       # Verify SSH via gateway
execute_remote_command    # Run commands via multi-hop SSH
tail_remote_log          # View remote logs
```

**Alert Intelligence (4):**
```bash
analyze_alerts           # AI pattern detection, noise filtering
query_alert_context      # Error family lookup
triage_service           # Multi-source triage
ingest_slack_alerts      # Fetch from #fxcloudwatch-alert
```

**Infrastructure Knowledge (3):**
```bash
lookup_server_info       # Parse hostname (ppfxidb1 -> Production Primary FX Integral Database 1 London)
find_operations_scripts  # Search 2000+ SVN scripts
get_affected_servers     # Service blast radius
```

**Knowledge & Operations (4):**
```bash
search_knowledge         # RAG search (116 Confluence docs)
get_runbook             # Fetch runbooks
get_incident_history    # Historical incidents
shift_check             # Generate shift checklist
```

### Existing SVN Scripts

**JBoss:**
```bash
/integral/ops/scripts/jboss/check-server-caches.sh
/integral/ops/scripts/jboss/check-jdk-gc-memory.sh
/integral/ops/scripts/jboss/report-heap-usage.sh
/integral/ops/scripts/jboss/check-app-logsize.sh
```

**Capacity:**
```bash
/integral/ops/scripts/capacity/disk-space-check-apps-servers.sh
/integral/ops/scripts/capacity/report-disk-usage.sh
/integral/ops/scripts/capacity/report-cpu.sh
```

**MQ Series:**
```bash
/integral/ops/scripts/mqseries/check-mqm-queue-length.sh
/integral/ops/scripts/mqseries/check-mqm-channel-status-*.sh
```

**RabbitMQ:**
```bash
/integral/ops/scripts/rabbitmq/check-rabbitmq-status.sh
/integral/ops/scripts/rabbitmq/check-rabbitmq-errors.sh
```

**Deployment:**
```bash
/integral/ops/scripts/deploy/run-build-svn.sh
/integral/ops/scripts/deploy/rsync.sh
```

### SSH Multi-Hop Access

**Gateway Access:**
```bash
# Step 1: SSH to gateway (requires VPN)
ssh -p 2222 aguileras@GATEWAY_HOST

# Step 2: SSH to backup host
ssh backup

# Step 3: Elevate to root
sudo su

# Step 4: SSH to target server
ssh ppfxiapp1

# Execute command
df -h
```

**Legacy Algorithms** (for gateway):
```bash
# Gateway uses old SSH algorithms
-o KexAlgorithms=+diffie-hellman-group1-sha1
-o HostKeyAlgorithms=+ssh-rsa
```

### Monitoring Dashboards

**Infrastructure:**
- Nagios: http://nagios.integral.com/nagios/
- Zenoss: http://zenoss.integral.com/

**Prometheus (per region):**
- London: http://prometheus-ldn.integral.com:9090
- NYC: http://prometheus-nyc.integral.com:9090
- Singapore: http://prometheus-sg.integral.com:9090
- Tokyo: http://prometheus-tyo.integral.com:9090

**HAProxy Stats:**
- London: http://ldn-haproxy-1:8080/stats
- NYC: http://ny-haproxy-1:8080/stats
- Singapore: http://sg-haproxy-1:8080/stats
- Tokyo: http://tyo-haproxy-1:8080/stats

### Escalation

**Primary Contacts:**
- Production Issues: `ops-apps@integral.com`
- CLOB Alerts: `clob-alert@integral.com`
- Database Issues: `dba-team@integral.com`

**Escalation Scripts:**
```bash
# ✅ Raise alerts
/integral/ops/scripts/nagios/run-raise-nagios-alert.sh <severity> <component> <message>
/integral/ops/scripts/nagios/run-raise-zenoss-alert.sh <severity> <component> <message>
```

**On-Call:**
- Check PagerDuty rotation: https://integral.pagerduty.com/
- P0 (CRITICAL): Immediate response required
- P1 (HIGH): 15-minute response SLA
- P2 (MEDIUM): 1-hour response SLA

### Alert Priority Matrix

| Priority | Examples | Response Time |
|----------|----------|---------------|
| **P0** | All FIX down, Database master down, OMS down | <30 seconds - 1 minute |
| **P1** | Single LP down, High latency, Repl lag >90s | <5 minutes |
| **P2** | Disk >80%, Memory pressure, High alert volume | <30 minutes |

---

## Critical Gaps - Trading Operations Monitoring

⚠️ **The following 7 MCP tools are REQUIRED but DO NOT EXIST:**

1. **check_fix_sessions** (P0 - MOST CRITICAL)
2. **check_oms_health** (P0)
3. **check_market_data_health** (P0)
4. **check_position_risk** (P1)
5. **check_trading_volumes** (P1)
6. **check_clob_health** (P1 - enhanced CLOB monitoring)
7. **check_compliance_status** (P2)

**Until these tools are implemented, all trading operations checks must be performed manually.**

See **Section 4** for manual check procedures.

---

## Appendix A: Using MCP Vector Store for Operational Intelligence

**The MCP server maintains a comprehensive vector store with 1,545 servers and services indexed.**

### Available Collections

| Collection | Entries | Search Command |
|------------|---------|----------------|
| **Server Inventory** | 1,545 | `kb.search_inventory("query", region="NY")` |
| **Monitoring URLs** | 43 | `kb.search_monitoring_urls("Prometheus in London")` |
| **Confluence Docs** | 116 | `kb.search("query")` |
| **Operations Scripts** | Variable | `kb.search_operations_scripts("backup scripts")` |
| **Historical Alerts** | Variable | `kb.search_alerts("database errors")` |
| **OpsGenie Data** | Variable | `kb.search_opsgenie("payment failures")` |

### Practical Use Cases

#### 1. Find Infrastructure by Type
```python
from integral_sre.knowledge_base import KnowledgeBase
kb = KnowledgeBase()

# Find all MySQL databases
kb.search_inventory("MySQL databases", n_results=20)

# Find application servers in specific region
kb.search_inventory("JBoss application servers", region="LD4")

# Find backup infrastructure
kb.search_inventory("backup servers")
```

#### 2. Quick Dashboard Access
```python
# Find Prometheus for any region
kb.search_monitoring_urls("Prometheus in Singapore")

# Get Grafana dashboard
kb.search_monitoring_urls("Grafana London")

# Find CI/CD tools
kb.search_monitoring_urls("Jenkins")
```

#### 3. Incident Investigation
```python
# Search similar historical incidents (if OpsGenie ingested)
kb.search_opsgenie("database connection timeout", priority="P1")

# Find documentation
kb.search("database replication troubleshooting")

# Find similar past alerts
kb.search_alerts("high CPU database servers", filters={"region": "NY"})
```

#### 4. Server Discovery & Mapping
```python
# Find servers by service
results = kb.search_inventory("RabbitMQ messaging", service_category="messaging")

# Find servers by hostname pattern
results = kb.search_inventory("ppfxiapp")

# Find infrastructure by purpose
results = kb.search_inventory("load balancer HAProxy")
```

#### 5. Operations Script Discovery (NEW)
```python
# First, sync scripts from SVN working copy (one-time or periodic)
kb.sync_operations_scripts(
    script_path="/integral/ops/scripts",
    fallback_path="/path/to/local/scripts"  # If not on production server
)

# Then search for scripts by purpose
kb.search_operations_scripts("database backup scripts")
→ Returns: backup-db.sh, restore-db.sh with descriptions and usage

kb.search_operations_scripts("restart JBoss", category="jboss")
→ Returns: JBoss restart scripts with full paths

kb.search_operations_scripts("deploy automation", language="python")
→ Returns: Python deployment scripts only

# Find scripts for troubleshooting
kb.search_operations_scripts("HAProxy configuration")
→ Returns: HAProxy config scripts from network category
```

**Script Categories** (65+ categories available):
- restart, jboss, db, deploy, backup, nagios, monitoring
- haproxy, network, security, admin, audit, capacity
- fxi (373 FX Integral scripts), and more

**Metadata Extracted**:
- Script description (from comments)
- Functions defined in script
- Usage examples
- Dependencies (curl, jq, etc.)
- File size and last modified date

### MCP Tools Available

| Tool | Description | Example |
|------|-------------|---------|
| `ingest_monitoring_urls` | Sync monitoring URLs | One-time setup |
| `search_monitoring_urls_kb` | Search dashboards | "Find Grafana in production" |
| `sync_operations_scripts` | Sync SVN/Git scripts | "Sync scripts from /integral/ops/scripts" |
| `search_scripts` | Search operations scripts | "Find database backup scripts" |
| `ingest_opsgenie_data` | Sync OpsGenie incidents | "Ingest last 48 hours" |
| `search_opsgenie` | Search incidents | "Find database alerts P1" |
| `search_knowledge` | Search Confluence | "Database replication guide" |

### Quick Reference: Common Queries

**Finding Critical Infrastructure:**
```
"Find all MySQL databases in New York"
→ Returns: ppfximondb2, ppmisdb1, ppfxistdb2, ppmisstdb1

"Show me application servers in London"
→ Returns: lpapp003, lpapp013, lpapp024, lpapp049

"List backup servers"
→ Returns: backup, backup10g (NY region)

"Find Jenkins CI/CD infrastructure"
→ Returns: ppjenkvm001 (NY), tpjenkvm001 (TY3), ldnha1 (LD4), etc.
```

**Getting Monitoring URLs:**
```
"Get Prometheus URL for Tokyo"
→ Returns: http://data3.integral.com/graph

"Find Grafana dashboard for New York"
→ Returns: http://grafana.nyc.integral.com

"Get Kong Admin for London"
→ Returns: http://data8.integral.com/
```

**Finding Operations Scripts** (NEW):
```
"Sync operations scripts from /integral/ops/scripts"
→ Indexes all .sh, .py, .pl, .rb, .js files with metadata

"Find database backup scripts"
→ Returns: backup-db.sh, restore-db.sh (with descriptions and usage)

"Search for JBoss restart procedures"
→ Returns: JBoss restart scripts from restart/jboss categories

"Find deployment automation scripts in Python"
→ Returns: Python scripts from deploy category only

"Search for HAProxy configuration scripts"
→ Returns: HAProxy scripts from network/haproxy categories
```

### Vector Store Statistics

**Current Index Size:**
- **Server/Service Inventory**: 1,545 entries across 6 regions (NY, LD4, TY3, SG, UAT, DR)
- **Monitoring URLs**: 43 entries (regional dashboards + operations tools)
- **Confluence Documentation**: 116 pages
- **Operations Scripts**: Variable (depends on SVN sync - 65+ categories, 2000+ scripts available)
- **Smart Categorization**:
  - 8 server types (database, application_server, adapter, clob_server, etc.)
  - 9 service categories (database, web_server, application, messaging, etc.)
  - 65+ script categories (restart, jboss, db, deploy, backup, nagios, etc.)
  - 5 script languages (bash, python, perl, ruby, javascript)

**Update Frequency:**
- Inventory: Sync when infrastructure changes (`kb.sync_inventory_from_csv("docs/data")`)
- Monitoring URLs: Static, updated manually when new dashboards added
- **Operations Scripts**: Sync weekly or when scripts updated (`kb.sync_operations_scripts("/integral/ops/scripts")`)
- OpsGenie: Sync daily or after major incidents
- Confluence: Weekly sync recommended

---

**Document Version:** 6.2 - Operations Scripts Integration
**Last Updated:** 2025-11-03
**Owner:** SRE Team
**Review Cycle:** Monthly

**Changelog:**
- **v6.2** (2025-11-03): **Operations Scripts Integration**
  - ✅ Added operations scripts vector store collection (6th collection)
  - ✅ Added sync_operations_scripts and search_scripts MCP tools
  - ✅ Added Section 5 (Appendix A): Operations Script Discovery use case
  - ✅ Updated MCP tools count: 24 → 27 tools (23 production + 4 SSH WIP)
  - ✅ Updated Vector Store Statistics with scripts information
  - ✅ Added operations scripts examples to Quick Reference
  - ✅ Script categories: 65+ (restart, jboss, db, deploy, backup, etc.)
  - ✅ Script languages: 5 supported (bash, python, perl, ruby, javascript)
- **v6.1** (2025-11-03): **MAJOR UPDATE - Vector Store Integration**
  - ✅ Added comprehensive vector store integration (1,545 servers indexed)
  - ✅ Added Section 1.2.2: Using MCP Vector Store for Quick Lookups
  - ✅ Added Section 1.4: Quick Server Inventory Reference (actual server lists from vector store)
  - ✅ Added Appendix A: Using MCP Vector Store for Operational Intelligence
  - ✅ Integrated monitoring URLs from vector store (43 entries)
  - ✅ Updated MCP tools count: 19 → 24 tools
  - ✅ Added practical examples with real server names from inventory
  - ✅ Server inventory: NY (521), LD4 (295), TY3 (183), SG (212), UAT (316), DR (57)
- **v6.0** (2025-11-02): Integrated all 19 MCP tools, added trading operations section (manual checks), comprehensive Prometheus queries
- **v5.0** (2025-11-02): Referenced only existing scripts, added manual checks
- **v4.0**: Refined for senior SRE audience
- **v3.0**: Added comprehensive infrastructure monitoring
- **v2.0**: Integral-specific infrastructure
- **v1.0**: Initial template
