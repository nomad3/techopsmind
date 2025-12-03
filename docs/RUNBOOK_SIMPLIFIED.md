# Integral SRE - Daily Shift Runbook (Simplified)

**Purpose**: Manual shift procedures for on-call SRE engineers
**Duration**: 20-30 minutes
**Frequency**: Start of each shift (24/7 operations)
**Coverage**: All 6 datacenters, 1,122 servers

---

## Infrastructure Overview

**Total**: 1,122 servers across 6 datacenters

| Datacenter | Type | Servers | Critical Components |
|------------|------|---------|---------------------|
| 🇺🇸 **NY (New York)** | Primary Production | 402 | 23 DBs, 2 JBoss, 119 Adapters, 2 CLOB |
| 🇬🇧 **LD4 (London)** | Primary Production | 215 | 12 DBs, 55 Apps, 17 Adapters, 2 CLOB |
| 🇯🇵 **TY3 (Tokyo)** | Production | 132 | 6 DBs, 22 Apps, 3 Adapters, 1 CLOB |
| 🇸🇬 **SG (Singapore)** | Production | 146 | 6 DBs, 25 Adapters |
| 🧪 **UAT** | Testing | 193 | 7 DBs, 2 Apps, 31 Adapters |
| 🔄 **DR** | Disaster Recovery | 34 | 3 DBs, 7 Apps |

**Priority Order**: NY → LD4 → SG → TY3 → UAT → DR

---

## Prerequisites

- [ ] VPN connected
- [ ] SSH access configured: `ssh -p 2222 aguileras@GATEWAY_HOST`
- [ ] Nagios dashboard accessible: http://nynagios.integral.com/nagios/
- [ ] Access to Slack channels: #fxcloudwatch-alert, #apps-ops2

---

## 1. Pre-Shift Review (5 min)

### 1.1 Check Handoff Notes
- [ ] Read #apps-ops2 for previous shift notes
- [ ] Review #fxcloudwatch-alert for overnight alerts
- [ ] Check for ongoing incidents or investigations

### 1.2 Verify Access
```bash
# Test VPN and gateway
ping -c 3 GATEWAY_HOST

# Test SSH gateway
ssh -p 2222 aguileras@GATEWAY_HOST 'hostname'
# Expected: nycgateway1 or similar
```

---

## 2. Critical Infrastructure Health Checks (15 min)

### 2.1 Database Servers - HIGHEST PRIORITY

**Critical Databases** (check these first):

**New York**:
```bash
# SSH to gateway
ssh -p 2222 aguileras@GATEWAY_HOST

# From gateway, check databases
for db in ppfximondb2 ppmisdb1 ppfxistdb2; do
  echo "=== Checking $db ==="
  ssh $db "hostname; uptime; df -h / | tail -1; free -m | grep Mem"
done
```

**London**:
```bash
for db in lpfxianldb1 lpfxistdb1; do
  echo "=== Checking $db ==="
  ssh $db "hostname; uptime; df -h / | tail -1; free -m | grep Mem"
done
```

**Check Replication Status**:
```bash
# On any database server
mysql -e "SHOW SLAVE STATUS\G" | grep -E "Slave_IO_Running|Slave_SQL_Running|Seconds_Behind_Master"

# Expected:
# Slave_IO_Running: Yes
# Slave_SQL_Running: Yes
# Seconds_Behind_Master: <5 (local), <90 (cross-region)
```

**Thresholds**:
- 🟢 **OK**: Replication lag <5s (local), <90s (cross-region)
- 🟡 **WARNING**: Lag 5-60s (local), 90-120s (cross-region)
- 🔴 **CRITICAL**: Lag >60s (local), >120s (cross-region), or replication stopped

### 2.2 Application Servers (JBoss)

**Critical App Servers**:

**New York**:
```bash
# Check JBoss processes
for app in ppfxiapp4 ppfxiapp9; do
  echo "=== Checking $app ==="
  ssh $app "ps aux | grep java | grep -v grep | wc -l"
  ssh $app "uptime; free -m | grep Mem"
done
```

**London**:
```bash
for app in lpapp003 lpapp013 lpapp024; do
  echo "=== Checking $app ==="
  ssh $app "ps aux | grep java | grep -v grep | wc -l"
  ssh $app "uptime; free -m | grep Mem"
done
```

**Check JVM Heap**:
```bash
# On application server
jstat -gc <PID> | tail -1

# Or check JBoss logs for heap warnings
tail -100 /integral/logs/jboss/server.log | grep -i "heap\|memory\|OutOfMemory"
```

**Thresholds**:
- 🟢 **OK**: Heap <80%, Full GC <1/hour
- 🟡 **WARNING**: Heap 80-90%, Full GC 1-3/hour
- 🔴 **CRITICAL**: Heap >90%, Full GC >3/hour, OutOfMemory errors

### 2.3 Load Balancers (HAProxy)

**Check HAProxy Status**:
```bash
# On HAProxy servers
for lb in ldnha1 pphaproxy1; do
  echo "=== Checking $lb ==="
  ssh $lb "systemctl status haproxy | grep Active"
  ssh $lb "echo 'show stat' | socat stdio /var/run/haproxy.sock | grep -v '^#' | head -10"
done
```

**Check Backend Health**:
```bash
# Via HAProxy stats page (if web accessible)
curl -s http://ldnha1:8080/haproxy?stats | grep -i "down\|maint"

# Or via socket
echo "show stat" | socat stdio /var/run/haproxy.sock | awk -F',' '{if ($18 != "UP") print $1, $2, $18}'
```

