# Troubleshooting Guide

This guide covers common issues when working with the Integral SRE Assistant.

## Vector Store Issues

### Vector Store Not Loading

**Symptoms**: ChromaDB fails to initialize or search returns errors

**Solutions**:
1. First run takes ~12s to load embedding model (`all-MiniLM-L6-v2`) - this is normal
2. Check disk space for ChromaDB in `integral_sre/data/knowledge_base/`
3. Re-sync if corrupted:
   ```bash
   # Delete corrupted database
   rm -rf integral_sre/data/knowledge_base/

   # Re-sync all collections
   poetry run python -m integral_sre.knowledge_base sync
   poetry run python -c "from integral_sre.knowledge_base import KnowledgeBase; kb = KnowledgeBase(); kb.sync_inventory_from_csv('docs/data')"
   poetry run python -c "from integral_sre.knowledge_base import KnowledgeBase; kb = KnowledgeBase(); kb.sync_monitoring_urls()"
   ```

### Embedding Model Download Issues

**Symptoms**: First run hangs or fails with network errors

**Solution**: The `all-MiniLM-L6-v2` model is downloaded automatically on first use. Ensure:
- Active internet connection
- ~250MB free disk space
- No firewall blocking Hugging Face model hub

## MCP Server Issues

### MCP Server Not Connecting

**Symptoms**: Claude Code shows "Connection failed" or server doesn't respond

**Diagnosis**:
```bash
# 1. Verify config path is correct
cat ~/.config/claude-code/mcp_config.json

# 2. Check .env file exists with required variables
cat .env | grep GEMINI_API_KEY

# 3. Run server manually to see error
poetry run integral-sre-server
```

**Solutions**:
1. Verify `~/.config/claude-code/mcp_config.json` has correct `cwd` path (absolute, not relative)
2. Check `.env` file exists with required variables (minimum: `GEMINI_API_KEY`)
3. Check stderr output (MCP uses stdout for JSON-RPC, logs go to stderr)
4. Ensure Poetry virtual environment is activated: `poetry env info`

### MCP Server Crashes or Timeouts

**Symptoms**: Server exits unexpectedly or operations timeout

**Common Causes**:
1. **stdout pollution**: Any print() or logging to stdout breaks JSON-RPC protocol
   - Solution: Use `logger.info()` instead of `print()` (logs to stderr)
2. **Gemini API rate limits**: Too many concurrent AI requests
   - Solution: Add delays between requests or reduce batch sizes
3. **SSH timeouts**: Multi-hop SSH takes >30s
   - Solution: Increase timeout in SSH operations

## SSH Connection Issues

### SSH Connection Failures

**Symptoms**: "Connection refused", "Authentication failed", "Host key verification failed"

**Diagnosis**:
```bash
# 1. Verify VPN is connected
ping GATEWAY_HOST

# 2. Check sshpass is installed
which sshpass

# 3. Test SSH gateway manually
ssh -p 2222 aguileras@GATEWAY_HOST

# 4. Run diagnostic script
poetry run python tests/test_ssh_diagnostic.py
```

**Solutions**:
1. **VPN not connected**: Ensure VPN is active to reach gateway at GATEWAY_HOST:2222
2. **sshpass not installed**:
   ```bash
   brew install esolitos/ipa/sshpass  # macOS
   sudo apt-get install sshpass        # Ubuntu
   ```
3. **Wrong password**: Check `SSH_GATEWAY_PASSWORD` in `.env` matches your credentials
4. **Host key verification**: Known issue with backup hop - manual SSH works but automated fails

### Multi-Hop SSH Chain Fails

**Known Issue**: Gateway → Backup → Target chain fails at backup hop

**Current Status**:
- Gateway connection: ✅ Works
- Manual SSH: ✅ Works (interactive password prompt)
- Automated multi-hop: ❌ Fails with host key verification

**Workaround**: Use manual SSH until authentication is resolved:
```bash
# Manual connection
ssh -p 2222 aguileras@GATEWAY_HOST
# Then from gateway:
ssh backup
sudo su -
ssh root@target-server
```

**Tests**: See `tests/test_ssh_diagnostic.py` and `tests/test_ssh_e2e.py`

## Python Environment Issues

### Import Errors

**Symptoms**: "ModuleNotFoundError" or "ImportError" when running commands

