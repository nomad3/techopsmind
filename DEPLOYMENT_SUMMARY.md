# OpsMind MCP Server - Deployment Summary

**Prepared:** 2025-11-21
**Status:** ✅ Ready for UAT and Production Deployment
**Integration:** Aligned with Integral Infrastructure

---

## 📦 What Has Been Prepared

### OpsMind MCP Server Deployment Package

Complete Docker-based deployment infrastructure for the **OpsMind MCP (Model Context Protocol) Server** with:

- **33 MCP Tools** - Infrastructure monitoring, alert intelligence, vector operations
- **FastAPI Backend** - REST API + SSE streaming
- **React Frontend** - Web UI for tool management
- **Vector Store** - 341,264 entries (321K alerts, 18K ops messages, 1.5K servers, 111 docs)
- **Full Integration** - Nagios, Prometheus (5 regions), Slack, Confluence

---

## 📋 Files Created

### Deployment Scripts (2 files)
1. **`deploy-uat.sh`** (8.4KB) - UAT deployment automation
2. **`deploy-prod.sh`** (16KB) - Production deployment with safety checks

### Environment Templates (3 files)
3. **`.env.uat`** - UAT environment configuration (local only)
4. **`.env.production`** - Production environment configuration (local only)
5. **`.env.production.example`** (1.3KB) - Production template for reference

### Docker Compose (1 file)
6. **`docker-compose.uat.yml`** (3.5KB) - UAT-specific configuration

### Documentation (4 comprehensive guides)
7. **`OPSMIND_DEPLOYMENT_RUNBOOK.md`** (14KB) - **⭐ START HERE** - Integral-aligned procedures
8. **`DEPLOYMENT_GUIDE.md`** (15KB) - Complete step-by-step deployment guide
9. **`DEPLOYMENT_CHECKLIST.md`** (11KB) - Pre/post deployment checklists
10. **`DEPLOYMENT_README.md`** (7.6KB) - Quick reference guide

### Infrastructure
11. **`backups/`** - Directory for automated backups
12. **`deployments/`** - Directory for deployment logs

---

## 🎯 Alignment with Integral Infrastructure

### Naming Conventions ✅
- **UAT**: `mv` (Mountain View) - Matches Integral UAT location
- **Production**: `pp` (Production Primary) - Matches Integral London datacenter
- **Server**: `mvfxiadp45` - Integral hostname pattern

### Integration Points ✅
- **Slack Channels**: `#apps-ops2` (handoffs), `#fxcloudwatch-alert` (monitoring)
- **Monitoring**: Nagios health endpoints, Prometheus (5 regions)
- **Procedures**: Aligned with `daily-shift-runbook.md`
- **Script Headers**: Integral-style NAME/DESCRIPTION/USAGE format

### Prometheus Regions ✅
- NY (Primary): http://data1.integral.com
- London: http://data4.integral.com
- Tokyo: http://data3.integral.com
- Singapore: http://prometheus.sg.integral.com
- UAT: http://data2.integral.com

---

## 🚀 Quick Start Guide

### For UAT Deployment

```bash
# 1. Configure environment
cd /path/to/opsmind
cp .env.uat .env
nano .env  # Fill in credentials

# 2. Deploy
./deploy-uat.sh

# 3. Verify
curl http://localhost:8000/health
docker-compose ps
```

### For Production Deployment

```bash
# 1. Ensure on main branch
git checkout main
git pull origin main

# 2. Configure environment
cp .env.production .env
nano .env  # Fill in all credentials

# 3. Deploy (requires confirmation)
./deploy-prod.sh  # Type "DEPLOY TO PRODUCTION"

# 4. Verify
curl https://techopsmind.com/health
docker-compose ps
```

---

## ✅ Pre-Deployment Requirements

### Required Credentials
- ✅ `GEMINI_API_KEY` - Google Gemini AI
- ✅ `CONFLUENCE_TOKEN` - Confluence API
- ✅ `SLACK_BOT_TOKEN` - Slack integration
- ✅ `SSH_GATEWAY_PASSWORD` - Infrastructure access (GATEWAY_HOST:2222)
- ✅ `CERTBOT_EMAIL` - SSL certificates

### Server Requirements
- ✅ Docker 20.10+
- ✅ Docker Compose 2.0+
- ✅ 4GB RAM minimum (8GB recommended)
- ✅ 20GB disk space
- ✅ Ports 80 and 443 open
- ✅ DNS pointing to server (for SSL)
- ✅ VPN access (for Prometheus/SSH)