**Thresholds**:
- 🟢 **OK**: All backends UP, session utilization <80%
- 🟡 **WARNING**: 1-2 backends DOWN (non-critical), session 80-90%
- 🔴 **CRITICAL**: Multiple backends DOWN, session >90%

### 2.4 Backup Servers

**Check Backup Infrastructure**:
```bash
# Check backup servers
for backup in backup backup10g; do
  echo "=== Checking $backup ==="
  ssh $backup "hostname; uptime; df -h | grep -v tmpfs"
  ssh $backup "systemctl status httpd | grep Active"
done
```

**Verify Backup Jobs**:
```bash
# Check for recent backups (adjust path as needed)
ssh backup "ls -lth /backups/ | head -20"

# Check backup logs
ssh backup "tail -50 /var/log/backup.log | grep -i error"
```

**Thresholds**:
- 🟢 **OK**: Backups completed <24h ago, no errors
- 🟡 **WARNING**: Last backup 24-48h old
- 🔴 **CRITICAL**: No backup >48h, backup job failed

---

## 3. Monitoring Dashboard Checks (5 min)

### 3.1 Nagios

**URL**: http://nynagios.integral.com/nagios/ (NY) or http://lpnagios.integral.com/nagios/ (London)

**Check**:
- [ ] No CRITICAL alerts (red)
- [ ] Review WARNING alerts (yellow) - determine if action needed
- [ ] Verify all hosts are UP

**High-Chatter Services** (known noisy, 🟢 OK if within baseline):
- **LClobVS1**: 10-30 alerts per 10 minutes is NORMAL
- **UA-GRP2-S3**: Occasional connection timeouts expected
- **ClbVS**: Minor latency spikes normal during trading hours

### 3.2 Prometheus (Per Region)

**URLs**:
- **NY4**: http://data1.integral.com/graph
- **LD4**: http://data4.integral.com/graph
- **TY3**: http://data3.integral.com/graph
- **SG**: http://prometheus.sg.integral.com/graph

**Check**:
- [ ] No firing alerts (red)
- [ ] All targets UP (status page)
- [ ] No metric gaps (scrape failures)

**Quick Prometheus Queries**:
```
# CPU usage across infrastructure
node_cpu_seconds_total{instance=~"ppfxi.*"}

# Memory usage
node_memory_MemAvailable_bytes{instance=~"ppfxi.*"} / node_memory_MemTotal_bytes * 100

# Database replication lag
mysql_slave_status_seconds_behind_master

# JBoss heap usage
jvm_memory_used_bytes{area="heap"} / jvm_memory_max_bytes{area="heap"} * 100
```

### 3.3 Grafana Dashboards

**URLs**:
- **NY**: http://grafana.nyc.integral.com
- **LD4**: http://grafana.ldn.integral.com
- **TY3**: http://grafana.tyo.integral.com
- **SG**: http://grafana.sg.integral.com

**Check**:
- [ ] Review FX trading volume dashboard
- [ ] Check infrastructure health dashboard
- [ ] Verify no panels showing "No data"

---

## 4. Alert Review (5 min)

### 4.1 Slack Alerts

**Channel**: #fxcloudwatch-alert

**Review**:
- [ ] Any CRITICAL alerts in last 8 hours?
- [ ] Repeated alerts from same service? (pattern detection)
- [ ] High volume alerts? (>50 in 10 minutes = investigate)

**Action**:
- CRITICAL alerts → Investigate immediately
- Repeated alerts → Check if known issue or new problem
- High volume → May indicate infrastructure-wide issue

### 4.2 Alert Patterns (Known Issues - OK if within baseline)

| Alert Code | Service | Baseline | Action |
|------------|---------|----------|--------|
| CLB-XX-029 | LClobVS1 | 10-30/10min | 🟢 Normal, ignore if <80/10min |
| UA-XX-008 | UA-GRP2-S3 | 5-15/10min | 🟢 Normal connection timeouts |
| FCC-XX-008 | FCC services | Occasional | 🟢 Normal during trading hours |

**Investigation Needed If**:
- Alert rate suddenly >3x baseline
- New alert code not seen before
- Alerts outside trading hours (22:00-08:00 GMT)

---

## 5. All Datacenters - Comprehensive Checks

**Total Infrastructure**: 1,122 running servers across 6 datacenters

### 5.1 New York (NY) - PRIMARY PRODUCTION (402 servers)

**Critical Databases** (23 servers):
```bash
# Primary FX databases
for db in ppfxidb1 ppfximondb2 ppfxistdb1 ppfxistdb2 ppfxistdb3 ppmisdb1 ppmisstdb1; do
  echo "=== $db ==="
  ssh $db "hostname; uptime; df -h / | tail -1; free -m | grep Mem"
  ssh $db "mysql -e 'SHOW SLAVE STATUS\G' | grep -E 'Running|Behind_Master'" 2>/dev/null
done

# Other critical DBs
for db in ppfxianldb1 ppfxianlstdb1 ppfxiarchdb1 pptruefx1; do
  ssh $db "hostname; uptime; df -h / | tail -1"
done
```

**Application Servers** (2 JBoss servers):
```bash
for app in ppfxiapp4 ppfxiapp9; do
  echo "=== $app ==="
  ssh $app "ps aux | grep java | grep -v grep | wc -l"
  ssh $app "uptime; free -m | grep Mem"
  ssh $app "tail -50 /integral/logs/jboss/server.log | grep -i error | tail -5"
done
```