**Solutions**:
```bash
# 1. Sync dependencies
poetry install

# 2. Check Python version (requires 3.10+)
python --version

# 3. Verify virtual environment
poetry env info

# 4. If all else fails, recreate environment
poetry env remove python
poetry install
```

### Poetry Lock Issues

**Symptoms**: "The lock file is not compatible" or version conflicts

**Solutions**:
```bash
# Update lock file
poetry lock --no-update

# Or force update all dependencies
poetry update
```

## Dashboard Issues

### Dashboard Build Fails

**Symptoms**: Go build errors or missing dependencies

**Solutions**:
```bash
cd dashboard

# 1. Update Go modules
go mod tidy

# 2. Check Go version (requires 1.21+)
go version

# 3. Clean build cache
go clean -cache

# 4. Rebuild
go build -o integral-sre-dashboard
```

### Dashboard Runtime Errors

**Symptoms**: Dashboard crashes or shows connection errors

**Common Causes**:
1. **MCP server not running**: Dashboard spawns its own MCP server instance
   - Check logs in dashboard output
2. **Python not in PATH**: Dashboard can't find Python
   - Ensure `poetry` command is available: `which poetry`
3. **Vector store empty**: No data to display
   - Run ingestion commands from Quick Start

## Prometheus Issues

### Prometheus Connection Failed

**Symptoms**: "Failed to query Prometheus" or timeout errors

**Solutions**:
1. Check Prometheus URL in `.env`: `PROMETHEUS_URL=http://data1.integral.com`
2. Verify VPN connection (Prometheus instances are internal)
3. Test manually:
   ```bash
   curl http://data1.integral.com/api/v1/query?query=up
   ```

### No Metrics Available

**Symptoms**: Health checks return "No data" or empty results

**Possible Causes**:
1. Prometheus exporter not running on target server
2. Wrong metric name or label selector
3. Service not registered in Prometheus

**Solution**: Check Prometheus UI directly to verify metrics exist:
- NY: http://data1.integral.com/graph
- London: http://data4.integral.com/graph
- Tokyo: http://data3.integral.com/graph
- Singapore: http://prometheus.sg.integral.com/graph
- UAT: http://data2.integral.com/graph

## Slack Integration Issues

### Slack Alerts Not Ingesting

**Symptoms**: "No alerts found" or Slack API errors

**Solutions**:
1. Check `SLACK_BOT_TOKEN` is set in `.env`
2. Verify bot has access to alerts channel
3. Check token permissions (need `channels:history`, `channels:read`)
4. Test token manually:
   ```bash
   poetry run python -c "from integral_sre.slack_ingestion import SlackAlertsIngestion; s = SlackAlertsIngestion(); print(s.test_connection())"
   ```

## Confluence Integration Issues

### Confluence Sync Fails

**Symptoms**: "Authentication failed" or "Page not found"

**Solutions**:
1. Check `CONFLUENCE_TOKEN` in `.env`
2. Verify token has read access to space
3. Test manually:
   ```bash
   poetry run python -m integral_sre.knowledge_base sync
   ```

## Performance Issues

### Slow Vector Store Search

**Symptoms**: Searches take >5 seconds

**Solutions**:
1. Reduce `n_results` parameter (default: 10)
2. Use more specific filters to narrow search space
3. Check collection size isn't excessive (>50k documents)

### High Memory Usage

**Symptoms**: Process uses >2GB RAM

**Causes**:
- Embedding model loaded in memory (~500MB)
- Large Pandas DataFrames from CSV parsing
- Multiple Prometheus query results cached

**Solutions**:
1. Restart MCP server periodically
2. Reduce batch sizes in ingestion operations
3. Use chunked CSV reading for large files

## Getting Help

If issues persist:

1. **Check logs**: Look at stderr output when running MCP server
2. **Run diagnostics**:
   ```bash
   poetry run python tests/test_ssh_diagnostic.py
   poetry run pytest -v
   ```
3. **Consult documentation**:
   - [CLAUDE.md](../CLAUDE.md) - Complete technical reference
   - [RUNBOOK.md](RUNBOOK.md) - Operations procedures
   - [DEVELOPMENT.md](DEVELOPMENT.md) - Developer guide
4. **Report issues**: Open GitHub issue with:
   - Error messages (full stack trace)
   - Environment info (`poetry env info`, `python --version`)
   - Steps to reproduce
