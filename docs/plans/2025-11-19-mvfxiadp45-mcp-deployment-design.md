# OpsMind MCP Server - Production Deployment Design
**Date**: 2025-11-19
**Target**: mvfxiadp45 (UAT), future production servers
**Author**: Claude Code + Simon Aguilera

## Overview

Production-grade MCP server deployment for SRE team access via Gemini CLI. Centralized deployment on mvfxiadp45 with stdio MCP protocol, external data mounting, and minimal internet exposure.

## Requirements

### Business Requirements
- Centralized MCP server accessible by entire SRE team via VPN
- Gemini CLI-based access for operations and querying
- 341,264 vector store entries (1.6GB) available for semantic search
- Production reliability (auto-restart, health monitoring)
- Minimal data exposure to internet (only AI API calls)

### Technical Requirements
- Docker-based deployment on mvfxiadp45
- Standard MCP stdio protocol (no custom TCP needed)
- Data persistence via host filesystem mount
- DNS: opsmind-uat.integral.com (UAT), opsmind.integral.com (PROD)
- HTTPS via nginx (internal SSL certificates)
- No authentication (VPN-protected internal network)

## Architecture

### Network Topology
```
SRE Team Member:
  Local Machine → VPN → Gateway (SSH) → mvfxiadp45
                                           ↓
                                    SSH to mvfxiadp45
                                           ↓
                                    Run Gemini CLI (host)
                                           ↓
                                    docker exec → MCP Container (stdio)
                                           ↓
                                    Vector Store (mounted from host)
                                           ↓
                        Gemini API (internet - only for AI analysis)
```

### Component Architecture
```
mvfxiadp45 Host:
/integral/apps/opsmind/
├── docker-compose.mcp.yml       # Service orchestration
├── Dockerfile.mcp                # MCP server container
├── .env                          # Environment configuration
├── data/                         # Data directory (host mount)
│   ├── knowledge_base/          # 1.6GB ChromaDB vector store
│   ├── alerts.csv               # 26MB historical alerts
│   └── historical.db            # SQLite tracking
├── logs/                         # Container logs
└── deploy-mcp.sh                # Deployment script

Docker Container (opsmind-mcp):
├── Python 3.11 + Poetry
├── OpsMind MCP server (stdio)
├── 33 MCP tools available
├── Mounts: /integral/apps/opsmind/data → /app/integral_sre/data
└── Restart: unless-stopped
```

## Design Decisions

### 1. Stdio MCP Protocol (Not TCP)
**Decision**: Use standard stdio MCP protocol, not custom TCP wrapper

**Rationale**:
- Standard MCP clients (Gemini CLI) expect stdio
- Simpler implementation, no protocol translation needed
- More secure (no network exposure)
- Gemini CLI can exec into container via `docker exec`

**Alternative Rejected**: TCP MCP server on port 47369
- Would require custom protocol wrapper
- Adds complexity without benefit for local execution model

### 2. External Data Mount (Not Bundled)
**Decision**: Mount `/integral/apps/opsmind/data/` from host into container

**Rationale**:
- Data can be updated without rebuilding image
- Faster deployments (710MB not in image)
- Easier backups (standard filesystem tools)
- Follows `/integral/` convention on Integral servers

**Implementation**:
- Initial deployment: SCP `opsmind-data-20251107.tar.gz` to mvfxiadp45
- Extract to `/integral/apps/opsmind/data/`
- Docker volume mount (read-write for auto-ingestion)

### 3. Gemini CLI on Host (Not in Container)
**Decision**: Install Gemini CLI on mvfxiadp45 host, not inside Docker

**Rationale**:
- CLI can exec into any container
- Easier updates (one CLI for multiple services)
- SREs can use for other tools too
- Standard DevOps pattern

### 4. HTTPS with Nginx (Optional for UAT)
**Decision**: Include nginx with HTTPS for browser access to API docs

**Rationale**:
- Allows team to browse API docs at https://opsmind-uat.integral.com/docs
- Can test REST endpoints via browser
- Minimal overhead (nginx:alpine ~8MB)
- Can be disabled if truly MCP-only needed

**Configuration**:
- Internal SSL certificates (self-signed or internal CA)
- Nginx forwards to FastAPI on port 8000
- SSE support for real-time monitoring

### 5. No Authentication (VPN-Protected)
**Decision**: No auth layer, rely on VPN + SSH access control

**Rationale**:
- mvfxiadp45 only accessible via VPN + gateway SSH
- SSH access already controlled by team
- Simpler deployment, no token management
- Can add API keys later if needed

## Data Management

### Initial Data Deployment
```bash
# On local machine
scp opsmind-data-20251107.tar.gz aguileras@gateway:/tmp/

# On gateway
scp /tmp/opsmind-data-20251107.tar.gz mvfxiadp45:/integral/apps/opsmind/

# On mvfxiadp45
cd /integral/apps/opsmind/
tar -xzf opsmind-data-20251107.tar.gz
# Extracts to ./data/knowledge_base/ and ./data/alerts.csv
```

### Data Contents (341,264 entries)
- **slack_messages**: 321,316 alerts (1 year historical)
- **ops_channel_messages**: 18,249 messages (1 year)
- **server_inventory**: 1,545 servers
- **confluence_docs**: 111 documentation pages
- **monitoring_urls**: 43 dashboard URLs

### Backup Strategy
- Compressed backup: 710MB (opsmind-data-YYYYMMDD.tar.gz)
- Schedule: Weekly backups to `/integral/backup/opsmind/`
- Retention: Keep last 4 weekly backups
- Restoration: Extract tar.gz to `/integral/apps/opsmind/data/`