**FX Adapters** (119 servers - check samples):
```bash
# Check first 10 as samples
for adp in ppfxiadp{101..110}; do
  status=$(ssh -o ConnectTimeout=3 $adp "echo UP" 2>/dev/null || echo "DOWN")
  echo "$adp: $status"
done

# If issues found, expand check to more adapters
# Full range: ppfxiadp{101..219}
```

**CLOB Servers** (2 servers):
```bash
for clob in ppclob02 ppclob03; do
  echo "=== $clob ==="
  ssh $clob "iostat -x 5 2 | grep nvme | tail -1"  # Check IOPS await <2ms
  ssh $clob "df -h / | tail -1; free -m | grep Mem"
done
```

**Backup Infrastructure** (2 servers):
```bash
for backup in backup backup10g; do
  echo "=== $backup ==="
  ssh $backup "df -h | grep -v tmpfs; systemctl status httpd | grep Active"
  ssh $backup "ls -lth /backups/ | head -5"
done
```

### 5.2 London (LD4) - PRIMARY PRODUCTION (215 servers)

**Critical Databases** (12 servers):
```bash
# FX databases
for db in lpfxidb1 lpfxianldb1 lpnyanldb1 lpfxistdb1 lpfxistdb2; do
  echo "=== $db ==="
  ssh $db "hostname; uptime; df -h / | tail -1"
  ssh $db "mysql -e 'SHOW SLAVE STATUS\G' | grep Seconds_Behind_Master" 2>/dev/null
done

# Other critical DBs
for db in lpcw001 lpfxinystdb1 lpmongo004; do
  ssh $db "hostname; uptime; df -h / | tail -1"
done
```

**Application Servers** (55 servers - check critical):
```bash
# Key application servers (first 10)
for app in lpapp{001..010}; do
  status=$(ssh -o ConnectTimeout=3 $app "echo UP" 2>/dev/null || echo "DOWN")
  jboss=$(ssh -o ConnectTimeout=3 $app "ps aux | grep java | wc -l" 2>/dev/null || echo "0")
  echo "$app: $status (JBoss processes: $jboss)"
done

# If all OK, spot-check a few more
for app in lpapp{022..030}; do
  status=$(ssh -o ConnectTimeout=3 $app "echo UP" 2>/dev/null || echo "DOWN")
  echo "$app: $status"
done

# Full range available: lpapp{001..071}
```

**Adapters** (17 servers):
```bash
for adp in lpadp{001..018}; do
  status=$(ssh -o ConnectTimeout=3 $adp "echo UP" 2>/dev/null || echo "DOWN")
  echo "$adp: $status"
done
```

**CLOB Servers** (2 servers):
```bash
for clob in lpclob01 lpclob02; do
  echo "=== $clob ==="
  ssh $clob "iostat -x 5 2 | tail -1; df -h / | tail -1"
done
```

**Load Balancers/RabbitMQ** (2 servers):
```bash
for rabbit in lprabbit001 lprabbit002; do
  echo "=== $rabbit ==="
  ssh $rabbit "systemctl status rabbitmq-server | grep Active"
  ssh $rabbit "rabbitmqctl cluster_status | grep running_nodes"
done
```

### 5.3 Tokyo (TY3) - PRODUCTION (132 servers)

**Critical Databases** (6 servers):
```bash
# FX databases
for db in tpfxidb1 tpfxistdb1 tpcw001; do
  echo "=== $db ==="
  ssh $db "hostname; uptime; df -h / | tail -1"
  ssh $db "mysql -e 'SHOW SLAVE STATUS\G' | grep Seconds_Behind_Master" 2>/dev/null
done

# Application DBs
for db in tpapp024 tpapp034 tpapp035; do
  ssh $db "hostname; uptime; df -h / | tail -1"
done
```

**Application Servers** (22 servers - check samples):
```bash
# Check first 10 application servers
for app in tpapp{001..010}; do
  status=$(ssh -o ConnectTimeout=3 $app "echo UP" 2>/dev/null || echo "DOWN")
  echo "$app: $status"
done

# Full range: tpapp{001..035} if deeper checks needed
```

**Adapters** (3 servers):
```bash
for adp in tpadp001 tpadp002 tpadp003; do
  echo "=== $adp ==="
  ssh $adp "hostname; uptime; df -h / | tail -1"
done
```

**CLOB Server** (1 server):
```bash
echo "=== tpclob001 ==="
ssh tpclob001 "iostat -x 5 2 | tail -1"
ssh tpclob001 "df -h / | tail -1; free -m | grep Mem"
```

**CI/CD Infrastructure**:
```bash
echo "=== tpjenkvm001 (Jenkins) ==="
ssh tpjenkvm001 "systemctl status jenkins | grep Active"
ssh tpjenkvm001 "df -h / | tail -1"
```

**Load Balancers/RabbitMQ** (2 servers):
```bash
for rabbit in tprabbit001 tprabbit002; do
  ssh $rabbit "systemctl status rabbitmq-server | grep Active"
done
```

### 5.4 Singapore (SG) - PRODUCTION (146 servers)

