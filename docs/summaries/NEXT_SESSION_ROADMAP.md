# Next Session Roadmap - Dashboard Completion

**Current State**: Dashboard v0.6.0 with alignment fixed, but showing no metrics
**Goal**: Show all 507 Prometheus services with real metrics in k9s-style interface

---

## Priority 1: Fix Dashboard Data Display (30 min)

### Issue
Dashboard showing hostnames/regions only, no CPU/JVM/Load metrics

### Root Cause
- Querying old `server_inventory` collection (may be empty)
- Prometheus enrichment trying to match but failing
- `GetCriticalServers()` returns servers without service field populated

### Solution
**File**: `dashboard/ui/dashboard.go` line ~505

**Change 1**: Use GetMonitoredServices instead
```go
// OLD:
servers, err := toolsClient.GetCriticalServers()

// NEW:
servers, err := toolsClient.GetMonitoredServices(100)  // Top 100 by CPU
```

**Change 2**: Remove Prometheus enrichment loop (lines ~631-668)
```go
// DELETE THIS ENTIRE SECTION:
// Fetch Prometheus metrics for all regions and enrich servers
// ...
// (GetMonitoredServices already has the metrics!)
```

**Change 3**: Remove serverRisks fetching for now (can add back later)
```go
// Comment out for now (fix after main metrics working):
// serverRisks, _ := toolsClient.GetServerRisks(serverHostnames)
```

### Test
```bash
cd dashboard
go build -o integral-sre-dashboard
./integral-sre-dashboard
```

**Expected**: See 100 services sorted by CPU with real percentages

---

## Priority 2: Expand Prometheus Queries (1 hour)

### Add Database Metrics

**File**: `integral_sre/prometheus_live_metrics.py`

**Add to get_service_metrics()**:
```python
# Query 5: Oracle database metrics
oracle_query = 'oracledb_sessions_value{type="USER",status="ACTIVE"}'
oracle_results = self._query(prometheus_url, oracle_query)
for r in oracle_results:
    metric = r.get('metric', {})
    instance = metric.get('instance', '')
    ip = instance.split(':')[0] if instance else ''
    job = metric.get('job', '')

    # Extract DB name from job (e.g., "NY4GLOBAL_MIS_DW_exporter")
    db_name = job.replace('_exporter', '').replace('NY4GLOBAL_', '')

    services[db_name] = {
        'service_name': db_name,
        'instance': instance,
        'ip': ip,
        'server_type': 'oracle_database',
        'db_sessions': float(r['value'][1]),
    }

# Query 6: Oracle tablespace usage
tablespace_query = 'oracledb_tablespace_used_percent'
# ... similar pattern
```

### Add MySQL/PostgreSQL/MongoDB

Check for these exporters:
- `mysql_up`, `mysql_global_status_threads_connected`
- `pg_up`, `pg_stat_database_numbackends`
- `mongodb_up`, `mongodb_connections_current`

**Test each query**, add to module if data exists

---

## Priority 3: Show All 507 Services (1 hour)

### Current: Only shows 15
### Goal: Show all 507, scrollable, sortable

**File**: `dashboard/ui/dashboard.go`

**Change table height**:
```go
// In NewModel():
table.WithHeight(25),  // Was 10, increase to 25
```

**Add pagination**:
```go
type Model struct {
    // ... existing
    currentPage int
    pageSize    int  // 25
    totalServices int
}

// In Update() - handle PgUp/PgDn keys
case "pgup":
    m.currentPage = max(0, m.currentPage-1)
case "pgdn":
    maxPage = (m.totalServices / m.pageSize)
    m.currentPage = min(maxPage, m.currentPage+1)
```

**Show page indicator**:
```
Showing 1-25 of 507 services | Page 1/21
```

---

## Priority 4: Add Service Status Column (15 min)

**Query Prometheus `up` metric**:
```python
# In get_service_metrics():
# Query 7: Service up/down status
up_results = self._query(prometheus_url, 'up')
for r in up_results:
    # Match by instance IP
    # Add 'status': 'UP' or 'DOWN'
```

**Display**:
```
NAME              IP              CPU    STATUS
marketsignals1    10.10.181.17    100%   🔴 DOWN  <- if up==0
SUIGAPI1          10.10.181.33     41%   🟢 UP    <- if up==1
```

---

## Priority 5: K9s-Style Views (2 hours)

### View Switching

**Add to Model**:
```go
type ViewMode int
const (
    ViewServices ViewMode = iota
    ViewServers
    ViewIncidents
    ViewHealth
)

type Model struct {
    currentView ViewMode
    // ... tables for each view
}
```

**Handle keys 1-4**:
```go
case "1": m.currentView = ViewServices
case "2": m.currentView = ViewServers
case "3": m.currentView = ViewIncidents
case "4": m.currentView = ViewHealth
```

**Render different View()**:
```go
switch m.currentView {
case ViewServices:
    return m.renderServicesView()
case ViewServers:
    return m.renderServersView()
// ...
}
```

---

## Priority 6: Add Missing Collections Back (15 min)

### Re-sync Original Collections

**The data_server ingestion replaced some collections**