## Deployment Process

### Pre-Deployment (One-Time Setup)
1. Request DNS: `opsmind-uat.integral.com` → mvfxiadp45
2. Obtain SSL certificate (self-signed or internal CA)
3. Create directory: `sudo mkdir -p /integral/apps/opsmind/`
4. Transfer data archive to mvfxiadp45
5. Extract: `tar -xzf opsmind-data-20251107.tar.gz -C /integral/apps/opsmind/`

### Deployment Steps
1. SCP deployment files to mvfxiadp45
2. Run `./deploy-mcp.sh` (checks requirements, builds, starts services)
3. Verify health: `docker-compose -f docker-compose.mcp.yml ps`
4. Test MCP: Run Gemini CLI connection test

### Post-Deployment
1. Configure Gemini CLI on mvfxiadp45
2. Test MCP tools: `gemini mcp call check_server_health`
3. Share access instructions with SRE team
4. Monitor logs: `docker logs opsmind-mcp -f`

## Gemini CLI Integration

### Configuration File
Location: `/home/aguileras/.config/gemini/mcp_servers.json` (on mvfxiadp45)

```json
{
  "mcpServers": {
    "opsmind": {
      "command": "docker",
      "args": ["exec", "-i", "opsmind-mcp", "poetry", "run", "opsmind-server"],
      "description": "OpsMind SRE Operations Platform (341K entries)"
    }
  }
}
```

### Usage Pattern
```bash
# SSH to mvfxiadp45
ssh -J aguileras@GATEWAY_HOST:2222 mvfxiadp45

# Run Gemini CLI
gemini mcp connect opsmind
> check_server_health hostname=ppfxiapp1
> search_knowledge query="database replication lag"
> analyze_alerts service=tpapp025
```

## Security Model

### Access Control Layers
1. **VPN**: Required to reach integral.com network
2. **SSH Gateway**: Multi-hop authentication to mvfxiadp45
3. **Host Access**: SSH key/password to mvfxiadp45
4. **Docker**: Container isolation
5. **No API Auth**: Internal network trust model

### Data Exposure
- ✅ **Stays Internal**: All 341K vector store entries, server inventory, alerts
- ✅ **VPN Only**: No public internet access to MCP server
- ⚠️ **Goes to Internet**: Only Gemini API calls for AI analysis
  - Alert triage analysis
  - Pattern detection
  - Natural language queries
  - **Note**: Gemini receives query + relevant context snippets, not full dataset

### Sensitive Data Handling
- SSH credentials: Stored in .env on host (file permissions 600)
- Slack tokens: In .env, never logged
- Prometheus endpoints: Internal URLs only
- Server hostnames: In vector store but VPN-protected

## Resource Requirements

### mvfxiadp45 Specifications
- **RAM**: 4GB minimum (8GB recommended for embeddings)
- **Disk**: 20GB minimum
  - Docker images: ~2GB
  - Vector store: 1.6GB
  - Logs: ~500MB (with rotation)
  - Headroom: 15GB+
- **CPU**: 4 cores recommended (embedding generation)
- **Network**: VPN connectivity, internal DNS resolution

### Docker Resource Limits
```yaml
opsmind-mcp:
  mem_limit: 6g
  mem_reservation: 2g
  cpus: 4
```

## Monitoring & Operations

### Health Checks
- Docker healthcheck: Memory usage < 2GB
- Auto-restart on failure
- Log rotation: 10MB max, 3 files
- Resource monitoring via OpsMind's built-in monitor

### Logging
- Container logs: `docker logs opsmind-mcp`
- Application logs: `/integral/apps/opsmind/logs/opsmind.log`
- Rotation: Daily, keep 7 days

### Maintenance
- **Updates**: Pull latest code, rebuild image, restart container
- **Data refresh**: Run `scripts/sync_historical_simple.py` (3 hours)
- **Backups**: Weekly tar.gz to `/integral/backup/opsmind/`

## Migration Path: UAT → Production

### UAT (mvfxiadp45)
- DNS: `opsmind-uat.integral.com`
- Testing phase: 2-4 weeks
- Users: SRE team only

### Production (Future)
- Target: Dedicated production server (mvfxiadp-prod or ppfxiadp-prod)
- DNS: `opsmind.integral.com`
- Same deployment pattern
- Tested and validated from UAT

## Risks & Mitigations

### Risk 1: Container Failure
- **Mitigation**: Auto-restart policy + health checks
- **Recovery**: `docker-compose restart opsmind-mcp`

### Risk 2: Data Corruption
- **Mitigation**: Weekly backups, ChromaDB is append-only
- **Recovery**: Restore from tar.gz backup

### Risk 3: Resource Exhaustion
- **Mitigation**: Memory limits, resource monitoring, log rotation
- **Recovery**: Container auto-restart on OOM

### Risk 4: SSH Gateway Issues
- **Mitigation**: MCP server works without SSH (read-only mode)
- **Impact**: Can't execute remote commands, but can query data

## Success Criteria

✅ SRE team can SSH to mvfxiadp45 and run Gemini CLI
✅ MCP server responds to tool calls within 2 seconds
✅ Vector store queries return relevant results
✅ Container survives host reboots (auto-restart)
✅ No data exposure outside VPN network
✅ Logs accessible for debugging

## Next Steps

1. Create Dockerfile.mcp
2. Create docker-compose.mcp.yml
3. Create deploy-mcp.sh script
4. Create Gemini CLI setup guide
5. Test locally
6. Deploy to mvfxiadp45
7. Validate with SRE team

---

**Design Complete. Ready for Implementation.**