**Critical Databases** (6 servers):
```bash
# FX databases
for db in sgfxidb1 sgfxistdb1; do
  echo "=== $db ==="
  ssh $db "hostname; uptime; df -h / | tail -1"
  ssh $db "mysql -e 'SHOW SLAVE STATUS\G' | grep Seconds_Behind_Master" 2>/dev/null
done

# Gateway/Infrastructure
for gw in sggw001 sggw002 sg-repo; do
  ssh $gw "hostname; uptime; df -h / | tail -1"
done
```

**Adapters** (25 servers - FX Integral Adapters):
```bash
# Check all 9 FX adapters
for adp in sgfxiadp{1..9}; do
  status=$(ssh -o ConnectTimeout=3 $adp "echo UP" 2>/dev/null || echo "DOWN")
  echo "$adp: $status"
done
```

**Backup**:
```bash
echo "=== sgbackup ==="
ssh sgbackup "df -h / | tail -1; uptime"
ssh sgbackup "ls -lth /backups/ | head -5" 2>/dev/null
```

### 5.5 UAT Environment (193 servers)

**Critical Databases** (7 servers):
```bash
for db in mvfxidb1 mvfxidb2 mvfxidwdb1 mvfximon2 mvcw01 mvcw02; do
  echo "=== $db ==="
  ssh $db "hostname; uptime; df -h / | tail -1"
  ssh $db "mysql -e 'SELECT 1' && echo 'MySQL OK'" 2>/dev/null
done
```

**Application Servers** (2 JBoss servers):
```bash
for app in mvfxiapp1 mvfxiapp2; do
  echo "=== $app ==="
  ssh $app "ps aux | grep java | wc -l"
  ssh $app "uptime; free -m | grep Mem"
done
```

**Adapters** (31 servers - check samples):
```bash
# Check first 8 adapters
for adp in mvfxiadp{1..8}; do
  status=$(ssh -o ConnectTimeout=3 $adp "echo UP" 2>/dev/null || echo "DOWN")
  echo "$adp: $status"
done

# Full range: mvfxiadp{1..33} if issues detected
```

**CI/CD Infrastructure** (2 Jenkins servers):
```bash
for jenkins in mvfxiadp43 cujenkvm01; do
  echo "=== $jenkins ==="
  ssh $jenkins "systemctl status jenkins | grep Active" 2>/dev/null
  ssh $jenkins "df -h / | tail -1"
done
```

**Load Balancers/RabbitMQ** (2 servers):
```bash
for rabbit in mvrabbit001 mvrabbit002; do
  echo "=== $rabbit ==="
  ssh $rabbit "systemctl status rabbitmq-server | grep Active"
done
```

**Backup**:
```bash
echo "=== mvbackup1 ==="
ssh mvbackup1 "df -h / | tail -1; uptime"
```

### 5.6 DR (Disaster Recovery) - (34 servers)

**Databases** (3 servers):
```bash
for db in drdwdb1 drinfra2 drinfra4; do
  echo "=== $db ==="
  ssh $db "hostname; uptime; df -h / | tail -1"
done
```

**Application Servers** (7 servers):
```bash
# DR application servers
for app in drapp{001..008}; do
  status=$(ssh -o ConnectTimeout=3 $app "echo UP" 2>/dev/null || echo "DOWN")
  echo "$app: $status"
done
```

**Load Balancer**:
```bash
echo "=== drrabbit001 (RabbitMQ) ==="
ssh drrabbit001 "systemctl status rabbitmq-server | grep Active"
```

---

## 6. Trading Hours Awareness

**Current Session** (adjust monitoring based on time):

| Session | Hours (GMT) | Monitoring Level |
|---------|-------------|------------------|
| 🇯🇵 Tokyo | 00:00-09:00 | Active if in session |
| 🇸🇬 Singapore | 01:00-10:00 | Active if in session |
| 🇬🇧 London | 08:00-17:00 | **Highest priority** |
| 🇺🇸 New York | 13:00-22:00 | High priority |

**Monitoring Guidelines**:
- **During trading hours**: Zero tolerance for downtime, aggressive alerting
- **After hours (22:00-08:00 GMT)**: Relaxed thresholds, maintenance allowed
- **Overlap (13:00-17:00 GMT)**: Peak volume, extra monitoring required

---

## 7. Common Issues & Quick Fixes

### 7.1 Database Replication Lag

**Check**:
```bash
ssh ppfxidb1 "mysql -e 'SHOW SLAVE STATUS\G' | grep Seconds_Behind_Master"
```

**If lag >60s**:
```bash
# 1. Check if master is slow
ssh ppfxidb1 "mysql -e 'SHOW PROCESSLIST' | head -20"

# 2. Check network connectivity
ping -c 5 <master_host>

# 3. Check slave threads running
mysql -e 'SHOW SLAVE STATUS\G' | grep -E "Slave_IO_Running|Slave_SQL_Running"
```

**Escalate if**: Both threads running but lag increasing

### 7.2 High JVM Heap

**Check**:
```bash
ssh ppfxiapp1 "jstat -gc <PID> 1000 5"
```

**If heap >85%**:
```bash
# 1. Check for heap dumps
ls -lth /integral/dumps/ | head -5

# 2. Check for memory leaks in logs
tail -200 /integral/logs/jboss/server.log | grep -i "memory\|heap"

# 3. Consider heap dump for analysis
jmap -dump:format=b,file=/integral/dumps/heap_$(date +%Y%m%d_%H%M).hprof <PID>
```

**Escalate if**: Heap increasing continuously, Full GC >3/hour

### 7.3 High CPU