Run:
```bash
cd /Users/nomade/Documents/GitHub/gemini-sre-extension
poetry run python -m integral_sre.knowledge_base sync
```

This restores:
- server_inventory (from CSV with new IP extraction)
- confluence_docs (116 docs)
- ops_channel_messages (if not present)
- slack_messages (if not present)

---

## Code Changes Summary

### Files to Modify

1. **dashboard/ui/dashboard.go** (~3 changes):
   - Line 505: GetCriticalServers → GetMonitoredServices
   - Lines 631-668: Remove Prometheus enrichment loop
   - Line 437-507: Already fixed alignment ✅

2. **integral_sre/prometheus_live_metrics.py** (add queries):
   - Oracle database metrics
   - MySQL metrics (if exist)
   - Service `up` status metric
   - Expand from 4 queries → 8-10 queries

3. **dashboard/mcp/tools_client.go**:
   - GetMonitoredServices already added ✅
   - Just needs to be called

### Files to Create

4. **Next Session**: Implementation guide with exact code changes
5. **Documentation**: Prometheus metrics reference (all 3,239 metrics documented)

---

## Testing Plan

**Step 1**: Fix dashboard data (GetMonitoredServices)
- **Test**: See 100 services with CPU/JVM/Load
- **Time**: 5 min

**Step 2**: Add database queries
- **Test**: Oracle DW showing sessions, tablespace
- **Time**: 30 min

**Step 3**: Show all 507 services
- **Test**: Pagination working, can scroll through all
- **Time**: 30 min

**Step 4**: Add views
- **Test**: Press 1-4 to switch views
- **Time**: 1 hour

**Total**: ~2.5 hours to complete dashboard

---

## Prometheus Metrics Reference (To Document)

### Discovered Metric Categories

**HAProxy** (196 metrics):
- Backend health, sessions, response times
- 1,531 backends across all regions
- Labels: proxy (service name), instance (IP:port)

**JVM** (20 metrics):
- Heap usage, GC, threads, classes
- ~50 JVM applications monitored
- Labels: server_name, application

**Oracle** (107 metrics):
- Sessions (active, inactive, background, user)
- Tablespace usage (bytes, free, used percent)
- Process count, resource limits
- Wait times (administrative, application, commit)
- Labels: instance, job, tablespace, status, type

**System** (9 metrics):
- CPU usage (0-1, multiply by 100)
- Load average (1m, 5m, 15m)
- Labels: server_name, application, instance

**HTTP** (53 metrics):
- Request duration (buckets, count, sum)
- In-flight requests
- Cache hits
- Labels: vary by endpoint

**Kong** (varies):
- Memory usage
- API metrics
- Labels: service, route

**Total**: 3,239 unique metrics across 5 Prometheus instances

---

## Next Steps for MCP Tools

### Enhance Existing Tools

**1. get_live_service_metrics**:
- ✅ Currently: HAProxy, JVM, system
- ⏳ Add: Oracle, MySQL, service status
- ⏳ Add: Response times, error rates

**2. query_prometheus**:
- ✅ Working for custom queries
- ⏳ Add: Helper examples in docs
- ⏳ Add: Common query templates

**3. ingest_data_server**:
- ✅ Working for apps + hardware
- ⏳ Add: Scheduled daily refresh
- ⏳ Add: Explore sub-links (logs, capacity)

### New Tools to Add

**4. get_database_metrics(region)**:
- Oracle sessions, tablespace
- MySQL connections, queries
- Dedicated database monitoring

**5. get_haproxy_backends(region, proxy_pattern)**:
- Specific backend health
- Session counts
- Response times

**6. get_service_status(region)**:
- All services up/down status
- Recent state changes
- Uptime tracking

---

## Documentation Needs

### To Create

1. **PROMETHEUS_METRICS_REFERENCE.md**
   - All 3,239 metrics documented
   - Query examples for each category
   - Label schemes explained

2. **DATA_SERVER_GUIDE.md**
   - All available resources
   - Scraping schedule
   - API alternatives (if any)

3. **DASHBOARD_USER_GUIDE.md**
   - K9s-style keyboard shortcuts
   - View descriptions
   - Metric explanations

### To Update

4. **README.md**:
   - Tool count: 30 → 33
   - Vector entries: 5,480 → 7,421
   - Prometheus: 507 services
   - Dashboard: v0.6.0

5. **pyproject.toml**:
   - Version: 0.7.1 → 0.8.0
   - Add: beautifulsoup4 dependency

---

## Session Handoff

**What's Ready**:
- ✅ Prometheus integration (507 services discovered)
- ✅ Data Server scraping (1,941 entries ingested)
- ✅ 3 new MCP tools working
- ✅ Dashboard alignment fixed
- ✅ IP → hostname mapping working

**What's Broken**:
- ❌ Dashboard showing 0% metrics (needs GetMonitoredServices)
- ❌ Missing Oracle/MySQL in Prometheus queries
- ❌ Only showing 15 services (need all 507)

**Quick Fixes** (Next Session Start):
1. Change line 505 in dashboard.go
2. Remove lines 631-668 in dashboard.go
3. Rebuild and test
4. **5 minutes to working dashboard with real metrics!**

---

**Status**: Infrastructure discovered, tools built, ready for final integration! 🚀
