# 🚀 OpsMind MCP Server - Deployment Quick Reference

**Quick guide for deploying OpsMind MCP Server to UAT and Production environments.**

**What is OpsMind MCP Server?**
- Model Context Protocol (MCP) Server with 33 operational tools
- FastAPI backend exposing MCP tools via REST API
- React web frontend for tool management
- Vector store with 341K entries for ops intelligence
- Integrated with Integral infrastructure (Nagios, Prometheus, Slack)

**Integrated with Integral Infrastructure:**
- Follows Integral naming conventions (`mv` = UAT, `pp` = Production)
- Aligned with `daily-shift-runbook.md` procedures
- Uses Integral Slack channels (#apps-ops2, #fxcloudwatch-alert)
- Integrates with existing Nagios/Prometheus monitoring

---

## 📦 What's New

OpsMind is now ready for multi-environment deployment with:

✅ **UAT Environment** - Testing and validation
✅ **Production Environment** - Live deployment
✅ **Automated deployment scripts** - One-command deployment
✅ **Environment-specific configurations** - Isolated settings
✅ **Automatic backups** - Safety before deployment
✅ **Health checks** - Verify deployment success
✅ **SSL automation** - Let's Encrypt integration

---

## 📁 New Files Created

### Deployment Scripts
- `deploy-uat.sh` - UAT deployment automation
- `deploy-prod.sh` - Production deployment automation (with safety checks)

### Environment Configurations
- `.env.uat` - UAT environment template
- `.env.production` - Production environment template

### Docker Compose
- `docker-compose.uat.yml` - UAT-specific docker configuration
- `docker-compose.web.yml` - Production docker configuration (existing)

### Documentation
- `DEPLOYMENT_GUIDE.md` - Complete deployment guide (20+ pages)
- `DEPLOYMENT_CHECKLIST.md` - Pre/post deployment checklists
- `DEPLOYMENT_README.md` - This file

---

## 🎯 Quick Start

### UAT Deployment

```bash
# 1. Configure environment
cp .env.uat .env
nano .env  # Add your credentials

# 2. Deploy
chmod +x deploy-uat.sh
./deploy-uat.sh

# 3. Verify
curl http://localhost:8000/health
```

### Production Deployment

```bash
# 1. Configure environment
cp .env.production .env
nano .env  # Add your credentials

# 2. Deploy (requires confirmation)
chmod +x deploy-prod.sh
./deploy-prod.sh  # Type "DEPLOY TO PRODUCTION" to confirm

# 3. Verify
curl https://techopsmind.com/health
```

---

## 🔑 Required Credentials

Before deployment, ensure you have:

| Credential | Purpose | Where to Get |
|-----------|---------|--------------|
| `GEMINI_API_KEY` | AI analysis | https://ai.google.dev/ |
| `CONFLUENCE_TOKEN` | Documentation sync | Confluence API tokens |
| `SLACK_BOT_TOKEN` | Alert ingestion | Slack App OAuth |
| `SSH_GATEWAY_PASSWORD` | Infrastructure access | Ops team |
| `CERTBOT_EMAIL` | SSL certificates | Your email |

---

## 📋 Deployment Checklist

### Before Deployment

- [ ] Git repository is up-to-date
- [ ] All tests passing (`poetry run pytest`)
- [ ] Environment file configured (`.env.uat` or `.env.production`)
- [ ] All credentials set
- [ ] Server has Docker & Docker Compose
- [ ] Ports 80 and 443 open
- [ ] DNS pointing to server (for SSL)

### After Deployment

- [ ] All containers running
- [ ] Health endpoint responding
- [ ] Frontend loads in browser
- [ ] API documentation accessible
- [ ] MCP tools operational
- [ ] Vector store data loaded (341K entries)
- [ ] SSL certificate valid (Production)

---

## 📊 Environment Comparison

| Feature | UAT | Production |
|---------|-----|------------|
| **Domain** | uat.opsmind.com | techopsmind.com |
| **Branch** | refactor/company-agnostic | main |
| **Log Level** | DEBUG | INFO |
| **Confirmation** | Single prompt | "DEPLOY TO PRODUCTION" |
| **Backup** | Automatic | Automatic + Manual recommended |
| **SSL** | Optional | Required |
| **Monitoring** | Basic | 24-hour active monitoring |

---

## 🛠️ Common Commands

### View Status
```bash
docker-compose ps
```

### View Logs
```bash
# All logs
docker-compose logs -f

# Backend only
docker-compose logs -f backend

# Last 100 lines
docker-compose logs --tail=100 backend
```

### Restart Services
```bash
# Restart all
docker-compose restart

# Restart specific service
docker-compose restart backend
```

### Stop Services
```bash
docker-compose down
```

### Update Deployment
```bash
git pull origin main
./deploy-prod.sh
```

---

## 🔍 Verification Commands

### Test Health
```bash
curl http://localhost:8000/health
curl http://localhost:8000/api/status
```

### Test API Endpoints
```bash
# Server search
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "Tokyo servers", "limit": 5}' | jq

# Tool execution
curl -X POST http://localhost:8000/api/tools/lookup_server_info \
  -H "Content-Type: application/json" \
  -d '{"hostname": "ppfxiapp4"}' | jq
```

### Check Vector Store
```bash
# Check logs for data loading
docker-compose logs backend | grep -E "ChromaDB|knowledge_base"

# Expected: 341,264 entries
# - 321,316 Slack alerts
# - 18,249 ops messages
# - 1,545 servers
# - 111 Confluence docs
# - 43 monitoring URLs
```

---

## ⚠️ Production Safety Features

The production deployment script includes:

1. **Branch Verification** - Must deploy from `main` branch
2. **Confirmation Required** - Type "DEPLOY TO PRODUCTION"
3. **Uncommitted Changes Check** - Git must be clean
4. **Automatic Backup** - Data backed up before deployment
5. **Environment Validation** - All required variables checked
6. **Health Checks** - Services verified after deployment
7. **Smoke Tests** - Critical functionality tested
8. **Deployment Log** - Activity logged for audit

---

## 🔄 Rollback Procedure

If deployment fails:

```bash
# 1. Stop services
docker-compose down

# 2. Find backup
ls -lt backups/

# 3. Restore data
BACKUP_DIR="backups/prod-YYYYMMDD-HHMMSS"
docker volume create opsmind_backend-data
docker run --rm \
  -v opsmind_backend-data:/target \
  -v $(pwd)/$BACKUP_DIR:/backup:ro \
  alpine sh -c "cd /target && tar xzf /backup/backend-data.tar.gz"

# 4. Revert code
git checkout <previous-commit>

# 5. Redeploy
./deploy-prod.sh
```

---

## 📖 Full Documentation

For complete details, see:

- **[OPSMIND_DEPLOYMENT_RUNBOOK.md](./OPSMIND_DEPLOYMENT_RUNBOOK.md)** - Integral-aligned deployment runbook ⭐ **START HERE**
- **[DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)** - Complete deployment procedures (20+ pages)
- **[DEPLOYMENT_CHECKLIST.md](./DEPLOYMENT_CHECKLIST.md)** - Detailed checklists
- **[DEPLOYMENT.md](./DEPLOYMENT.md)** - Docker-specific documentation
- **[CLAUDE.md](./CLAUDE.md)** - Architecture and technical details

### Integral Infrastructure Documentation
- **../integral/daily-shift-runbook.md** - Daily SRE shift procedures
- **../integral/CLAUDE.md** - Integral infrastructure overview
- **../integral/software/integral/ops/scripts/** - Operations scripts (65+ categories)

---

## 🆘 Troubleshooting

### Backend Won't Start
```bash
# Check logs
docker-compose logs backend --tail=100

# Common fix: Check environment variables
cat .env | grep -E "GEMINI_API_KEY|CONFLUENCE_TOKEN"
```

### SSL Certificate Fails
```bash
# Verify DNS
dig techopsmind.com

# Manual certificate request
docker-compose run --rm certbot certonly \
  --webroot --webroot-path=/var/www/certbot \
  --email admin@techopsmind.com \
  --agree-tos -d techopsmind.com
```

### 502 Bad Gateway
```bash
# Check backend health
curl http://localhost:8000/health

# Restart nginx
docker-compose restart nginx
```

---

## 📞 Support

For issues or questions:

1. Check logs: `docker-compose logs -f`
2. Review [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)
3. Review [TROUBLESHOOTING.md](./docs/TROUBLESHOOTING.md)
4. Contact Ops team

---

## 🎉 Success Criteria

Deployment is successful when:

✅ All containers healthy
✅ Health endpoints responding
✅ Frontend accessible
✅ API documentation loads
✅ MCP tools operational (33 tools)
✅ Vector store loaded (341K entries)
✅ No critical errors in logs
✅ SSL certificate valid (Production)

---

**Quick Links**:
- UAT: https://uat.opsmind.com
- Production: https://techopsmind.com
- API Docs: https://techopsmind.com/docs
- Health: https://techopsmind.com/health

**Last Updated**: 2025-11-21
**Version**: 1.0.0