**Check**:
```bash
ssh <server> "top -bn1 | head -20"
```

**If CPU >80%**:
```bash
# 1. Identify top processes
ssh <server> "ps aux --sort=-%cpu | head -10"

# 2. Check for runaway processes
ssh <server> "ps aux | grep -E 'D|Z' | grep -v grep"

# 3. Check load average
ssh <server> "uptime"
```

**Escalate if**: Load average >number of CPU cores, unknown processes consuming CPU

### 7.4 Disk Space

**Check**:
```bash
# Check all critical servers
for server in ppfxidb1 ppfxiapp1 npfxidb1; do
  echo "=== $server ==="
  ssh $server "df -h | grep -vE 'tmpfs|devtmpfs' | awk '\$5+0 > 80 {print}'"
done
```

**If disk >85%**:
```bash
# 1. Find large files/directories
ssh $server "du -sh /integral/* | sort -rh | head -10"

# 2. Check log sizes
ssh $server "du -sh /integral/logs/* | sort -rh | head -10"

# 3. Clean old logs (with caution)
# ssh $server "find /integral/logs -name '*.log.*' -mtime +30 -delete"
```

---

## 8. Service-Specific Checks

### 8.1 CI/CD (Jenkins)

**Check Jenkins Health**:
```bash
# New York
ssh ppjenkvm001 "systemctl status jenkins | grep Active; df -h / | tail -1"

# London
ssh ldnha1 "systemctl status jenkins | grep Active"

# Tokyo
ssh tpjenkvm001 "systemctl status jenkins | grep Active"
```

**Jenkins URLs**:
- NY: http://nyjenkin.integral.com/
- LD4: http://ldnjenkin.integral.com/
- TY3: http://tyojenkin.integral.com/

**Check**:
- [ ] Jenkins service running
- [ ] No failed builds in last 4 hours
- [ ] Disk space <80%

### 8.2 Backup Infrastructure

**Daily Backup Verification**:
```bash
# Check backup server
ssh backup10g "hostname; df -h; systemctl status httpd | grep Active"

# Check for today's backups
ssh backup10g "ls -lth /backups/ | head -20 | grep $(date +%Y-%m-%d)"

# Verify backup job status
ssh backup10g "tail -50 /var/log/backup.log"
```

**Thresholds**:
- 🟢 **OK**: Today's backup exists, no errors in log
- 🟡 **WARNING**: Backup from yesterday only
- 🔴 **CRITICAL**: No backup in 48h, errors in backup log

---

## 9. Quick Health Check Script (All Datacenters)

**Create this script for rapid checks across all 6 datacenters**:

```bash
#!/bin/bash
# quick-health-check-all.sh
# Comprehensive health check for all datacenters

echo "======================================================================"
echo "INTEGRAL INFRASTRUCTURE HEALTH CHECK - ALL DATACENTERS"
echo "Time: $(date)"
echo "======================================================================"

# Function to check server
check_server() {
  local server=$1
  local type=$2
  status=$(ssh -o ConnectTimeout=3 $server "echo 'UP'" 2>/dev/null || echo "DOWN")
  echo "  $server ($type): $status"
}

# === NEW YORK (NY) - 402 servers ===
echo ""
echo "[NY - NEW YORK] Primary Production"
echo "----------------------------------------------------------------------"
echo "Databases (checking 7 critical):"
for db in ppfxidb1 ppfximondb2 ppfxistdb1 ppfxistdb2 ppfxistdb3 ppmisdb1 ppmisstdb1; do
  check_server $db "DB"
done

echo ""
echo "Applications (JBoss):"
for app in ppfxiapp4 ppfxiapp9; do
  status=$(ssh -o ConnectTimeout=3 $app "echo 'UP'" 2>/dev/null || echo "DOWN")
  jboss=$(ssh -o ConnectTimeout=3 $app "ps aux | grep java | grep -v grep | wc -l" 2>/dev/null || echo "0")
  echo "  $app (JBoss): $status - $jboss processes"
done

echo ""
echo "CLOB Servers:"
for clob in ppclob02 ppclob03; do
  check_server $clob "CLOB"
done

echo ""
echo "Backup Infrastructure:"
for backup in backup backup10g; do
  check_server $backup "Backup"
done

# === LONDON (LD4) - 215 servers ===
echo ""
echo "[LD4 - LONDON] Primary Production"
echo "----------------------------------------------------------------------"
echo "Databases (checking 5 critical):"
for db in lpfxidb1 lpfxianldb1 lpnyanldb1 lpfxistdb1 lpfxistdb2; do
  check_server $db "DB"
done

echo ""
echo "Applications (checking first 5):"
for app in lpapp{001..005}; do
  status=$(ssh -o ConnectTimeout=3 $app "echo 'UP'" 2>/dev/null || echo "DOWN")
  echo "  $app: $status"
done

echo ""
echo "CLOB Servers:"
for clob in lpclob01 lpclob02; do
  check_server $clob "CLOB"
done

echo ""
echo "RabbitMQ:"
for rabbit in lprabbit001 lprabbit002; do
  status=$(ssh -o ConnectTimeout=3 $rabbit "systemctl is-active rabbitmq-server" 2>/dev/null || echo "DOWN")
  echo "  $rabbit: $status"
done

# === TOKYO (TY3) - 132 servers ===
echo ""
echo "[TY3 - TOKYO] Production"
echo "----------------------------------------------------------------------"
echo "Databases:"
for db in tpfxidb1 tpfxistdb1 tpcw001; do
  check_server $db "DB"
done

echo ""
echo "CLOB:"
check_server tpclob001 "CLOB"

echo ""
echo "Jenkins:"
status=$(ssh -o ConnectTimeout=3 tpjenkvm001 "systemctl is-active jenkins" 2>/dev/null || echo "DOWN")
echo "  tpjenkvm001: $status"

# === SINGAPORE (SG) - 146 servers ===
echo ""
echo "[SG - SINGAPORE] Production"
echo "----------------------------------------------------------------------"
echo "Databases:"
for db in sgfxidb1 sgfxistdb1; do
  check_server $db "DB"
done

echo ""
echo "Gateways:"
for gw in sggw001 sggw002; do
  check_server $gw "Gateway"
done

echo ""
echo "Backup:"
check_server sgbackup "Backup"

# === UAT - 193 servers ===
echo ""
echo "[UAT - USER ACCEPTANCE TESTING]"
echo "----------------------------------------------------------------------"
echo "Databases:"
for db in mvfxidb1 mvfxidb2 mvcw01 mvcw02; do
  check_server $db "DB"
done

echo ""
echo "Applications:"
for app in mvfxiapp1 mvfxiapp2; do
  status=$(ssh -o ConnectTimeout=3 $app "echo 'UP'" 2>/dev/null || echo "DOWN")
  echo "  $app: $status"
done

echo ""
echo "Jenkins:"
for jenkins in mvfxiadp43 cujenkvm01; do
  status=$(ssh -o ConnectTimeout=3 $jenkins "systemctl is-active jenkins" 2>/dev/null || echo "DOWN")
  echo "  $jenkins: $status"
done

# === DR - 34 servers ===
echo ""
echo "[DR - DISASTER RECOVERY]"
echo "----------------------------------------------------------------------"
echo "Databases:"
for db in drdwdb1 drinfra2 drinfra4; do
  check_server $db "DB"
done

echo ""
echo "Applications:"
for app in drapp{001..003}; do  # Check first 3
  check_server $app "App"
done

# === SUMMARY ===
echo ""
echo "======================================================================"
echo "SUMMARY"
echo "======================================================================"
echo "Total Datacenters Checked: 6"
echo "  - NY (Primary Production): 402 servers"
echo "  - LD4 (Primary Production): 215 servers"
echo "  - TY3 (Production): 132 servers"
echo "  - SG (Production): 146 servers"
echo "  - UAT: 193 servers"
echo "  - DR: 34 servers"
echo "Total Running Servers: 1,122"
echo ""
echo "For detailed checks, see sections 5.1-5.6"
echo "======================================================================"
```

