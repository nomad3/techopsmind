# OpsMind MCP Server - Deployment Checklist

Complete pre-deployment and post-deployment checklist for OpsMind MCP Server (UAT and Production).

**Component:** Model Context Protocol (MCP) Server
- 33 MCP tools for infrastructure operations
- FastAPI backend with REST API
- React frontend for web access
- Vector store with 341K entries

---

## 📋 Pre-Deployment Checklist

### Code & Repository
- [ ] All changes committed to git
- [ ] No uncommitted changes in working tree
- [ ] Branch is up-to-date with remote
- [ ] All tests passing (`poetry run pytest`)
- [ ] Code linting passed (`poetry run ruff check`)
- [ ] Type checking passed (`poetry run mypy opsmind/`)
- [ ] **UAT**: Deploy from `refactor/company-agnostic` or `main` branch
- [ ] **PROD**: Deploy from `main` branch only

### Environment Configuration
- [ ] Environment file created (`.env.uat` or `.env.production`)
- [ ] `GEMINI_API_KEY` configured
- [ ] `CONFLUENCE_TOKEN` configured
- [ ] `SLACK_BOT_TOKEN` configured
- [ ] `SSH_GATEWAY_PASSWORD` configured
- [ ] Domain name configured correctly
- [ ] CORS origins configured
- [ ] SSL email address set
- [ ] All Prometheus URLs configured (5 regions)
- [ ] Slack channel IDs verified
- [ ] Environment variables validated (no empty required fields)

### Infrastructure
- [ ] Server has Docker installed (20.10+)
- [ ] Docker Compose installed (2.0+)
- [ ] Ports 80 and 443 open
- [ ] DNS pointing to server (for SSL certificates)
- [ ] At least 4GB RAM available
- [ ] At least 20GB disk space available
- [ ] VPN access configured (for Prometheus/SSH if needed)
- [ ] SSH gateway accessible (test connection)

### Data Preparation
- [ ] Vector store data backed up (if upgrading)
- [ ] Historical data synced (341K entries)
  - [ ] 321,316 Slack alerts synced
  - [ ] 18,249 ops messages synced
  - [ ] 1,545 servers in inventory
  - [ ] 111 Confluence docs synced
  - [ ] 43 monitoring URLs indexed
- [ ] Database migrations (if any) tested
- [ ] Backup strategy confirmed

### Documentation
- [ ] DEPLOYMENT.md reviewed
- [ ] RUNBOOK.md up-to-date
- [ ] CLAUDE.md reflects current architecture
- [ ] MCP_TOOLS_COMPLETE_REFERENCE.md updated
- [ ] Change log prepared for team notification

### Team Communication
- [ ] Deployment scheduled and team notified
- [ ] On-call engineer identified
- [ ] Rollback plan communicated
- [ ] Backup contacts available
- [ ] **PROD ONLY**: Change management ticket created

---

## 🚀 UAT Deployment Procedure

### Step 1: Prepare Environment
```bash
# Navigate to project directory
cd /path/to/gemini-sre-extension

# Ensure on correct branch
git checkout refactor/company-agnostic
git pull origin refactor/company-agnostic

# Verify environment file
ls -la .env.uat
cat .env.uat | grep -E "GEMINI_API_KEY|CONFLUENCE_TOKEN|SLACK_BOT_TOKEN"
```

### Step 2: Pre-Deployment Validation
```bash
# Run tests
poetry run pytest -v

# Check code quality
poetry run ruff check opsmind/ tests/
poetry run mypy opsmind/

# Verify Docker
docker --version
docker-compose --version
```

### Step 3: Deploy to UAT
```bash
# Run UAT deployment script
./deploy-uat.sh
```

### Step 4: Post-Deployment Verification
See "Post-Deployment Checklist" below.

---

## 🔥 Production Deployment Procedure