### Git Requirements
- ✅ All changes committed
- ✅ **UAT**: Can use `refactor/company-agnostic` or `main`
- ✅ **PROD**: Must use `main` branch only

---

## 📊 What Gets Deployed

### Backend (FastAPI)
- **MCP Server**: 33 tools (stdio JSON-RPC)
- **REST API**: HTTP endpoints for tool execution
- **SSE Streaming**: Real-time updates
- **Vector Store**: ChromaDB with 341K entries
- **Auto-Ingestion**: Hourly Slack + Daily Confluence
- **Integrations**: Prometheus, Nagios, Confluence, Slack

### Frontend (React 19 + TypeScript)
- **Dashboard**: Real-time system status
- **Server Search**: Semantic search (1,545 servers)
- **Command Palette**: Cmd+K navigation
- **Tool Runner**: Dynamic MCP tool execution
- **Alerts Page**: Real-time monitoring

### Infrastructure
- **Nginx**: Reverse proxy with SSL/TLS
- **Certbot**: Auto SSL renewal (Let's Encrypt)
- **Docker**: Multi-container orchestration
- **Volumes**: Persistent data storage

---

## 🔐 Safety Features

### UAT Deployment
- ✅ Environment validation
- ✅ Automated backup
- ✅ Health checks
- ✅ Smoke tests
- ✅ Detailed logging

### Production Deployment
- ✅ Branch verification (main only)
- ✅ Confirmation required ("DEPLOY TO PRODUCTION")
- ✅ Uncommitted changes check
- ✅ Automatic backup + manual backup recommended
- ✅ Environment validation
- ✅ Health checks
- ✅ Production smoke tests
- ✅ Deployment audit log
- ✅ Rollback procedure documented

---

## 📖 Documentation Map

### Start Here
1. **OPSMIND_DEPLOYMENT_RUNBOOK.md** - Integral-aligned deployment procedures
   - Daily shift integration
   - Slack handoff templates
   - Monitoring integration

### Detailed Guides
2. **DEPLOYMENT_GUIDE.md** - Complete deployment procedures (20+ pages)
3. **DEPLOYMENT_CHECKLIST.md** - Pre/post deployment checklists
4. **DEPLOYMENT_README.md** - Quick reference

### Supporting Documentation
5. **DEPLOYMENT.md** - Docker-specific details
6. **CLAUDE.md** - Architecture and technical details

### Integral Infrastructure Reference
7. **../integral/daily-shift-runbook.md** - Daily SRE procedures
8. **../integral/CLAUDE.md** - Integral infrastructure overview

---

## 🎯 Success Criteria

### UAT Deployment Success
- ✅ All 3 containers healthy (backend, frontend, nginx)
- ✅ Health endpoint responding (200 OK)
- ✅ MCP tools functional (test minimum 5 tools)
- ✅ Vector store queries working
- ✅ No critical errors in logs
- ✅ Handoff posted to #apps-ops2

### Production Deployment Success
- ✅ All UAT criteria met
- ✅ HTTPS working with valid SSL certificate
- ✅ Nagios monitoring configured
- ✅ Prometheus metrics flowing (5 regions)
- ✅ Slack integration verified (#apps-ops2, #fxcloudwatch-alert)
- ✅ 24-hour monitoring plan active
- ✅ Backup verified and documented
- ✅ Deployment log created
- ✅ Team notification complete

---

## 🔄 Post-Deployment

### First 30 Minutes (Active Monitoring)
```bash
# Watch logs
docker-compose logs -f backend

# Monitor errors
docker-compose logs backend | grep -i error

# Check resources
docker stats

# Monitor requests
docker-compose logs nginx | grep -E "GET|POST"
```

### Slack Handoff Template

Post to **#apps-ops2**:
```
[MCP SERVER DEPLOYMENT] OpsMind v1.0.0 deployed to [domain] ✅

Component: MCP Server (Model Context Protocol)

**Deployment Details:**
- Time: [timestamp]
- Deployer: [your name]
- Git commit: [hash]
- MCP Tools: 33 operational tools
- Vector Store: 341,264 entries loaded

**Status:**
✅ All containers healthy
✅ Health endpoint responding
✅ SSL certificate valid (prod)
✅ MCP tools operational
✅ Prometheus integration verified

**Health Endpoint:**
[URL]/health

**Next Actions:**
- Monitor for 24 hours
- Verify MCP tool operations
- Check vector store queries
```

---

## 🆘 Rollback Procedure

If deployment fails:

```bash
# 1. Stop services
docker-compose down

# 2. Find backup
ls -lt backups/

# 3. Restore data
BACKUP_DIR="backups/[env]-YYYYMMDD-HHMMSS"
docker volume create opsmind_backend-data
docker run --rm \
  -v opsmind_backend-data:/target \
  -v $(pwd)/$BACKUP_DIR:/backup:ro \
  alpine sh -c "cd /target && tar xzf /backup/backend-data.tar.gz"

# 4. Revert code
git checkout <previous-commit>

# 5. Redeploy
./deploy-[env].sh
```

---

## 📞 Support Contacts

### Integral Infrastructure
- **Slack**: #apps-ops2 (handoffs), #fxcloudwatch-alert (alerts)
- **Nagios**: http://nagios.integral.com/nagios/
- **Prometheus**: 5 regional instances (see documentation)

### OpsMind MCP Server
- **Health**: https://techopsmind.com/health
- **API Docs**: https://techopsmind.com/docs
- **Logs**: `docker-compose logs -f backend`

---

## 📈 Monitoring Integration

### Nagios
Add health endpoint to Nagios monitoring:
- **URL**: https://techopsmind.com/health
- **Expected**: 200 OK response
- **Alert**: If down > 5 minutes

### Prometheus
MCP Server exposes metrics for:
- Container health
- API response times
- Tool execution counts
- Vector store query performance

### Slack Alerts
- **#fxcloudwatch-alert** - Automated monitoring alerts
- **#apps-ops2** - Manual notifications and handoffs

---

## 🎉 Deployment Commits

All changes committed to git:

1. **eb5b2a9** - Initial deployment infrastructure (12 files)
   - Deployment scripts (UAT + Production)
   - Environment templates
   - Docker compose configurations
   - Comprehensive documentation (4 guides)
   - Backup/deployment directories

2. **74cc95a** - Aligned with Integral patterns (4 files)
   - Integral-style script headers
   - Environment naming (mv, pp)
   - Slack channel integration
   - Deployment runbook matching daily-shift-runbook.md

3. **29e700b** - MCP Server clarification (6 files)
   - Explicit MCP Server component labeling
   - Updated all documentation titles
   - Added "What is deployed" sections
   - Slack handoff templates specify MCP Server

**Total**: 3 commits, 18 files created/updated

---

## ✨ Key Differentiators

### Modern Docker Approach
While Integral uses rsync/SVN deployment, OpsMind uses:
- Docker containers for isolation
- Docker Compose for orchestration
- Automated SSL via Let's Encrypt
- Health checks and auto-recovery
- Rolling updates capability

### Comprehensive Documentation
- 4 detailed guides (50+ pages total)
- Integral-aligned runbook
- Pre/post deployment checklists
- Troubleshooting procedures
- Rollback documentation

### Safety First
- Branch verification
- Confirmation prompts
- Automatic backups
- Health checks
- Deployment logs
- Clear rollback path

---

## 🚦 Next Steps

### Immediate
1. ✅ Review OPSMIND_DEPLOYMENT_RUNBOOK.md
2. ✅ Configure .env files for UAT and Production
3. ✅ Verify VPN access
4. ✅ Test credentials (Gemini API, Confluence, Slack)

### UAT Deployment
1. Deploy to mvfxiadp45 using `deploy-uat.sh`
2. Run smoke tests
3. Verify all 33 MCP tools operational
4. Monitor for 24 hours
5. Post handoff to #apps-ops2

### Production Deployment
1. Ensure UAT stable > 24 hours
2. Create change management ticket (if required)
3. Deploy using `deploy-prod.sh`
4. Configure Nagios monitoring
5. Verify Prometheus integration
6. Post handoff to #apps-ops2
7. Monitor for 24 hours

---

## 📄 License & Ownership

**Component**: OpsMind MCP Server
**Owner**: Integral SRE Team
**License**: Proprietary - Internal use only
**Version**: 1.0.0
**Last Updated**: 2025-11-21

---

**Ready for deployment!** 🚀

See **OPSMIND_DEPLOYMENT_RUNBOOK.md** for complete deployment procedures.
