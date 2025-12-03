# OpsMind Deployment Guide

Complete Docker-based deployment for **techopsmind.com**

## 📋 Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+
- Domain name pointing to your server (techopsmind.com)
- Ports 80 and 443 open
- At least 4GB RAM, 20GB disk space

## 🚀 Quick Start

### 1. Configure Environment

```bash
# Copy environment template
cp .env.production.example .env

# Edit with your actual values
nano .env
```

**Required environment variables:**
- `GEMINI_API_KEY` - Your Google Gemini API key
- `CONFLUENCE_URL`, `CONFLUENCE_USER`, `CONFLUENCE_TOKEN` - Confluence access
- `SLACK_BOT_TOKEN`, `SLACK_ALERT_CHANNEL_ID` - Slack integration
- `PROMETHEUS_URL` - Prometheus endpoints
- `CERTBOT_EMAIL` - Email for SSL certificates

### 2. Deploy

```bash
# Make deploy script executable
chmod +x deploy.sh

# Run deployment
./deploy.sh
```

The script will:
1. ✅ Check requirements (Docker, Docker Compose)
2. 🔄 Pull latest code (if git repository)
3. 🔧 Set up environment variables
4. 🏗️ Build Docker images
5. 🚀 Start all services
6. 🔒 Obtain SSL certificates from Let's Encrypt
7. ❤️ Run health checks
8. 📊 Show deployment status

### 3. Verify Deployment

Access your application:
- **Frontend**: https://techopsmind.com
- **API**: https://techopsmind.com/api/status
- **API Docs**: https://techopsmind.com/docs
- **Health**: https://techopsmind.com/health

## 🏗️ Architecture

```
┌─────────────────────────────────────────────┐
│ Internet                                    │
└────────────┬────────────────────────────────┘
             │ Port 443 (HTTPS)
             │ Port 80 (HTTP → HTTPS redirect)
             ↓
┌─────────────────────────────────────────────┐
│ Nginx Reverse Proxy                         │
│ - SSL/TLS termination                       │
│ - Request routing                           │
│ - Static file serving                       │
└─────────┬────────────┬──────────────────────┘
          │            │
          │            ↓
          │   ┌──────────────────┐
          │   │ Frontend         │
          │   │ (React + Nginx)  │
          │   │ Port 80          │
          │   └──────────────────┘
          │
          ↓
┌──────────────────────┐
│ Backend              │
│ (FastAPI + Python)   │
│ Port 8000            │
├──────────────────────┤
│ - MCP Server         │
│ - Tool Endpoints     │
│ - SSE Streaming      │
│ - Vector Store       │
└──────────────────────┘
```

## 📁 Project Structure

```
.
├── docker-compose.web.yml      # Multi-service orchestration
├── deploy.sh                    # Automated deployment script
├── .env.production.example      # Environment template
│
├── backend/
│   ├── Dockerfile               # Backend container config
│   ├── .dockerignore           # Build exclusions
│   └── main.py                 # FastAPI application
│
├── frontend/
│   ├── Dockerfile               # Frontend multi-stage build
│   ├── .dockerignore           # Build exclusions
│   ├── nginx.conf              # SPA routing config
│   └── src/                    # React application
│
└── nginx/
    ├── nginx.conf              # Main nginx config
    └── conf.d/
        └── techopsmind.conf    # Domain-specific config
```

## 🛠️ Manual Deployment

If you prefer manual control:

### Build Images

```bash
docker-compose -f docker-compose.web.yml -p opsmind build
```

### Start Services

```bash
docker-compose -f docker-compose.web.yml -p opsmind up -d
```

### Obtain SSL Certificates

```bash
# Start nginx for certbot challenge
docker-compose -f docker-compose.web.yml -p opsmind up -d nginx

# Request certificate
docker-compose -f docker-compose.web.yml -p opsmind run --rm certbot certonly \
  --webroot \
  --webroot-path=/var/www/certbot \
  --email admin@techopsmind.com \
  --agree-tos \
  --no-eff-email \
  -d techopsmind.com \
  -d www.techopsmind.com

# Restart nginx with SSL
docker-compose -f docker-compose.web.yml -p opsmind restart nginx
```

## 📊 Management Commands

### View Logs

```bash
# All services
docker-compose -f docker-compose.web.yml -p opsmind logs -f

# Specific service
docker-compose -f docker-compose.web.yml -p opsmind logs -f backend
docker-compose -f docker-compose.web.yml -p opsmind logs -f frontend
docker-compose -f docker-compose.web.yml -p opsmind logs -f nginx
```