**Usage**:
```bash
chmod +x quick-health-check.sh
./quick-health-check.sh
```

---

## 10. Shift Handoff Checklist

### Before Ending Shift:

- [ ] **Document Incidents**: List all issues handled during shift
- [ ] **Open Issues**: Note any unresolved problems
- [ ] **Action Items**: List what next shift should monitor
- [ ] **Updates**: Document any changes made (deployments, config changes)
- [ ] **Slack Handoff**: Post summary in #apps-ops2

**Handoff Template**:
```
Shift: [Date] [Start-End Time]
Status: [🟢 Green / 🟡 Yellow / 🔴 Red]

Key Events:
- [Event 1]
- [Event 2]

Action Items for Next Shift:
- [Item 1]
- [Item 2]

Ongoing Investigations:
- [Issue 1]

Notes:
- [Additional context]
```

---

## 11. Emergency Contacts

**Escalation Path**:
1. **L1**: On-call SRE (you)
2. **L2**: Senior SRE / Team Lead
3. **L3**: Infrastructure Manager
4. **L4**: CTO / VP Engineering

**PagerDuty**: https://integral.pagerduty.com/

**Priority Levels**:
- **P0 (CRITICAL)**: All services down, trading halted → <30 seconds response
- **P1 (HIGH)**: Major component down, degraded trading → <5 minutes response
- **P2 (MEDIUM)**: Single server issue, monitoring alerts → <30 minutes response

---

## 12. Monitoring URLs Quick Reference

### New York (NY4)
- Prometheus: http://data1.integral.com/graph
- Grafana: http://grafana.nyc.integral.com
- Kong: http://data6.integral.com/
- Nagios: http://nynagios.integral.com/nagios/
- Jenkins: http://nyjenkin.integral.com/

### London (LD4)
- Prometheus: http://data4.integral.com/graph
- Grafana: http://grafana.ldn.integral.com
- Kong: http://data8.integral.com/
- Nagios: http://lpnagios.integral.com/nagios/
- Jenkins: http://ldnjenkin.integral.com/

### Tokyo (TY3)
- Prometheus: http://data3.integral.com/graph
- Grafana: http://grafana.tyo.integral.com
- Kong: http://data9.integral.com/
- Jenkins: http://tyojenkin.integral.com/

### Singapore (SG)
- Prometheus: http://prometheus.sg.integral.com/graph
- Grafana: http://grafana.sg.integral.com
- Kong: http://data7.integral.com/
- Jenkins: http://sgjenkin.integral.com/

### Operations Tools
- Data Server: http://data.integral.com/
- FXLog Viewer: http://data/domainMonitor/index.jsp
- FXCloudWatch (NY): http://fxcloudwatch.integral.com

---

## 13. Critical Thresholds Summary