### Step 1: Prepare Environment
```bash
# Navigate to project directory
cd /path/to/gemini-sre-extension

# CRITICAL: Must be on main branch
git checkout main
git pull origin main

# Verify no uncommitted changes
git status

# Verify environment file
ls -la .env.production
```

### Step 2: Final Pre-Flight Checks
```bash
# Run full test suite
poetry run pytest -v

# Verify critical environment variables
source .env.production
echo "Domain: $DOMAIN"
echo "Environment: $ENVIRONMENT"
echo "API Key set: $([ -n "$GEMINI_API_KEY" ] && echo "YES" || echo "NO")"
echo "Confluence Token set: $([ -n "$CONFLUENCE_TOKEN" ] && echo "YES" || echo "NO")"
echo "Slack Token set: $([ -n "$SLACK_BOT_TOKEN" ] && echo "YES" || echo "NO")"
```

### Step 3: Backup Production Data
```bash
# Manual backup before deployment (in addition to automated)
BACKUP_DIR="./backups/manual-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"

# Backup Docker volumes if they exist
docker run --rm \
  -v opsmind_backend-data:/source:ro \
  -v $(pwd)/$BACKUP_DIR:/backup \
  alpine tar czf /backup/backend-data.tar.gz -C /source .

echo "Manual backup: $BACKUP_DIR"
```

### Step 4: Deploy to Production
```bash
# Run production deployment script
# This will require typing "DEPLOY TO PRODUCTION" to confirm
./deploy-prod.sh
```

### Step 5: Post-Deployment Verification
See "Post-Deployment Checklist" below.

---

## ✅ Post-Deployment Checklist

### Immediate Checks (0-5 minutes)
- [ ] All containers running (`docker-compose ps`)
- [ ] Backend container healthy
- [ ] Frontend container healthy
- [ ] Nginx container healthy
- [ ] Backend health endpoint responding (`curl http://localhost:8000/health`)
- [ ] API status endpoint responding (`curl http://localhost:8000/api/status`)
- [ ] No errors in backend logs
- [ ] No errors in frontend logs
- [ ] SSL certificate valid (PROD only)
- [ ] HTTPS redirect working (PROD only)

### Functional Tests (5-15 minutes)
- [ ] Frontend loads in browser
- [ ] Dashboard displays system status
- [ ] Server search returns results (1,545 servers)
- [ ] Command palette opens (Cmd+K)
- [ ] API documentation accessible (`/docs`)
- [ ] Real-time SSE events working

### MCP Server Tests
```bash
# Test MCP server status
curl http://localhost:8000/api/status | jq

# Test server search
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "Tokyo JBoss servers", "limit": 5}' | jq

# Test tool execution (example: lookup_server_info)
curl -X POST http://localhost:8000/api/tools/lookup_server_info \
  -H "Content-Type: application/json" \
  -d '{"hostname": "ppfxiapp4"}' | jq
```

### Vector Store Verification
- [ ] Confluence docs collection accessible (111 docs)
- [ ] Server inventory searchable (1,545 servers)
- [ ] Slack alerts searchable (321,316 entries)
- [ ] Ops messages searchable (18,249 entries)
- [ ] Monitoring URLs accessible (43 URLs)

```bash
# Check vector store via logs
docker-compose logs backend | grep -i "chroma\|knowledge_base\|vector"
```

### Integration Tests
- [ ] Prometheus integration working (test one region)
- [ ] Confluence sync operational
- [ ] Slack integration functional
- [ ] SSH gateway accessible (if configured)
- [ ] Gemini AI responding to queries

### Performance Checks
```bash
# Check container resource usage
docker stats --no-stream

# Check disk usage
df -h

# Check memory usage
free -h

# Check backend response times
time curl -s http://localhost:8000/health > /dev/null
```

### Monitoring Setup
- [ ] Log aggregation configured
- [ ] Alerting configured
- [ ] Backup verification
- [ ] SSL auto-renewal enabled (certbot running)
- [ ] Health check monitoring active

