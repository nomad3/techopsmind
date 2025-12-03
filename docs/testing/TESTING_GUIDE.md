# OpsMind Testing Guide

**Date**: 2025-11-06
**Branch**: `refactor/company-agnostic`
**Status**: Phase 1 Complete - Ready for Testing

---

## Quick Tests (5 minutes)

### Test 1: Package Import
```bash
poetry run python -c "
import opsmind
from opsmind.mcp_server import server
print(f'✅ Package: {opsmind.__name__}')
print(f'✅ Server: {server.name}')
"
```

**Expected**:
```
✅ Package: opsmind
✅ Server: opsmind-server
```

---

### Test 2: Plugin Discovery
```bash
poetry run python -c "
from core.plugins.loader import PluginLoader

loader = PluginLoader('plugins')
plugins = loader.discover_plugins()
print(f'✅ Found {len(plugins)} plugins: {plugins}')
"
```

**Expected**:
```
✅ Found 2 plugins: ['test_plugin', 'integral']
```

---

### Test 3: Load Integral Plugin
```bash
poetry run python -c "
from core.plugins.loader import PluginLoader

loader = PluginLoader('plugins')
integral = loader.load_plugin('integral')

meta = integral.metadata
print(f'✅ Plugin: {meta[\"name\"]} v{meta[\"version\"]}')
print(f'✅ Tools: {meta[\"tools_count\"]}')
print(f'✅ Infrastructure: {meta[\"infrastructure\"]}')"
```

**Expected** (will load embedding model, takes ~15s):
```
✅ Plugin: integral v1.0.0
✅ Tools: 33
✅ Infrastructure: {'servers': 1545, 'datacenters': 6, ...}
```

---

### Test 4: Hostname Parsing
```bash
poetry run python -c "
from plugins.integral import IntegralPlugin

plugin = IntegralPlugin()

hostnames = ['ppfxidb1', 'spfxiclob5', 'npfxiapp2', 'tpfxiadp3']
for h in hostnames:
    result = plugin.parse_hostname(h)
    print(f'✅ {h:15} → {result[\"full_description\"]}')"
```

**Expected**:
```
✅ ppfxidb1         → PROD LDN fxidb 1
✅ spfxiclob5       → PROD SG fxiclob 5
✅ npfxiapp2        → PROD NYC fxiapp 2
✅ tpfxiadp3        → PROD TYO fxiadp 3
```

---

### Test 5: Start OpsMind Server
```bash
poetry run opsmind-server
```

**Expected Startup Logs**:
```
[INFO] Starting OpsMind MCP Server...
[INFO] Resource monitor initialized (baseline: 750MB, threshold: 2000MB)
[INFO] ✅ Integral plugin initialized
[INFO]    Servers: 1545
[INFO]    Datacenters: 6
[INFO]    Tools: 33
[INFO] Auto-ingestion enabled:
[INFO]   - Slack (alerts + ops): Every hour
[INFO]   - Confluence docs: Daily at 2:00 AM
```

Press Ctrl+C to stop.

---

## Extended Tests (30 minutes)

### Test 6: All Plugin Methods
```bash
poetry run python << 'EOF'
from plugins.integral import IntegralPlugin

plugin = IntegralPlugin()

# Test all required methods
print("Testing IntegralPlugin methods...")
print("=" * 60)

# Metadata
meta = plugin.metadata
print(f"✅ Metadata: {meta['name']} - {meta['description'][:50]}...")

# Hostname parsing
result = plugin.parse_hostname("ppfxidb1")
print(f"✅ Hostname: ppfxidb1 → {result['full_description']}")

# Alert patterns
patterns = plugin.get_alert_patterns()
print(f"✅ Alert patterns: {len(patterns.get('error_families', {}))} error families")

# Thresholds
thresh = plugin.get_monitoring_thresholds()
print(f"✅ Thresholds: {len(thresh)} configured")
print(f"   CPU warning: {thresh.get('cpu_warning')}%")
print(f"   JVM critical: {thresh.get('jvm_heap_critical')}%")

# Vector collections
collections = plugin.get_vector_collections()
print(f"✅ Vector collections: {len(collections)}")

# Prometheus regions
regions = plugin.get_prometheus_regions()
print(f"✅ Prometheus regions: {list(regions.keys())}")

# SSH config
ssh = plugin.get_ssh_config()
print(f"✅ SSH: {ssh['gateway_host']}:{ssh['gateway_port']}")

print("=" * 60)
print("✅ ALL PLUGIN METHODS WORKING!")
EOF
```

---