| Component | Metric | 🟢 OK | 🟡 WARNING | 🔴 CRITICAL |
|-----------|--------|-------|------------|-------------|
| **Database** | CPU | <60% | 60-75% | >75% |
| **Database** | Memory | <80% | 80-90% | >90% |
| **Database** | Replication Lag (Local) | <5s | 5-60s | >60s |
| **Database** | Replication Lag (Cross-Region) | <90s | 90-120s | >120s |
| **JBoss/App** | JVM Heap | <80% | 80-90% | >90% |
| **JBoss/App** | Full GC | <1/hour | 1-3/hour | >3/hour |
| **HAProxy** | Backends DOWN | 0 | 1-2 | 3+ |
| **HAProxy** | Session Util | <80% | 80-90% | >90% |
| **CLOB** | Disk IOPS await | <2ms | 2-5ms | >5ms |
| **All Servers** | Disk Usage | <80% | 80-90% | >90% |
| **All Servers** | Memory | <80% | 80-90% | >90% |

---

## 14. SSH Multi-Hop Access

**Gateway**: GATEWAY_HOST:2222

**Standard Access Pattern**:
```bash
# Step 1: Connect to gateway
ssh -p 2222 aguileras@GATEWAY_HOST

# Step 2: From gateway, connect to backup
ssh backup

# Step 3: From backup, become root
sudo su -

# Step 4: From backup as root, connect to target
ssh ppfxidb1

# Step 5: Run commands on target
hostname
uptime
df -h
free -m
```

**Direct Jump** (if ProxyJump configured in ~/.ssh/config):
```bash
# Add to ~/.ssh/config:
Host gateway
    HostName GATEWAY_HOST
    Port 2222
    User aguileras

Host ppfxi*
    ProxyJump gateway
    User root

# Then:
ssh ppfxidb1
```

---

## 15. Post-Incident Procedures

**After Resolving an Incident**:

1. **Document**:
   ```
   - What happened (timeline)
   - Root cause
   - Resolution steps
   - Impact (users/services affected)
   ```

2. **Update**:
   - [ ] Add to incident history (Confluence/Wiki)
   - [ ] Update runbook if new procedure used
   - [ ] Create Jira/ticket for permanent fix (if needed)

3. **Communicate**:
   - [ ] Post resolution to #apps-ops2
   - [ ] Update PagerDuty incident
   - [ ] Brief next shift about any ongoing monitoring

4. **Follow-up**:
   - [ ] Schedule post-mortem (for P0/P1 incidents)
   - [ ] Identify preventive measures
   - [ ] Update monitoring/alerts if gaps found

---

## Appendix: Useful One-Liners (All Datacenters)

### Check All Critical Databases Across All Datacenters
```bash
# All production databases
for db in ppfxidb1 ppfximondb2 ppfxistdb1 ppmisdb1 \
          lpfxidb1 lpfxianldb1 lpfxistdb1 \
          tpfxidb1 tpfxistdb1 \
          sgfxidb1 sgfxistdb1 \
          mvfxidb1 mvfxidb2 \
          drdwdb1; do
  echo "=== $db ==="
  ssh -o ConnectTimeout=5 $db "hostname; uptime; df -h / | tail -1" 2>/dev/null || echo "UNREACHABLE"
  echo ""
done
```

### Check JBoss Across All Datacenters
```bash
# NY
for app in ppfxiapp{4,9}; do
  jboss=$(ssh -o ConnectTimeout=3 $app "ps aux | grep java | grep -v grep | wc -l" 2>/dev/null || echo "0")
  echo "NY - $app: $jboss JBoss processes"
done

# LD4
for app in lpapp{001..010}; do
  jboss=$(ssh -o ConnectTimeout=3 $app "ps aux | grep java | wc -l" 2>/dev/null || echo "0")
  echo "LD4 - $app: $jboss JBoss processes"
done

# TY3
for app in tpapp{001..005}; do
  jboss=$(ssh -o ConnectTimeout=3 $app "ps aux | grep java | wc -l" 2>/dev/null || echo "0")
  echo "TY3 - $app: $jboss JBoss processes"
done

# UAT
for app in mvfxiapp{1,2}; do
  jboss=$(ssh -o ConnectTimeout=3 $app "ps aux | grep java | wc -l" 2>/dev/null || echo "0")
  echo "UAT - $app: $jboss JBoss processes"
done
```

### Check All CLOB Servers
```bash
# All CLOB servers across datacenters
for clob in ppclob02 ppclob03 lpclob01 lpclob02 tpclob001; do
  echo "=== $clob ==="
  ssh -o ConnectTimeout=3 $clob "iostat -x 2 1 | grep -E 'Device|nvme|sd' | tail -2" 2>/dev/null
  ssh -o ConnectTimeout=3 $clob "df -h / | tail -1; free -m | grep Mem" 2>/dev/null
  echo ""
done
```

### Check Database Replication Status (All Datacenters)
```bash
# All replicated databases
for db in ppfxidb1 ppfxistdb1 ppfxistdb2 ppfxistdb3 ppmisdb1 \
          lpfxidb1 lpfxianldb1 lpfxistdb1 lpfxistdb2 \
          tpfxidb1 tpfxistdb1 \
          sgfxidb1 sgfxistdb1 \
          mvfxidb1 mvfxidb2; do
  echo "=== $db ==="
  ssh -o ConnectTimeout=5 $db "mysql -e 'SHOW SLAVE STATUS\G' | grep -E 'Running|Behind_Master'" 2>/dev/null
  echo ""
done
```

