# OpsMind MCP Server - Deployment Guide

Complete guide for deploying OpsMind MCP Server to UAT and Production environments.

**Component Overview:**
- **MCP Server**: Model Context Protocol server with 33 operational tools
- **Backend**: FastAPI with REST API + SSE streaming
- **Frontend**: React web UI for tool management and monitoring
- **Vector Store**: 341,264 entries (alerts, ops messages, servers, docs)
- **Integration**: Prometheus, Nagios, Slack, Confluence

---

## 📚 Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Quick Start](#quick-start)
4. [UAT Deployment](#uat-deployment)
5. [Production Deployment](#production-deployment)
6. [Environment Configuration](#environment-configuration)
7. [Post-Deployment](#post-deployment)
8. [Troubleshooting](#troubleshooting)
9. [Rollback](#rollback)

---

## 🎯 Overview

OpsMind supports multi-environment deployments:

| Environment | Purpose | Domain | Branch | Script |
|------------|---------|---------|---------|--------|
| **Development** | Local dev | localhost:5173 | any | `npm run dev` |
| **UAT** | Testing | uat.opsmind.com | refactor/company-agnostic | `./deploy-uat.sh` |
| **Production** | Live | techopsmind.com | main | `./deploy-prod.sh` |

**Architecture**: Docker-based deployment with:
- **Backend**: FastAPI (Python 3.11) on port 8000
- **Frontend**: React SPA (Nginx)
- **Nginx**: Reverse proxy with SSL
- **Certbot**: Automatic SSL renewal

---

## 📋 Prerequisites

### Server Requirements

**Minimum Specs**:
- 4GB RAM
- 20GB disk space
- Ubuntu 20.04+ or similar Linux
- Docker 20.10+
- Docker Compose 2.0+
- Ports 80 and 443 open

**Recommended Specs**:
- 8GB RAM
- 50GB disk space
- 2+ CPU cores

### Required Access

- [x] SSH access to deployment server
- [x] Git repository access
- [x] Gemini API key
- [x] Confluence API token
- [x] Slack bot token
- [x] SSH gateway credentials (for infrastructure access)
- [x] Domain DNS management (for SSL)

### Network Requirements

- [x] VPN access (for Prometheus/SSH operations)
- [x] Firewall rules: Allow ports 80, 443
- [x] DNS A record pointing to server
- [x] HTTPS port accessible for Let's Encrypt

---

## 🚀 Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/opsmind/opsmind.git
cd opsmind
```

### 2. Choose Environment

**For UAT:**
```bash
cp .env.uat .env
nano .env  # Fill in credentials
./deploy-uat.sh
```

**For Production:**
```bash
cp .env.production .env
nano .env  # Fill in credentials
./deploy-prod.sh
```

### 3. Verify Deployment

```bash
# Check container status
docker-compose ps

# Check health
curl http://localhost:8000/health

# View logs
docker-compose logs -f backend
```

---

## 🧪 UAT Deployment

### Step-by-Step Guide

#### 1. Prepare Environment

```bash
# Connect to UAT server
ssh user@uat-server.com

# Navigate to project
cd /opt/opsmind

# Ensure on correct branch
git checkout refactor/company-agnostic
git pull origin refactor/company-agnostic
```

#### 2. Configure Environment

```bash
# Copy UAT template
cp .env.uat .env

# Edit configuration
nano .env
```

**Critical Variables**:
```bash
DOMAIN=uat.opsmind.com
GEMINI_API_KEY=your_key_here
CONFLUENCE_TOKEN=your_token_here
SLACK_BOT_TOKEN=xoxb-your-token
SSH_GATEWAY_PASSWORD=your_password
```

#### 3. Run Pre-Deployment Tests

```bash
# Run tests locally
poetry install
poetry run pytest -v

# Check code quality
poetry run ruff check opsmind/
```

#### 4. Deploy

```bash
# Make script executable
chmod +x deploy-uat.sh

# Run deployment
./deploy-uat.sh
```

**What the script does**:
1. ✅ Checks requirements (Docker, Docker Compose)
2. ✅ Validates git branch
3. ✅ Pulls latest code
4. ✅ Validates environment variables
5. ✅ Backs up existing data
6. ✅ Builds Docker images
7. ✅ Starts services
8. ✅ Runs health checks
9. ✅ Runs smoke tests
10. ✅ Shows status report

#### 5. Post-Deployment

See [Post-Deployment](#post-deployment) section below.

### UAT-Specific Commands

```bash
# View logs
docker-compose -f docker-compose.uat.yml -p opsmind-uat logs -f

# Restart service
docker-compose -f docker-compose.uat.yml -p opsmind-uat restart backend

# Stop all
docker-compose -f docker-compose.uat.yml -p opsmind-uat down

# Check status
docker-compose -f docker-compose.uat.yml -p opsmind-uat ps
```

---

## 🔥 Production Deployment

### Critical Requirements

- ✅ **Must deploy from `main` branch**
- ✅ **No uncommitted changes allowed**
- ✅ **Requires typing "DEPLOY TO PRODUCTION" to confirm**
- ✅ **Automatic backup before deployment**
- ✅ **All tests must pass**

### Step-by-Step Guide

#### 1. Pre-Deployment Checklist

```bash
# Verify you're on main branch
git branch --show-current  # Must be 'main'

# Ensure no uncommitted changes
git status  # Must be clean

# Pull latest
git pull origin main

# Run full test suite
poetry run pytest -v
poetry run ruff check opsmind/ tests/
poetry run mypy opsmind/
```

#### 2. Configure Environment

```bash
# Copy production template
cp .env.production .env

# Edit configuration
nano .env
```

**Critical Settings for Production**:
```bash
DOMAIN=techopsmind.com
ENVIRONMENT=production
LOG_LEVEL=INFO  # Not DEBUG
ALLOWED_ORIGINS=https://techopsmind.com,https://www.techopsmind.com
```

#### 3. Manual Backup (Recommended)

```bash
# Create backup directory
BACKUP_DIR="./backups/manual-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"

# Backup Docker volumes
docker run --rm \
  -v opsmind_backend-data:/source:ro \
  -v $(pwd)/$BACKUP_DIR:/backup \
  alpine tar czf /backup/backend-data.tar.gz -C /source .

echo "Backup created: $BACKUP_DIR"
```

#### 4. Deploy

```bash
# Make script executable
chmod +x deploy-prod.sh

# Run production deployment
./deploy-prod.sh
```

**You will be prompted**:
1. Type `DEPLOY TO PRODUCTION` to confirm
2. Confirm branch (must be main)
3. Confirm environment variables
4. Confirm SSL setup

**What the script does**:
1. 🔒 Shows production warning banner
2. ✅ Requires confirmation
3. ✅ Validates branch is `main`
4. ✅ Checks for uncommitted changes
5. ✅ Validates environment config
6. ✅ Creates automatic backup
7. ✅ Builds Docker images
8. ✅ Starts services
9. ✅ Configures SSL certificates
10. ✅ Runs health checks
11. ✅ Runs production smoke tests
12. ✅ Creates deployment log
13. ✅ Shows post-deployment instructions

#### 5. Post-Deployment Monitoring

**First 30 minutes** - Active monitoring:
```bash
# Watch logs continuously
docker-compose logs -f backend

# Monitor errors
docker-compose logs backend | grep -i error

# Check resource usage
docker stats

# Monitor HTTP requests
docker-compose logs nginx | grep -E "GET|POST"
```

**First 24 hours** - Periodic checks:
- Every 2 hours: Check logs for errors
- Every 4 hours: Verify vector store queries
- Every 6 hours: Check disk space and memory
- Daily: Verify backup completion

---

## ⚙️ Environment Configuration

### Environment Files

| File | Purpose | Required Variables |
|------|---------|-------------------|
| `.env.example` | Template | Reference only |
| `.env.uat` | UAT config | See below |
| `.env.production` | Prod config | See below |

### Required Variables

**Critical (Must be set)**:
```bash
GEMINI_API_KEY          # Google Gemini AI API key
CONFLUENCE_TOKEN        # Confluence API token
SLACK_BOT_TOKEN         # Slack bot OAuth token
SSH_GATEWAY_PASSWORD    # SSH gateway password
```

**Important (Recommended)**:
```bash
SLACK_ALERT_CHANNEL_ID  # Critical alerts channel
SLACK_OPS_CHANNEL_ID    # Ops channel for messages
PROMETHEUS_URL          # Primary Prometheus endpoint
DOMAIN                  # Domain name for SSL
CERTBOT_EMAIL          # Email for SSL certificates
```

**Optional**:
```bash
OPSGENIE_API_KEY       # For incident integration
LOG_LEVEL              # DEBUG/INFO/WARNING (default: INFO)
ENABLE_HOURLY_INGESTION # Auto-ingestion (default: true)
```

### Prometheus URLs (5 Regions)

```bash
PROMETHEUS_URL=http://data1.integral.com          # NY/Primary
PROMETHEUS_LD4_URL=http://data4.integral.com      # London
PROMETHEUS_TY3_URL=http://data3.integral.com      # Tokyo
PROMETHEUS_SG_URL=http://prometheus.sg.integral.com  # Singapore
PROMETHEUS_UAT_URL=http://data2.integral.com      # UAT
```

### SSH Gateway Configuration

```bash
SSH_GATEWAY_HOST=GATEWAY_HOST
SSH_GATEWAY_PORT=2222
SSH_GATEWAY_USER=aguileras
SSH_GATEWAY_PASSWORD=your_password_here
USE_SSH_MONITORING=true
```

---

## ✅ Post-Deployment

### Immediate Verification (0-5 min)

```bash
# 1. Check all containers running
docker-compose ps

# 2. Test health endpoints
curl http://localhost:8000/health
curl http://localhost:8000/api/status

# 3. Check for errors
docker-compose logs backend --tail=100 | grep -i error

# 4. Verify SSL (Production only)
curl -I https://techopsmind.com
```

### Functional Testing (5-15 min)

```bash
# Test API endpoints
curl http://localhost:8000/api/status | jq

# Test server search
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "Tokyo servers", "limit": 5}' | jq

# Test tool execution
curl -X POST http://localhost:8000/api/tools/lookup_server_info \
  -H "Content-Type: application/json" \
  -d '{"hostname": "ppfxiapp4"}' | jq
```

### Vector Store Verification

```bash
# Check logs for vector store initialization
docker-compose logs backend | grep -E "ChromaDB|knowledge_base|vector"

# Expected entries:
# - 321,316 Slack alerts
# - 18,249 ops messages
# - 1,545 servers
# - 111 Confluence docs
# - 43 monitoring URLs
```

### MCP Tools Verification

Test critical tools:

```bash
# 1. lookup_server_info
curl -X POST http://localhost:8000/api/tools/lookup_server_info \
  -H "Content-Type: application/json" \
  -d '{"hostname": "ppfxidb1"}'

# 2. search_inventory
curl -X POST http://localhost:8000/api/tools/search_inventory \
  -H "Content-Type: application/json" \
  -d '{"query": "JBoss London servers", "region": "LDN"}'

# 3. check_server_health
curl -X POST http://localhost:8000/api/tools/check_server_health \
  -H "Content-Type: application/json" \
  -d '{"hostname": "lpapp043"}'
```

### Browser Testing

Open in browser:
- Frontend: https://techopsmind.com (or UAT URL)
- API Docs: https://techopsmind.com/docs
- Health: https://techopsmind.com/health

**Test features**:
1. Dashboard loads
2. Server search works
3. Command palette (Cmd+K) opens
4. Tool execution works
5. Real-time SSE events display

---

## 🔧 Troubleshooting

### Common Issues

#### 1. Backend Container Won't Start

```bash
# Check logs
docker-compose logs backend --tail=100

# Common causes:
# - Missing environment variable
# - Invalid API key
# - Port 8000 already in use
# - Memory insufficient

# Fix: Check .env file
cat .env | grep -E "GEMINI_API_KEY|CONFLUENCE_TOKEN"

# Fix: Kill process on port 8000
lsof -ti:8000 | xargs kill -9
```

#### 2. SSL Certificate Fails

```bash
# Verify DNS
dig techopsmind.com

# Should show your server IP

# Test port 80 accessible
curl http://techopsmind.com/.well-known/acme-challenge/test

# Manual certificate request
docker-compose run --rm certbot certonly \
  --webroot --webroot-path=/var/www/certbot \
  --email admin@techopsmind.com \
  --agree-tos -d techopsmind.com
```

#### 3. Frontend Build Fails

```bash
# Check frontend logs
docker-compose logs frontend

# Common causes:
# - Node version mismatch
# - VITE_API_BASE_URL not set
# - Memory during build

# Fix: Rebuild with more memory
docker-compose build --no-cache frontend --memory=4g
```

#### 4. Vector Store Not Loading

```bash
# Check if data directory exists
docker-compose exec backend ls -la /app/integral_sre/data/knowledge_base

# If missing, re-sync
docker-compose exec backend poetry run python -m opsmind.knowledge_base sync

# Check ChromaDB logs
docker-compose logs backend | grep -i chroma
```

#### 5. 502 Bad Gateway

```bash
# Check if backend is running
curl http://localhost:8000/health

# Check nginx config
docker-compose exec nginx nginx -t

# Restart nginx
docker-compose restart nginx
```

### Logs Analysis

```bash
# Backend errors
docker-compose logs backend | grep -i error

# Nginx access logs
docker-compose logs nginx | tail -100

# All containers
docker-compose logs --tail=50

# Follow logs in real-time
docker-compose logs -f backend
```

---

## 🔄 Rollback Procedure

### Immediate Rollback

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
git log --oneline -5  # Find previous commit
git checkout <previous-commit-hash>

# 5. Redeploy
./deploy-prod.sh
```

### Partial Rollback (Service-Specific)

```bash
# Restart single service
docker-compose restart backend

# Rebuild and restart
docker-compose up -d --build backend

# Scale down temporarily
docker-compose scale backend=0
```

---

## 📊 Monitoring & Maintenance

### Daily Checks

```bash
# Health status
curl http://localhost:8000/health

# Disk usage
df -h

# Memory usage
free -h

# Container status
docker-compose ps

# Recent errors
docker-compose logs backend --since 24h | grep -i error
```

### Weekly Maintenance

```bash
# Update SSL certificates (automatic via certbot)
docker-compose run --rm certbot renew

# Clean up old Docker images
docker image prune -a

# Backup vector store
cd integral_sre/data
tar -czf ../../backups/data-$(date +%Y%m%d).tar.gz knowledge_base/

# Review logs
docker-compose logs --since 168h > logs/weekly-$(date +%Y%m%d).log
```

### Performance Monitoring

```bash
# Container resource usage
docker stats --no-stream

# API response times
time curl -s http://localhost:8000/health

# Database size
docker-compose exec backend du -sh /app/integral_sre/data/knowledge_base
```

---

## 📞 Support & Resources

### Documentation
- [CLAUDE.MD](./CLAUDE.md) - Architecture and technical details
- [DEPLOYMENT.MD](./DEPLOYMENT.md) - Docker deployment specifics
- [RUNBOOK.MD](./docs/RUNBOOK.md) - Operations procedures
- [TROUBLESHOOTING.MD](./docs/TROUBLESHOOTING.md) - Common issues

### Deployment Files
- `deploy-uat.sh` - UAT deployment script
- `deploy-prod.sh` - Production deployment script
- `docker-compose.uat.yml` - UAT docker config
- `docker-compose.web.yml` - Production docker config
- `.env.uat` - UAT environment template
- `.env.production` - Production environment template

### Quick Commands Reference

```bash
# Deploy UAT
./deploy-uat.sh

# Deploy Production
./deploy-prod.sh

# Check status
docker-compose ps

# View logs
docker-compose logs -f [service]

# Restart service
docker-compose restart [service]

# Stop all
docker-compose down

# Update and redeploy
git pull && ./deploy-prod.sh
```

---

**Last Updated**: 2025-11-21
**Version**: 1.0.0
**Maintainer**: OpsMind Team
