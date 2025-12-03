# OpsMind MCP Server - Deployment Runbook

**Purpose:** OpsMind MCP Server deployment procedures for Integral SRE team
**Component:** MCP (Model Context Protocol) Server with 33 operational tools
**Scope:** UAT (Mountain View) and Production deployments
**Integration:** Aligned with Integral ops procedures (daily-shift-runbook.md)

---

## What is OpsMind MCP Server?

OpsMind is a **Model Context Protocol (MCP) Server** that provides:
- **33 MCP Tools** - Infrastructure monitoring, alert intelligence, vector store operations
- **FastAPI Backend** - REST API + SSE streaming for tool execution
- **React Frontend** - Web UI for tool management and monitoring
- **Vector Store** - 341,264 entries for ops intelligence (321K alerts, 18K ops messages)
- **Integration** - Prometheus (5 regions), Nagios, Slack, Confluence

**Access Methods:**
1. **Claude Code** - Native MCP protocol integration
2. **Web UI** - https://techopsmind.com (dashboard, search, tools)
3. **REST API** - https://techopsmind.com/api (programmatic access)
4. **Direct MCP** - `poetry run opsmind-server` (stdio JSON-RPC)

---

## 🎯 Quick Reference

| Environment | Location Code | Domain | Server | Slack Channel |
|------------|---------------|---------|---------|---------------|
| **UAT** | `mv` (Mountain View) | uat.opsmind.com | mvfxiadp45 | #apps-ops2 |
| **Production** | `pp` (Prod Primary) | techopsmind.com | TBD | #apps-ops2 |

---

## 1. Pre-Deployment (5 min)

### 1.1 Access Verification
- [ ] VPN connection active
- [ ] SSH access to deployment server verified
- [ ] Git repository access confirmed
- [ ] Slack #apps-ops2 notifications working
- [ ] Prometheus dashboards accessible (5 regions)

### 1.2 Review Handoff Notes
Check `#apps-ops2` for:
- [ ] Ongoing incidents or investigations
- [ ] Scheduled maintenance windows
- [ ] Recent deployments or changes
- [ ] Outstanding action items

### 1.3 Environment Verification

**UAT (mvfxiadp45):**
```bash
# Connect to UAT server
ssh mvfxiadp45

# Verify VPN and access
ping -c 2 mvfxiadp45.integral.com
cd /opt/opsmind
git status
```

**Production:**
```bash
# Connect to production server
ssh techopsmind.com

# Verify git on main branch
cd /opt/opsmind
git branch --show-current  # Must be 'main'
git status  # Must be clean
```

---

## 2. UAT Deployment Procedure (15-20 min)

### 2.1 Configure Environment

```bash
# Navigate to project
cd /opt/opsmind

# Ensure on correct branch
git checkout refactor/company-agnostic
git pull origin refactor/company-agnostic

# Configure UAT environment
cp .env.uat .env
nano .env  # Verify all credentials set
```