### Test 7: Load Multiple Plugins
```bash
poetry run python << 'EOF'
from core.plugins.loader import PluginLoader

loader = PluginLoader('plugins')

# Load all plugins
plugins = loader.load_all_plugins(['test_plugin', 'integral'])

print(f"✅ Loaded {len(plugins)} plugins")

# Get all tools
all_tools = loader.get_all_tools()
print(f"✅ Total tools: {len(all_tools)}")

# Breakdown by plugin
for name, plugin in plugins.items():
    tools = plugin.get_tools()
    print(f"   {name}: {len(tools)} tools")

# Cleanup
loader.cleanup_all()
print("✅ Cleanup successful")
EOF
```

**Expected**:
```
✅ Loaded 2 plugins
✅ Total tools: 35 (2 from test_plugin + 33 from integral)
   test_plugin: 2 tools
   integral: 33 tools
✅ Cleanup successful
```

---

### Test 8: Memory Stability (24 hours)
```bash
# Start server in background
poetry run opsmind-server &
PID=$!

# Monitor memory every hour
while true; do
    MEM=$(ps -o rss $PID | tail -1)
    echo "$(date): ${MEM} KB"
    sleep 3600
done > memory_stability_test.log

# After 24 hours, check log:
tail -24 memory_stability_test.log

# Expected: Stable at ~750,000 KB (750MB)
```

---

### Test 9: Plugin Isolation
Test that plugins don't interfere with each other:

```bash
poetry run python << 'EOF'
from core.plugins.loader import PluginLoader

loader = PluginLoader('plugins')

# Load test plugin
test = loader.load_plugin('test_plugin')
test_tools = test.get_tools()

# Load integral plugin
integral = loader.load_plugin('integral')
integral_tools = integral.get_tools()

# Verify isolation
print(f"✅ Test plugin: {len(test_tools)} tools")
print(f"✅ Integral plugin: {len(integral_tools)} tools")

# Verify no overlap
test_names = {t.name for t in test_tools}
integral_names = {t.name for t in integral_tools}
overlap = test_names & integral_names

if overlap:
    print(f"❌ Tool name collision: {overlap}")
else:
    print("✅ No tool name collisions")

print("✅ Plugins are properly isolated")
EOF
```

---

## Integration Tests

### Test 10: Full MCP Protocol
Create test file `test_opsmind_integration.py`:

```python
import pytest
from core.plugins.loader import PluginLoader

def test_plugin_system():
    """Test complete plugin system"""
    loader = PluginLoader('plugins')

    # Discovery
    plugins = loader.discover_plugins()
    assert 'integral' in plugins
    assert 'test_plugin' in plugins

    # Loading
    integral = loader.load_plugin('integral')
    assert integral.metadata['tools_count'] == 33

    # Tools
    tools = integral.get_tools()
    assert len(tools) == 33

    # Cleanup
    loader.cleanup_all()
    assert len(loader.loaded_plugins) == 0

def test_hostname_parsing():
    """Test Integral hostname parsing"""
    from plugins.integral import IntegralPlugin

    plugin = IntegralPlugin()

    # Test various hostnames
    test_cases = [
        ('ppfxidb1', 'PROD', 'LDN'),
        ('spfxiclob5', 'PROD', 'SG'),
        ('npfxiapp2', 'PROD', 'NYC'),
        ('tpfxiadp3', 'PROD', 'TYO'),
    ]

    for hostname, expected_env, expected_loc in test_cases:
        result = plugin.parse_hostname(hostname)
        assert result['environment'] == expected_env
        assert result['location'] == expected_loc

def test_thresholds():
    """Test monitoring thresholds"""
    from plugins.integral import IntegralPlugin

    plugin = IntegralPlugin()
    thresh = plugin.get_monitoring_thresholds()

    # Verify key thresholds exist
    assert thresh['cpu_warning'] == 75
    assert thresh['jvm_heap_critical'] == 90
    assert thresh['db_replication_lag_warning'] == 5

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
```

Run with:
```bash
poetry run pytest test_opsmind_integration.py -v
```

---

## Performance Tests

### Test 11: Plugin Loading Performance
```bash
poetry run python << 'EOF'
import time
from core.plugins.loader import PluginLoader

print("Plugin Loading Performance Test")
print("=" * 60)

# Test discovery
start = time.time()
loader = PluginLoader('plugins')
plugins = loader.discover_plugins()
discover_time = time.time() - start
print(f"✅ Discovery: {discover_time:.3f}s ({len(plugins)} plugins)")

# Test loading (includes embedding model load)
start = time.time()
integral = loader.load_plugin('integral')
load_time = time.time() - start
print(f"✅ Load Integral: {load_time:.3f}s (includes embedding model)")

# Test tools retrieval
start = time.time()
tools = integral.get_tools()
tools_time = time.time() - start
print(f"✅ Get tools: {tools_time:.3f}s ({len(tools)} tools)")

print("=" * 60)
print(f"Total: {discover_time + load_time + tools_time:.3f}s")
print("\nNote: First load is slow (~15s) due to embedding model")
print("      Subsequent calls reuse cached tools")
EOF
```

