# OpsMind Documentation Hub

**Last Updated**: November 11, 2025  
**Current Version**: v1.0.0  
**Status**: ✅ Production Ready  
**Branch**: refactor/company-agnostic

---

## 📋 Quick Navigation

### 🚀 Getting Started
- **[OPSMIND_SETUP_GUIDE.md](./OPSMIND_SETUP_GUIDE.md)** ⭐ **START HERE** - Complete setup with backup restore, MCP server interaction, Git workflow
- **[README.md](./README.md)** - Project overview, architecture, features
- **[CLAUDE.md](./CLAUDE.md)** - Claude Code integration, architecture deep dive, technical patterns

### 🛠️ Deployment & Operations
- **[DEPLOYMENT.md](./DEPLOYMENT.md)** - Production deployment with Docker, SSL, health checks
- **[docs/RUNBOOK.md](./docs/RUNBOOK.md)** - Comprehensive operations procedures (v6.2)
- **[docs/RUNBOOK_SIMPLIFIED.md](./docs/RUNBOOK_SIMPLIFIED.md)** - Manual SSH operations guide

### 📚 Technical Reference
- **[docs/MCP_TOOLS_COMPLETE_REFERENCE.md](./docs/MCP_TOOLS_COMPLETE_REFERENCE.md)** - All 33 MCP tools detailed
- **[docs/DEVELOPMENT.md](./docs/DEVELOPMENT.md)** - Development guide and infrastructure knowledge
- **[docs/DASHBOARD.md](./docs/DASHBOARD.md)** - Dashboard design and implementation status
- **[docs/TROUBLESHOOTING.md](./docs/TROUBLESHOOTING.md)** - Common issues and solutions

### 🔗 Integration Guides
- **[docs/integrations/SLACK_SETUP_GUIDE.md](./docs/integrations/)** - Slack configuration
- **[docs/integrations/](./docs/integrations/)** - All integration guides

### 📊 Supporting Documentation
- **[docs/data/](./docs/data/)** - Server inventory CSV files (1,545 servers)
- **[docs/plans/](./docs/plans/)** - Architecture and implementation plans
- **[docs/status/](./docs/status/)** - Status tracking files
- **[docs/archived/](./docs/archived/)** - Previous session reports & summaries

---

## 📦 What's in the Backup

**File**: `opsmind-data-20251107.tar.gz` (710MB compressed)

**Contents**: 341,264 vector store entries
- 321,316 Slack alerts (1 year)
- 18,249 ops channel messages
- 1,545 server inventory entries
- 111 Confluence documentation pages
- 43 monitoring dashboard URLs