**Required Credentials:**
- `GEMINI_API_KEY` - AI analysis
- `CONFLUENCE_TOKEN` - Documentation sync
- `SLACK_BOT_TOKEN` - Alert ingestion (#critical-alerts-review, #apps-ops2)
- `SSH_GATEWAY_PASSWORD` - Infrastructure access (GATEWAY_HOST:2222)

### 2.2 Execute Deployment

```bash
# Run UAT deployment script
chmod +x deploy-uat.sh
./deploy-uat.sh
```

**Script Actions:**
1. ✅ Validates environment variables
2. ✅ Backs up existing data
3. ✅ Builds Docker images
4. ✅ Starts services (backend, frontend, nginx)
5. ✅ Runs health checks
6. ✅ Executes smoke tests

### 2.3 Post-Deployment Verification (UAT)

```bash
# Check container status
docker-compose -f docker-compose.uat.yml -p opsmind-uat ps

# Verify health endpoint
curl http://localhost:8000/health

# Test API
curl http://localhost:8000/api/status | jq

# Check logs for errors
docker-compose -f docker-compose.uat.yml -p opsmind-uat logs backend | grep -i error
```

**Health Checks:**
- [ ] All 3 containers running (backend, frontend, nginx)
- [ ] Backend health endpoint returns 200
- [ ] API status shows "healthy"
- [ ] No critical errors in logs
- [ ] Vector store loaded (341K entries)
- [ ] MCP server initialized

### 2.4 Functional Testing (UAT)

```bash
# Test MCP tools
curl -X POST http://localhost:8000/api/tools/lookup_server_info \
  -H "Content-Type: application/json" \
  -d '{"hostname": "ppfxiapp4"}' | jq

# Test server search
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "London JBoss servers", "limit": 5}' | jq
```

**Expected Results:**
- [ ] `lookup_server_info` returns server details
- [ ] Server search returns 5 London JBoss servers
- [ ] Vector store queries respond < 2s
- [ ] No errors in backend logs

### 2.5 UAT Slack Handoff

Post to **#apps-ops2**:
```
[UAT DEPLOYMENT] OpsMind v1.0.0 deployed to mvfxiadp45
- Time: [timestamp]
- Commit: [git hash]
- Status: ✅ All services healthy
- Health: http://mvfxiadp45:8000/health
- Tests: All smoke tests passed
- Next: Monitor for 2 hours, then schedule production deployment
```

---

## 3. Production Deployment Procedure (30-45 min)

### 3.1 Pre-Production Checklist

- [ ] UAT deployment successful and stable > 24 hours
- [ ] All smoke tests passed in UAT
- [ ] No critical issues in UAT logs
- [ ] Git on `main` branch (NOT refactor branch)
- [ ] No uncommitted changes
- [ ] All tests passing locally
- [ ] Change management ticket created (if required)
- [ ] Team notified of deployment window
- [ ] On-call engineer available

### 3.2 Manual Backup (Recommended)

```bash
# Create manual backup before production deployment
cd /opt/opsmind
BACKUP_DIR="./backups/manual-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"

# Backup Docker volumes
docker run --rm \
  -v opsmind_backend-data:/source:ro \
  -v $(pwd)/$BACKUP_DIR:/backup \
  alpine tar czf /backup/backend-data.tar.gz -C /source .

echo "Manual backup created: $BACKUP_DIR"
```

### 3.3 Execute Production Deployment

```bash
# Ensure on main branch
git checkout main
git pull origin main

# Configure production environment
cp .env.production .env
nano .env  # Double-check all production credentials

# Run production deployment (requires confirmation)
chmod +x deploy-prod.sh
./deploy-prod.sh
```

**You will be prompted to:**
1. Type `DEPLOY TO PRODUCTION` to confirm
2. Verify branch is `main`
3. Confirm no uncommitted changes
4. Proceed with deployment

**Script Actions:**
1. 🔒 Shows production warning
2. ✅ Validates branch = main
3. ✅ Automatic backup
4. ✅ Builds Docker images
5. ✅ Starts services
6. ✅ Configures SSL (Let's Encrypt)
7. ✅ Runs health checks
8. ✅ Executes production smoke tests
9. ✅ Creates deployment log

### 3.4 Post-Deployment Verification (Production)

**Immediate (0-5 min):**
```bash
# Check all containers
docker-compose ps

# Test health endpoints
curl http://localhost:8000/health
curl https://techopsmind.com/health

# Verify SSL
curl -I https://techopsmind.com
openssl s_client -connect techopsmind.com:443 < /dev/null

# Check for errors
docker-compose logs backend --tail=100 | grep -i error
```

**Health Checks:**
- [ ] All containers running and healthy
- [ ] Backend health endpoint: 200 OK
- [ ] HTTPS working with valid certificate
- [ ] Frontend loads in browser
- [ ] API docs accessible: https://techopsmind.com/docs
- [ ] No critical errors in logs

**Functional Tests (5-15 min):**
```bash
# Test critical MCP tools
curl -X POST https://techopsmind.com/api/tools/lookup_server_info \
  -H "Content-Type: application/json" \
  -d '{"hostname": "ppfxidb1"}' | jq

curl -X POST https://techopsmind.com/api/tools/search_inventory \
  -H "Content-Type: application/json" \
  -d '{"query": "Tokyo production servers", "region": "TOK"}' | jq
```

**Monitoring Integration:**
- [ ] Nagios can reach health endpoint
- [ ] Prometheus metrics available (5 regions)
- [ ] Slack alerts flowing to #fxcloudwatch-alert
- [ ] Vector store queries responding

### 3.5 Production Slack Handoff

Post to **#apps-ops2** (Integral SRE standard):
```
[MCP SERVER DEPLOYMENT] OpsMind v1.0.0 - techopsmind.com ✅
Component: MCP Server (Model Context Protocol)

**Deployment Details:**
- Time: [timestamp]
- Deployer: [your name]
- Git commit: [git hash]
- Branch: main
- Duration: [X] minutes

**Status:**
✅ All containers healthy
✅ Health endpoint responding
✅ SSL certificate valid
✅ MCP tools operational (33 tools)
✅ Vector store loaded (341K entries)
✅ Prometheus integration verified

**Health Endpoint:**
https://techopsmind.com/health

**Monitoring:**
- Nagios: Monitoring health endpoint
- Prometheus: Metrics from 5 regions
- Slack: Alerts via #fxcloudwatch-alert

**Next Actions:**
- Monitor for next 24 hours
- Check logs every 2 hours
- Verify vector store queries
- Test MCP tool operations

**Rollback Plan:**
Backup available at: [backup directory]
```

---

## 4. Post-Deployment Monitoring

### 4.1 First 30 Minutes (Active Monitoring)

```bash
# Watch logs continuously
docker-compose logs -f backend

# Monitor errors
docker-compose logs backend | grep -i -E "error|exception|failed"

# Check resource usage
docker stats --no-stream

# Monitor HTTP requests
docker-compose logs nginx | grep -E "GET|POST"
```

**Red Flags:**
- 🔴 Error rate > 5% of requests
- 🔴 Memory usage > 90%
- 🔴 Container restarts
- 🔴 SSL certificate errors
- 🔴 Vector store query failures

### 4.2 First 2 Hours (Periodic Checks)

Every 15 minutes:
```bash
# Health check
curl https://techopsmind.com/health

# Check container status
docker-compose ps

# Review recent errors
docker-compose logs backend --since 15m | grep -i error
```

### 4.3 First 24 Hours (Scheduled Checks)

| Time | Check | Command |
|------|-------|---------|
| +2h | Health + Logs | `curl /health && docker-compose logs --tail=200` |
| +4h | Vector Store | Test search queries |
| +6h | Resource Usage | `docker stats` |
| +12h | Full Verification | Re-run smoke tests |
| +24h | Stability Review | Log analysis, performance review |

### 4.4 Integration with Daily Shift Runbook

Add OpsMind checks to `daily-shift-runbook.md`:

**Section 2.1 (Multi-Region Health):**
```bash
# Check OpsMind MCP Server
curl https://techopsmind.com/health
docker-compose -p opsmind ps
```

**Section 3.1 (Application Services):**
- Add OpsMind to application services list
- Monitor via Nagios health endpoint
- Check Prometheus metrics from OpsMind backend

---

## 5. Rollback Procedure

### 5.1 When to Rollback

Rollback if:
- 🔴 Health endpoint failing for > 5 minutes
- 🔴 Critical errors in logs preventing operations
- 🔴 Vector store not loading
- 🔴 MCP tools non-functional
- 🔴 SSL certificate issues
- 🔴 Container restart loops

### 5.2 Immediate Rollback Steps

```bash
# 1. Stop all services
docker-compose down

# 2. Find most recent backup
ls -lt backups/

# 3. Restore from backup
BACKUP_DIR="backups/prod-YYYYMMDD-HHMMSS"
docker volume create opsmind_backend-data

docker run --rm \
  -v opsmind_backend-data:/target \
  -v $(pwd)/$BACKUP_DIR:/backup:ro \
  alpine sh -c "cd /target && tar xzf /backup/backend-data.tar.gz"

# 4. Revert to previous git commit
git log --oneline -5  # Find previous working commit
git checkout <previous-commit>

# 5. Redeploy
./deploy-prod.sh
```

### 5.3 Post-Rollback

- Post rollback notice to #apps-ops2
- Document rollback reason
- Create incident ticket
- Schedule post-mortem
- Plan fix and re-deployment

---

## 6. Troubleshooting

### 6.1 Common Issues

**Backend Won't Start:**
```bash
# Check logs
docker-compose logs backend --tail=100

# Common causes:
# - Missing environment variable
# - Invalid API key
# - Port 8000 in use

# Fix: Verify .env
cat .env | grep -E "GEMINI_API_KEY|CONFLUENCE_TOKEN|SLACK_BOT_TOKEN"
```

**Vector Store Not Loading:**
```bash
# Check data directory
docker-compose exec backend ls -la /app/integral_sre/data/knowledge_base

# Check logs for ChromaDB errors
docker-compose logs backend | grep -i chroma

# Re-sync if needed
docker-compose exec backend poetry run python -m opsmind.knowledge_base sync
```

**SSL Certificate Fails:**
```bash
# Verify DNS
dig techopsmind.com

# Check port 80 accessible
curl http://techopsmind.com/.well-known/acme-challenge/test

# Manual certificate request
docker-compose run --rm certbot certonly \
  --webroot --webroot-path=/var/www/certbot \
  --email admin@techopsmind.com \
  --agree-tos -d techopsmind.com
```

---

## 7. Monitoring URLs (Integral Infrastructure)

### Prometheus Instances (5 Regions)

| Region | URL | Notes |
|--------|-----|-------|
| NY (Primary) | http://data1.integral.com | Default endpoint |
| London | http://data4.integral.com | Europe operations |
| Tokyo | http://data3.integral.com | APAC primary |
| Singapore | http://prometheus.sg.integral.com | APAC secondary |
| UAT | http://data2.integral.com | Testing environment |

**Access:** Via VPN, use for metrics verification post-deployment

### Nagios Monitoring

- Primary: http://nagios.integral.com/nagios/
- Add OpsMind health endpoint to Nagios monitoring
- Configure alerting for OpsMind service down

### Slack Channels

- **#apps-ops2** - Ops handoffs, deployment notifications
- **#fxcloudwatch-alert** - Automated monitoring alerts
- **#critical-alerts-review** - OpsMind alert analysis

---

## 8. Documentation References

### OpsMind Documentation
- **DEPLOYMENT_GUIDE.md** - Complete deployment procedures
- **DEPLOYMENT_CHECKLIST.md** - Pre/post deployment checklists
- **DEPLOYMENT_README.md** - Quick reference
- **CLAUDE.md** - Technical architecture

### Integral Documentation
- **daily-shift-runbook.md** - Daily ops procedures
- **CLAUDE.md** (../integral/) - Integral infrastructure overview
- Operations scripts: `/integral/ops/scripts/`

---

## 9. Success Criteria

### UAT Deployment Success
✅ All containers healthy
✅ Health endpoint responding
✅ MCP tools functional (test 5 tools minimum)
✅ Vector store queries working
✅ No critical errors in logs
✅ Handoff posted to #apps-ops2

### Production Deployment Success
✅ All UAT criteria met
✅ HTTPS working with valid SSL
✅ Nagios monitoring configured
✅ Prometheus metrics flowing
✅ Slack integration verified
✅ 24-hour monitoring plan active
✅ Backup verified
✅ Deployment log created
✅ Team notification complete

---

**Last Updated**: 2025-11-21
**Maintainer**: OpsMind/Integral SRE Team
**Version**: 1.0.0 (Aligned with Integral conventions)