### Check All Backup Servers
```bash
# All backup infrastructure
for backup in backup backup10g sgbackup mvbackup1; do
  echo "=== $backup ==="
  ssh -o ConnectTimeout=3 $backup "df -h / | tail -1; ls -lth /backups/ | head -3" 2>/dev/null || echo "UNREACHABLE"
  echo ""
done
```

### Check All RabbitMQ Clusters
```bash
# All RabbitMQ servers
for rabbit in lprabbit001 lprabbit002 tprabbit001 tprabbit002 mvrabbit001 mvrabbit002 drrabbit001; do
  echo "=== $rabbit ==="
  status=$(ssh -o ConnectTimeout=3 $rabbit "systemctl is-active rabbitmq-server" 2>/dev/null || echo "DOWN")
  echo "  Status: $status"
  ssh -o ConnectTimeout=3 $rabbit "rabbitmqctl cluster_status 2>/dev/null | grep running_nodes"
  echo ""
done
```

### Check All Jenkins Servers
```bash
# All Jenkins infrastructure
for jenkins in ppjenkvm001 ldnha1 tpjenkvm001 mvfxiadp43 cujenkvm01; do
  echo "=== $jenkins ==="
  status=$(ssh -o ConnectTimeout=3 $jenkins "systemctl is-active jenkins" 2>/dev/null || echo "DOWN")
  disk=$(ssh -o ConnectTimeout=3 $jenkins "df -h / | tail -1 | awk '{print \$5}'" 2>/dev/null || echo "N/A")
  echo "  Jenkins: $status | Disk: $disk"
done
```

### Check Adapters by Datacenter
```bash
# NY - Check 5 sample adapters
for adp in ppfxiadp{101..105}; do
  status=$(ssh -o ConnectTimeout=2 $adp "echo UP" 2>/dev/null || echo "DOWN")
  echo "NY - $adp: $status"
done

# LD4 - Check all adapters
for adp in lpadp{001..018}; do
  status=$(ssh -o ConnectTimeout=2 $adp "echo UP" 2>/dev/null || echo "DOWN")
  echo "LD4 - $adp: $status"
done

# TY3
for adp in tpadp{001..003}; do
  status=$(ssh -o ConnectTimeout=2 $adp "echo UP" 2>/dev/null || echo "DOWN")
  echo "TY3 - $adp: $status"
done

# SG
for adp in sgfxiadp{1..9}; do
  status=$(ssh -o ConnectTimeout=2 $adp "echo UP" 2>/dev/null || echo "DOWN")
  echo "SG - $adp: $status"
done
```

### Find Recent Errors in Logs (All Datacenters)
```bash
# NY - JBoss errors
ssh ppfxiapp4 "tail -500 /integral/logs/jboss/server.log | grep -i error | tail -10"

# LD4 - Application errors
ssh lpapp003 "tail -500 /integral/logs/jboss/server.log | grep -i error | tail -10"

# NY - Database errors
ssh ppfxidb1 "tail -500 /integral/logs/mysql/error.log | tail -10"

# LD4 - Database errors
ssh lpfxidb1 "tail -500 /integral/logs/mysql/error.log | tail -10"
```

### Check Disk Space Across All Datacenters
```bash
# Critical servers across all regions
for server in ppfxidb1 ppfximondb2 ppfxiapp4 ppclob02 \
              lpfxidb1 lpfxianldb1 lpapp003 lpclob01 \
              tpfxidb1 tpfxistdb1 tpclob001 \
              sgfxidb1 sgfxistdb1 \
              mvfxidb1 mvfxiapp1 \
              drdwdb1; do
  disk=$(ssh -o ConnectTimeout=3 $server "df -h / | tail -1 | awk '{print \$5}'" 2>/dev/null || echo "N/A")
  echo "$server: $disk"
done
```

---

---

## Datacenter Infrastructure Summary

**Total Infrastructure**: 1,122 running servers across 6 datacenters

| Datacenter | Servers | Databases | Applications | Adapters | CLOB | Other |
|------------|---------|-----------|--------------|----------|------|-------|
| **NY (New York)** | 402 | 23 | 2 | 119 | 2 | 256 |
| **LD4 (London)** | 215 | 12 | 55 | 17 | 2 | 129 |
| **TY3 (Tokyo)** | 132 | 6 | 22 | 3 | 1 | 100 |
| **SG (Singapore)** | 146 | 6 | 0 | 25 | 0 | 115 |
| **UAT** | 193 | 7 | 2 | 31 | 0 | 153 |
| **DR** | 34 | 3 | 7 | 0 | 0 | 24 |
| **TOTAL** | **1,122** | **57** | **88** | **195** | **5** | **777** |

**Production Datacenters**: NY, LD4, TY3, SG (932 servers)
**Non-Production**: UAT, DR (227 servers)

---

**Document Version:** 1.1 (Simplified - All Datacenters)
**Last Updated:** 2025-11-03
**Owner:** SRE Team
**Based On**: RUNBOOK.md v6.2 (comprehensive version)
**Coverage**: All 6 datacenters, 1,122 servers from inventory

**Note**: This is the simplified, manual-operations version focused on SSH and shell scripts. For advanced features including vector store (27 MCP tools), AI-powered analysis, and semantic search, see the comprehensive RUNBOOK.md.