**Restore**: See [OPSMIND_SETUP_GUIDE.md § Backup Location & Structure](./OPSMIND_SETUP_GUIDE.md#-backup-location--structure)

---

## 🏗️ Project Structure

```
opsmind/                        # Python MCP server (31 modules, 33 tools)
backend/                        # FastAPI backend (13 endpoints)
frontend/                       # React TypeScript frontend
dashboard/                      # Go terminal dashboard (Bubbletea TUI)
plugins/                        # Plugin architecture (Integral)
tests/                          # Test suite
docs/
├── RUNBOOK.md                 # ✅ Operations procedures
├── MCP_TOOLS_COMPLETE_REFERENCE.md
├── DEVELOPMENT.md
├── TROUBLESHOOTING.md
├── archived/                  # Old session reports (cleaned up)
├── data/                      # Server inventory CSVs
├── integrations/              # Slack, OpsGenie, etc.
├── plans/                     # Architecture plans
└── status/                    # Status tracking
OPSMIND_SETUP_GUIDE.md        # ⭐ **START HERE**
CLAUDE.md                      # Claude Code integration
DEPLOYMENT.md                  # Production guide
README.md                      # Project overview
```

---

## 🎯 Core Components

### Python Backend (opsmind/)
- **33 MCP Tools**: Infrastructure monitoring, alerts, vector store, Prometheus
- **31 Modules**: Knowledge base, SSH, integrations, monitoring
- **Entry Point**: `opsmind/mcp_server.py`

### FastAPI Backend (backend/)
- **13 Endpoints**: Status, search, tools, real-time events (SSE)
- **4 Routers**: status, search, tools, events
- **Integration**: Wraps opsmind MCP server

### React Frontend (frontend/)
- **Modern UI**: TypeScript, Vite 7, TailwindCSS, React Query
- **4 Pages**: Dashboard, ServerList, Alerts, + components
- **Features**: Real-time SSE, command palette, semantic search

### Go Dashboard (dashboard/)
- **Terminal UI**: Bubbletea TUI framework
- **Status**: v0.6.0 ✅ Production Ready
- **Build**: `cd dashboard && go build -o integral-sre-dashboard`

---

## 🚀 Quick Commands

```bash
# Setup
tar -xzf opsmind-data-20251107.tar.gz -C ./
docker-compose up -d

# MCP Server
poetry run opsmind-server

# Web Stack
cd backend && poetry run uvicorn main:app --reload
cd frontend && npm run dev

# Tests
poetry run pytest

# Production Deploy
./deploy.sh
```

---

## 📊 Current Scale

- **Infrastructure**: 1,545 servers across 6 datacenters
- **Vector Store**: 341,264 entries (6 collections)
- **MCP Tools**: 33 production-ready tools
- **Monitoring**: 5 regional Prometheus instances
- **Slack Integration**: 1 year historical data (321K+ alerts)

---

## 📁 Archived Documentation

Old session reports and summaries have been moved to `docs/archived/`:
- ✅ `COMPLETE_DAY_SUMMARY.md` - Moved
- ✅ `FINAL_SESSION_REPORT.txt` - Moved
- ✅ `FINAL_SUMMARY.txt` - Moved
- ✅ `DEMO.md` - Moved (demo presentation)
- ✅ `PROJECT_STATE.md` - Moved (outdated v0.7.1)

These files document historical work and are preserved for reference but not active in the main documentation flow.

---

## 🔄 Support & Resources

- **Need help?** Start with [OPSMIND_SETUP_GUIDE.md](./OPSMIND_SETUP_GUIDE.md)
- **Operational issues?** See [docs/TROUBLESHOOTING.md](./docs/TROUBLESHOOTING.md)
- **Operations procedures?** See [docs/RUNBOOK.md](./docs/RUNBOOK.md)
- **Building features?** See [docs/DEVELOPMENT.md](./docs/DEVELOPMENT.md)
- **Looking for old notes?** See [docs/archived/](./docs/archived/)

---

## 📝 Root-Level Files (Consolidated)

**Essential** (keep in root):
- ✅ `README.md` - Project overview
- ✅ `CLAUDE.md` - Technical reference & architecture
- ✅ `OPSMIND_SETUP_GUIDE.md` - Setup & MCP interaction ⭐
- ✅ `DEPLOYMENT.md` - Production guide
- ✅ `DOCUMENTATION_INDEX.md` - This file

**Build & Config**:
- `deploy.sh` - Production deployment script
- `mcp_config.json` - MCP configuration template
- `.env.example` - Environment template
- `Dockerfile` - Container build
- `docker-compose.yml` - Dev environment
- `pyproject.toml` - Python dependencies

**Data** (not committed):
- `opsmind-data-20251107.tar.gz` - Vector store backup (710MB)
- `integral_sre/data/` - Knowledge base (in .gitignore)

---

**Last Updated**: November 11, 2025 | **Branch**: refactor/company-agnostic | **Status**: ✅ Production Ready
```

---

## Documentation by Purpose

### Getting Started (3 docs)
1. **README.md** - Start here
2. **docs/RUNBOOK.md** - Operations guide
3. **docs/TROUBLESHOOTING.md** - Common issues

### Refactoring (4 docs in docs/refactoring/)
- Complete plan, implementation guide, fast-track, executive summary
- All related to TechOpsMind transformation

### Testing & Quality (5 docs in docs/testing/)
- Testing guide, test reports, memory audits, fixes
- All quality and performance related

### Session Reports (4 docs in docs/session-reports/)
- Refactor status/completion, session summary, SRE report
- Historical records of work completed

### Technical Reference (4 docs in docs/)
- DEVELOPMENT.md, MCP_TOOLS_COMPLETE_REFERENCE.md
- DASHBOARD.md, TROUBLESHOOTING.md

---

## Test Files (9 essential)

```
tests/
├── test_tools.py                          # Core tool tests
├── test_mcp_end_to_end.py                 # MCP protocol tests
├── test_ssh_diagnostic.py                 # SSH diagnostics
├── test_ssh_e2e.py                        # SSH end-to-end
├── test_rag_e2e.py                        # Vector store tests
├── test_slack_integration.py              # Slack integration
├── test_confluence_integration.py         # Confluence integration
├── test_prometheus_service_mapping.py     # Prometheus tests
└── test_all_new_tools.py                  # New tools validation

Removed (4 duplicates/obsolete):
✗ test_fxcloudwatch_ui.py
✗ test_opentsdb_discovery.py
✗ test_confluence_spaces.py
✗ test_rag_demo.py
```

---

## File Count Summary

**Root**: 4 files (was 17, reduced 76%)
**docs/**: 7 core files
**docs/refactoring/**: 4 files
**docs/testing/**: 5 files
**docs/session-reports/**: 4 files
**docs/plans/**: 1 file
**tests/**: 9 files (was 13, reduced 31%)

**Total**: 34 organized files (was 37, removed 12 duplicates)

---

## Finding Documentation

### By Topic

**Want to**: Deploy TechOpsMind
**Read**: README.md → docs/RUNBOOK.md

**Want to**: Understand refactoring
**Read**: docs/refactoring/REFACTOR_EXECUTIVE_SUMMARY.md

**Want to**: Fix memory issues
**Read**: docs/testing/MEMORY_FIXES_COMPLETE.md

**Want to**: Test the system
**Read**: docs/testing/TESTING_GUIDE.md

**Want to**: See SRE insights
**Read**: docs/session-reports/SRE_INTELLIGENCE_REPORT.md

**Want to**: Create plugin
**Read**: plugins/template/README.md

---

**Last Updated**: 2025-11-06
**Next Review**: After landing page deployment