**Expected**:
- Discovery: <0.1s
- Load Integral: ~15s (embedding model)
- Get tools: <0.5s (cached)
- Total first run: ~15-16s
- Subsequent runs: <1s (model already loaded)

---

## Regression Tests

### Test 12: Verify Original Functionality
Ensure all original tools still work:

```bash
# Test a few key tools via Python
poetry run python << 'EOF'
from opsmind.mcp_server import server
from mcp.types import TextContent
import asyncio

async def test_tools():
    # Test that server has tools
    tools = await server.list_tools()
    print(f"✅ Server has {len(tools)} tools")

    # Verify key tools exist
    tool_names = {t.name for t in tools}
    required_tools = [
        'analyze_alerts',
        'check_server_health',
        'search_knowledge',
        'query_prometheus'
    ]

    for tool_name in required_tools:
        if tool_name in tool_names:
            print(f"✅ {tool_name} available")
        else:
            print(f"❌ {tool_name} MISSING")

asyncio.run(test_tools())
EOF
```

---

## Stress Tests

### Test 13: High-Load Plugin System
```bash
poetry run python << 'EOF'
import time
from core.plugins.loader import PluginLoader

print("High-Load Plugin Test")
print("=" * 60)

# Load plugin 100 times
start = time.time()
for i in range(100):
    loader = PluginLoader('plugins')
    integral = loader.load_plugin('integral')
    loader.cleanup_all()

    if i % 20 == 0:
        print(f"Iteration {i}...")

elapsed = time.time() - start
print(f"\n✅ 100 load/cleanup cycles: {elapsed:.2f}s")
print(f"   Average: {elapsed/100:.3f}s per cycle")
print("\nNote: This stresses plugin loading/cleanup logic")
EOF
```

---

## Success Criteria

### All Tests Should Pass
- ✅ Package imports successfully
- ✅ Plugin system discovers plugins
- ✅ Integral plugin loads
- ✅ All 33 tools available
- ✅ Hostname parsing works correctly
- ✅ No memory leaks
- ✅ Server starts successfully

### Performance Targets
- Plugin discovery: <100ms
- Plugin loading (first time): <16s (embedding model)
- Plugin loading (cached): <1s
- Memory usage: Stable at ~750MB
- No memory growth over 24 hours

---

## Known Issues

**1. Dashboard Binary in Repo**
- `dashboard/opsmind-dashboard` binary was accidentally added
- **Fix**: Add to .gitignore, remove from repo
- Not critical, but should clean up

**2. Embedding Model Load Time**
- First plugin load takes ~15s (loading model)
- **Status**: Acceptable, happens once at startup
- **Future**: Could lazy-load model

**3. Bridge Pattern Temporary**
- Integral plugin loads tools from opsmind.mcp_server
- **Status**: Intentional during migration
- **Future**: Move tools to plugins/integral/tools/

---

## Troubleshooting

### Issue: "Plugin not found"
**Cause**: Plugin directory missing or no plugin.yaml
**Solution**: Check `plugins/` directory structure

### Issue: "Failed to load plugin"
**Cause**: Syntax error in plugin __init__.py or missing class
**Solution**: Check plugin.yaml has correct class_name, verify Python syntax

### Issue: "Import error: core.plugins"
**Cause**: Running from wrong directory
**Solution**: Run from project root, ensure core/__init__.py exists

### Issue: "Embedding model not found"
**Cause**: First-time setup, model downloading
**Solution**: Wait ~1 minute, model downloads automatically from Hugging Face

---

## Validation Checklist

Before considering Phase 1 complete:

**Functionality**:
- [ ] OpsMind server starts
- [ ] Integral plugin loads
- [ ] All 33 tools accessible
- [ ] Hostname parsing works
- [ ] Alert patterns load
- [ ] Thresholds accessible

**Performance**:
- [ ] Memory stable at ~750MB
- [ ] Plugin loading <16s first time
- [ ] No memory leaks
- [ ] CPU usage reasonable

**Architecture**:
- [ ] Plugin interface clean
- [ ] Plugin loader robust
- [ ] Configuration validated
- [ ] Error handling works

**Documentation**:
- [ ] README updated
- [ ] Status documented
- [ ] Testing guide created
- [ ] Next steps clear

---

## Next Steps

**Immediate** (This Week):
1. Run all quick tests above
2. Start OpsMind server, verify it works
3. Test with Claude Code
4. Monitor for 24-48 hours

**If Continuing** (Next Week):
- Option A: Create second company plugin (validate architecture)
- Option B: Complete Batches 4-5 (full migration)
- Option C: Production deploy current state

**If Issues Found**:
- Document in GitHub issues
- Fix before proceeding
- Re-test

---

**Status**: Ready for testing
**Time to test**: 30-60 minutes for comprehensive validation
**Next decision**: Continue refactor OR use as-is

