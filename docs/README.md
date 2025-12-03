# Documentation Index

**Last Updated**: 2025-11-06
**Version**: 0.7.1

This directory contains all documentation for the Integral SRE Assistant.

---

## Quick Reference

**For AI Assistants (Claude Code)**:
- Start with [../CLAUDE.md](../CLAUDE.md) - Complete technical reference (root directory)

**For Human Operators**:
- Daily operations → [RUNBOOK.md](RUNBOOK.md)
- Troubleshooting → [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
- Setup guide → [../README.md](../README.md) (root directory)

**For Developers**:
- Technical reference → [DEVELOPMENT.md](DEVELOPMENT.md)
- Project state → [../PROJECT_STATE.md](../PROJECT_STATE.md) (root directory)
- Dashboard → [DASHBOARD.md](DASHBOARD.md)

---

## Core Documentation

### Operations (Daily Use)

**[RUNBOOK.md](RUNBOOK.md)** (v6.2) - Senior SRE Shift Runbook
- Daily shift check procedures
- Health checks for all components
- All 33 MCP tools with usage examples
- Service-specific monitoring thresholds
- Escalation procedures
- **Audience**: On-call SREs, operations team

**[RUNBOOK_SIMPLIFIED.md](RUNBOOK_SIMPLIFIED.md)** (v1.1) - Manual SSH Operations
- Manual SSH operations for all 6 datacenters
- 1,545 servers organized by region
- Commands for when MCP tools unavailable
- Failover and disaster recovery procedures
- **Audience**: SREs without MCP server access

**[TROUBLESHOOTING.md](TROUBLESHOOTING.md)** - Troubleshooting Guide
- Common issues and solutions
- SSH connectivity problems
- Vector store issues
- MCP server problems
- Prometheus connection errors
- Dashboard build/runtime issues
- **Audience**: All users

### Technical Reference

**[DEVELOPMENT.md](DEVELOPMENT.md)** - Developer Reference
- Complete technical context
- Infrastructure knowledge (1,545 servers, 6 datacenters)
- All 33 MCP tools detailed reference
- Design patterns and architectural decisions
- **Audience**: Developers, AI assistants

**[DASHBOARD.md](DASHBOARD.md)** - Dashboard Design & Implementation
- Technology decisions (Go + Bubbletea + MCP)
- Architecture and design wireframes
- Implementation guide and status
- Future enhancements
- **Audience**: Dashboard developers

**[MCP_TOOLS_COMPLETE_REFERENCE.md](MCP_TOOLS_COMPLETE_REFERENCE.md)** - Complete MCP Tools Reference
- All 33 MCP tools documented
- Input schemas, outputs, examples
- Usage patterns and best practices
- **Audience**: MCP tool users, developers

### Integration Guides

**[integrations/SLACK_SETUP_GUIDE.md](integrations/SLACK_SETUP_GUIDE.md)** - Slack Integration Setup
- Bot token configuration
- Channel permissions
- Webhook setup
- Testing procedures
- **Audience**: Administrators

**[integrations/SLACK_INGESTION_COMPLETE.md](integrations/SLACK_INGESTION_COMPLETE.md)** - Slack Integration Status
- Implementation status
- Auto-ingestion configuration
- Data flows
- **Audience**: Developers, administrators

### Status & Planning

**[status/SSH_STATUS.md](status/SSH_STATUS.md)** - SSH Tools Status
- Current authentication issues
- What works / what doesn't
- Workarounds
- Fix roadmap
- **Audience**: Developers

**[summaries/NEXT_SESSION_ROADMAP.md](summaries/NEXT_SESSION_ROADMAP.md)** - Dashboard Fix Roadmap
- Detailed fix plan for dashboard data display
- Code changes required
- Testing procedures
- **Audience**: Dashboard developers

**[summaries/SESSION_SUMMARY_*.md](summaries/)** - Session Summaries
- Historical development session records
- Changes made per session
- Decisions and rationale
- **Audience**: Project team

---

## Data Files

### Server Inventory

**[data/*-apps.csv](data/)** - Server Inventory CSVs (6 files)
- NY-apps.csv (521 servers)
- LD4-apps.csv (295 servers)
- TY3-apps.csv (183 servers)
- SG-apps.csv (212 servers)
- UAT-apps.csv (316 servers)
- DR-apps.csv (57 servers)
- **Total**: 1,545 servers indexed
- **Format**: CSV with columns: environment, hostname, service, status
- **Usage**: Ingested into vector store (server_inventory collection)

---

## Root Directory Documentation

These important files are in the repository root:

**[../README.md](../README.md)** - Project Overview
- Quick start guide
- Installation instructions
- Feature overview
- Version information
- Links to all documentation

**[../CLAUDE.md](../CLAUDE.md)** - Complete Guide for AI Assistants
- Project architecture
- All 33 MCP tools explained
- Technical patterns for development
- Critical constraints
- Missing components and next steps
- **This is the primary reference for Claude Code**

**[../PROJECT_STATE.md](../PROJECT_STATE.md)** - Comprehensive Project State
- Current infrastructure (1,545 servers, 6 datacenters)
- Component status (MCP server, vector store, dashboard, SSH, Prometheus)
- Critical gaps and missing components (SSH auth, trading tools)
- Next steps and roadmap with estimates
- Technical debt tracking
- Success metrics
- **This is the single source of truth for project status**

**[../.env.example](../.env.example)** - Environment Configuration Template
- All required environment variables
- API keys, tokens, credentials
- Prometheus URLs for all 5 regions
- SSH configuration
- Auto-ingestion settings

---

## Documentation Maintenance

### When to Update

**Version Changes**:
- Update README.md (header, version section)
- Update CLAUDE.md (version information section)
- Update PROJECT_STATE.md (version, last updated)
- Update pyproject.toml (version + description)

**Tool Count Changes**:
- Update README.md (components table, version section)
- Update CLAUDE.md (MCP tools section, version information)
- Update PROJECT_STATE.md (component status)
- Update RUNBOOK.md (monitoring systems)
- Update pyproject.toml (description)

**Infrastructure Changes**:
- Update docs/data/*-apps.csv (server inventory)
- Run: `poetry run python -c "from integral_sre.knowledge_base import KnowledgeBase; kb = KnowledgeBase(); print(kb.sync_inventory_from_csv('docs/data'))"`
- Update README.md (infrastructure section)
- Update CLAUDE.md (current scale, vector store)
- Update PROJECT_STATE.md (current infrastructure)

**Vector Store Changes**:
- Run: `poetry run python -c "from integral_sre.knowledge_base import KnowledgeBase; kb = KnowledgeBase(); collections = kb.client.list_collections(); [print(f'{c.name}: {c.count()}') for c in collections]"`
- Update README.md (version section)
- Update CLAUDE.md (vector store collections)
- Update PROJECT_STATE.md (vector store status)

### Documentation Standards

- **Date Format**: YYYY-MM-DD (e.g., 2025-11-06)
- **Version Format**: X.Y.Z (semantic versioning)
- **Status Indicators**: ✅ (production), ⚠️ (WIP), ❌ (broken), ⏳ (pending)
- **Priority Labels**: P0 (critical), P1 (high), P2 (medium), P3 (low)
- **Code Blocks**: Always specify language (```bash, ```python, ```json)
- **Links**: Use relative paths within docs/ directory

---

## Documentation Statistics

**Total Files**: 13 documentation files (after cleanup)
- Core docs: 6 files
- Integration guides: 2 files
- Status/summaries: 7 files (including NEXT_SESSION_ROADMAP.md)
- Data files: 6 CSV files
- Root docs: 3 files (README.md, CLAUDE.md, PROJECT_STATE.md)

**Total Lines**: ~9,000+ lines of documentation
- RUNBOOK.md: ~1,730 lines
- RUNBOOK_SIMPLIFIED.md: ~1,250 lines
- PROJECT_STATE.md: ~600 lines
- CLAUDE.md: ~512 lines
- README.md: ~410 lines
- TROUBLESHOOTING.md: ~294 lines
- Other docs: ~4,200 lines

**Last Cleanup**: 2025-11-06
- ✅ Removed docs/archived/ (31 files)
- ✅ Removed AI-generated reports (8 files)
- ✅ Removed refactoring/ directory
- ✅ All metrics verified and updated to actual state
- ✅ No duplicates or outdated content remaining

---

## Getting Help

**For issues or questions**:
1. Check [TROUBLESHOOTING.md](TROUBLESHOOTING.md) first
2. Review relevant documentation from this index
3. Check [../PROJECT_STATE.md](../PROJECT_STATE.md) for known gaps
4. Open GitHub issue with:
   - Error messages (full stack trace)
   - Environment info (`poetry env info`, `python --version`)
   - Steps to reproduce

**For AI assistants**:
- Primary reference: [../CLAUDE.md](../CLAUDE.md)
- Project state: [../PROJECT_STATE.md](../PROJECT_STATE.md)
- Always check these first before asking questions

---

## File Organization

```
docs/
├── README.md (this file)           # Documentation index
│
├── Core Documentation
│   ├── RUNBOOK.md                  # Comprehensive ops (33 tools)
│   ├── RUNBOOK_SIMPLIFIED.md       # Manual ops (all datacenters)
│   ├── DEVELOPMENT.md              # Technical reference
│   ├── DASHBOARD.md                # Dashboard design
│   ├── TROUBLESHOOTING.md          # Common issues & solutions
│   └── MCP_TOOLS_COMPLETE_REFERENCE.md  # All 33 tools documented
│
├── integrations/                   # Integration guides
│   ├── SLACK_SETUP_GUIDE.md
│   └── SLACK_INGESTION_COMPLETE.md
│
├── status/                         # Component status
│   └── SSH_STATUS.md
│
├── summaries/                      # Session summaries & roadmaps
│   ├── SESSION_SUMMARY_2025-11-01.md
│   ├── SESSION_SUMMARY_2025-11-03.md
│   ├── SESSION_SUMMARY_2025-11-04.md
│   ├── FINAL_SESSION_SUMMARY.md
│   ├── FINAL_SESSION_SUMMARY_2025-11-05.md
│   └── NEXT_SESSION_ROADMAP.md     # Dashboard fixes
│
└── data/                           # Server inventory CSVs
    ├── NY-apps.csv (521 servers)
    ├── LD4-apps.csv (295 servers)
    ├── TY3-apps.csv (183 servers)
    ├── SG-apps.csv (212 servers)
    ├── UAT-apps.csv (316 servers)
    └── DR-apps.csv (57 servers)
```

**Root Directory** (../):
```
├── README.md                       # Project overview
├── CLAUDE.md                       # AI assistant guide (PRIMARY REFERENCE)
├── PROJECT_STATE.md                # Complete project state (SINGLE SOURCE OF TRUTH)
├── pyproject.toml                  # Package config (v0.7.1, accurate metrics)
├── .env.example                    # Environment template
└── docs/                          # This directory
```

---

**Documentation is up to date as of 2025-11-06** ✅