---

## 🔄 Rollback Procedure

### If Deployment Fails

**Immediate Actions:**
```bash
# Stop all services
docker-compose -f docker-compose.web.yml -p opsmind down

# For UAT
docker-compose -f docker-compose.web.yml -p opsmind-uat down

# Check logs for errors
docker-compose logs --tail=100
```

**Restore from Backup:**
```bash
# Find most recent backup
ls -lt backups/

# Restore data
docker volume create opsmind_backend-data
docker run --rm \
  -v opsmind_backend-data:/target \
  -v $(pwd)/backups/prod-YYYYMMDD-HHMMSS:/backup:ro \
  alpine sh -c "cd /target && tar xzf /backup/backend-data.tar.gz"

# Restart previous version
git checkout <previous-commit>
./deploy-prod.sh
```

---

## 📊 Post-Deployment Monitoring

### First 30 Minutes
- Monitor logs continuously
- Watch for error spikes
- Check resource usage trends
- Verify SSL certificate renewal scheduled

### First 24 Hours
- Monitor alert volume (should match historical baseline)
- Check vector store query performance
- Verify hourly ingestion runs
- Monitor disk space usage
- Check backup completion

### First Week
- Review error logs daily
- Monitor user feedback
- Check performance metrics
- Verify all 33 MCP tools operational
- Confirm auto-ingestion working (hourly Slack + daily Confluence)

---

## 🆘 Troubleshooting Common Issues

### Backend Won't Start
```bash
# Check logs
docker-compose logs backend --tail=100

# Common fixes:
# - Verify environment variables
# - Check port 8000 not in use
# - Ensure valid API keys
```

### Frontend Build Fails
```bash
# Check frontend logs
docker-compose logs frontend --tail=100

# Common fixes:
# - Check Node version compatibility
# - Verify VITE_API_BASE_URL set correctly
# - Rebuild: docker-compose build --no-cache frontend
```

### SSL Certificate Fails
```bash
# Verify DNS
dig techopsmind.com

# Test port 80 accessibility
curl http://techopsmind.com/.well-known/acme-challenge/test

# Manual certificate request
docker-compose run --rm certbot certonly \
  --webroot --webroot-path=/var/www/certbot \
  --email admin@techopsmind.com --agree-tos \
  -d techopsmind.com
```

### Vector Store Not Loading
```bash
# Check if data directory mounted
docker-compose exec backend ls -la /app/integral_sre/data/knowledge_base

# Re-sync if needed
docker-compose exec backend poetry run python -m opsmind.knowledge_base sync
```

---

## 📞 Emergency Contacts

**On-Call Engineer**: [Name/Phone]
**Backup Contact**: [Name/Phone]
**Infrastructure Team**: [Contact Info]
**Change Management**: [Ticket System/Process]

---

## 📝 Deployment Log Template

After each deployment, create a log entry:

```
Deployment: [UAT/PROD]
Date: YYYY-MM-DD HH:MM
Git Commit: <hash>
Branch: <branch-name>
Deployer: <name>
Duration: <minutes>
Status: [SUCCESS/FAILED/ROLLBACK]
Issues: <any issues encountered>
Notes: <additional notes>
```

Save in: `deployments/[env]-YYYYMMDD-HHMMSS.log`

---

## 🎯 Success Criteria

### UAT
- ✅ All containers healthy
- ✅ All 33 MCP tools functional
- ✅ Vector store queries working
- ✅ No critical errors in logs
- ✅ Frontend accessible
- ✅ API responding

### Production
- ✅ All UAT criteria met
- ✅ HTTPS working with valid certificate
- ✅ SSL auto-renewal configured
- ✅ Backup completed successfully
- ✅ Monitoring active
- ✅ Team notified
- ✅ 24-hour monitoring plan in place

---

**Last Updated**: 2025-11-21
**Version**: 1.0.0