### Check Status

```bash
docker-compose -f docker-compose.web.yml -p opsmind ps
```

### Restart Services

```bash
# All services
docker-compose -f docker-compose.web.yml -p opsmind restart

# Specific service
docker-compose -f docker-compose.web.yml -p opsmind restart backend
```

### Stop Services

```bash
docker-compose -f docker-compose.web.yml -p opsmind down
```

### Update Deployment

```bash
# Pull latest code
git pull origin main

# Rebuild and restart
docker-compose -f docker-compose.web.yml -p opsmind up -d --build
```

## 🔒 SSL Certificate Renewal

Certificates auto-renew via the certbot container (checks twice daily). Manual renewal:

```bash
docker-compose -f docker-compose.web.yml -p opsmind run --rm certbot renew
docker-compose -f docker-compose.web.yml -p opsmind restart nginx
```

## 🐛 Troubleshooting

### Backend Won't Start

```bash
# Check logs
docker-compose -f docker-compose.web.yml -p opsmind logs backend

# Common issues:
# - Missing environment variables in .env
# - Invalid API keys
# - Port 8000 already in use
```

### Frontend Build Fails

```bash
# Check frontend logs
docker-compose -f docker-compose.web.yml -p opsmind logs frontend

# Common issues:
# - Node modules dependency conflicts
# - TypeScript errors (check frontend/src)
# - Out of memory (increase Docker resources)
```

### SSL Certificate Fails

```bash
# Ensure DNS is pointing to server
dig techopsmind.com

# Check nginx is accessible
curl http://techopsmind.com/.well-known/acme-challenge/test

# Verify certbot logs
docker-compose -f docker-compose.web.yml -p opsmind logs certbot
```

### 502 Bad Gateway

```bash
# Check if backend is healthy
curl http://localhost:8000/health

# Check nginx config
docker-compose -f docker-compose.web.yml -p opsmind exec nginx nginx -t

# Check backend container
docker-compose -f docker-compose.web.yml -p opsmind ps backend
```

## 📈 Performance Tuning

### Nginx Workers

Edit `nginx/nginx.conf`:
```nginx
worker_processes auto;  # Set to number of CPU cores
worker_connections 2048;  # Increase for high traffic
```

### Backend Scaling

Scale backend horizontally:
```bash
docker-compose -f docker-compose.web.yml -p opsmind up -d --scale backend=3
```

Update nginx upstream in `nginx/conf.d/techopsmind.conf`:
```nginx
upstream backend {
    server backend:8000;
    server backend:8000;
    server backend:8000;
}
```

### Resource Limits

Add to docker-compose.web.yml:
```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
```

## 🔐 Security Checklist

- [x] SSL/TLS certificates configured
- [x] HTTPS redirect enabled
- [x] Security headers added
- [x] CORS configured for domain only
- [ ] Firewall configured (ports 80, 443 only)
- [ ] SSH key-based authentication
- [ ] Regular security updates (`apt update && apt upgrade`)
- [ ] Secrets in `.env` not in version control
- [ ] Rate limiting configured (optional)
- [ ] DDoS protection (Cloudflare recommended)

## 📝 Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `DOMAIN` | Yes | Your domain name |
| `ALLOWED_ORIGINS` | Yes | CORS allowed origins |
| `VITE_API_BASE_URL` | Yes | Frontend API URL |
| `GEMINI_API_KEY` | Yes | Google Gemini API key |
| `CONFLUENCE_URL` | Yes | Confluence instance URL |
| `CONFLUENCE_USER` | Yes | Confluence username |
| `CONFLUENCE_TOKEN` | Yes | Confluence API token |
| `SLACK_BOT_TOKEN` | Yes | Slack bot token |
| `SLACK_ALERT_CHANNEL_ID` | Yes | Slack channel ID |
| `PROMETHEUS_URL` | No | Primary Prometheus URL |
| `SSH_GATEWAY_HOST` | No | SSH gateway host |
| `OPSGENIE_API_KEY` | No | OpsGenie API key |
| `LOG_LEVEL` | No | Logging level (default: INFO) |

## 🆘 Support

For issues or questions:
1. Check logs: `docker-compose -f docker-compose.web.yml -p opsmind logs`
2. Review [troubleshooting section](#-troubleshooting)
3. Check backend health: `curl https://techopsmind.com/health`
4. Verify SSL: `openssl s_client -connect techopsmind.com:443`

## 📄 License

Proprietary - Internal use only
