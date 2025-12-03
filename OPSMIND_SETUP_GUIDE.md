#  Vector Store Backup & Setup Guide

🎉 ** Vector Store Backup & Setup Complete!**

We've successfully created and documented a comprehensive backup of our ops intelligence infrastructure. Here's what's ready:

## 📦 Data Backup

- **File**: `opsmind-data-20251107.tar.gz`
- **Size**: 710MB compressed (1.6GB uncompressed)
- **Contents**: 341,264 vector store entries representing a full year of operational data
  - 321,316 Slack alerts (1 year)
  - 18,249 ops channel messages
  - 1,545 server inventory entries
  - 111 Confluence documentation pages
  - 43 monitoring dashboard URLs

## 🚀 Quick Start (for team members)

```bash
# 1. Extract the backup to project root
tar -xzf opsmind-data-20251107.tar.gz -C ./

# 2. Start the environment
docker-compose up -d

# 3. Initialize vector store (if first time)
poetry run python -m opsmind.cli sync --historical --bulk

# 4. Access the platform
# Web UI: http://localhost:3000
# API Docs: http://localhost:8000/docs
```

## 📍 Backup Location & Structure

After extraction, files are placed at:
- **ChromaDB collections**: `./integral_sre/data/knowledge_base/`
- **Historical alerts CSV**: `./integral_sre/data/alerts.csv`

## 💬 Interact with MCP Server

### Option 1: Claude Code (IDE)

Add to `~/.config/claude-code/mcp_config.json`:

```json
{
  "mcpServers": {
    "opsmind": {
      "command": "poetry",
      "args": ["run", "opsmind-server"],
      "cwd": "/path/to/opsmind"
    }
  }
}
```

Then ask Claude Code questions about infrastructure, alerts, servers, etc.

### Option 2: Google Gemini AI (Native Integration)

The MCP server integrates directly with Google's Gemini API. Set your API key in `.env`:

```bash
# In .env file
GEMINI_API_KEY=your-gemini-api-key-here
```

Then use Gemini to analyze alerts and infrastructure:

```bash
# Example: Ask Gemini to analyze alert patterns
poetry run python -c "
from opsmind.alert_context import AlertAnalyzer
analyzer = AlertAnalyzer()
result = analyzer.analyze_with_gemini('Why are database alerts increasing?')
print(result)
"

# Example: Get AI-powered insights
poetry run python -c "
from opsmind.mcp_server import OpsMindServer
server = OpsMindServer()
insights = server.get_ops_insights('Search for trending issues')
print(insights)
"
```

### Option 3: Command Line

```bash
poetry run opsmind-server          # Start MCP server
python -m opsmind.cli search "query"  # Search vector store
```

**Gemini Features**:
- 85% confidence alert pattern detection
- AI-powered triage for service incidents
- Natural language analysis of infrastructure trends
- Automatic alert noise filtering

## ✅ What's Ready to Use

- **MCP server** with 33 production-ready tools
- **Vector store** with AI-powered search across all ops data
- **Real-time dashboard** (web UI + terminal TUI)
- **Full infrastructure monitoring** (1,545 servers across 6 datacenters)
- **Slack integration** with automated daily ingestion

## 💾 Storage & Next Steps

- Backup is in project root (in `.gitignore`, not committed to git)
- Can be moved to cloud storage (AWS S3, GCS, etc.) whenever ready
- Documented in `CLAUDE.md` for future reference

The platform is now ready for the team to query a full year of ops context! 🚀

---

## 📚 Git Setup & Version Control

### Initial Repository Setup

```bash
# Clone the repository
git clone https://github.com/nomad3/sre-assistant.git
cd sre-assistant

# Check current branch
git branch -a

# Switch to refactor/company-agnostic branch (if not already on it)
git checkout refactor/company-agnostic

# Pull latest changes
git pull origin refactor/company-agnostic
```

### Backup & Data Files (Not Committed)

```bash
# These files are in .gitignore and NOT committed:
# - opsmind-data-*.tar.gz (vector store backup)
# - integral_sre/data/knowledge_base/* (ChromaDB collections)
# - .env (environment variables with secrets)

# To backup locally before pushing
git status                   # Verify backup files are untracked
tar -czf local-backup.tar.gz opsmind-data-*.tar.gz integral_sre/data/
```

```

---

## Additional Resources

- **Full Documentation**: See `CLAUDE.md` for comprehensive architecture and configuration
- **Deployment Guide**: See `DEPLOYMENT.md` for production deployment instructions
- **API Reference**: See `docs/MCP_TOOLS_COMPLETE_REFERENCE.md` for all 33 MCP tools
- **Runbook**: See `docs/RUNBOOK.md` for operational procedures
