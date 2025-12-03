# Plugin Template

This template helps you create a plugin for your company in **4-8 hours**.

## Quick Start

**1. Copy this template**:
```bash
cp -r plugins/template plugins/your_company_name
cd plugins/your_company_name
```

**2. Edit plugin.yaml**:
```yaml
name: "your_company"
version: "1.0.0"
author: "Your Team <team@yourcompany.com>"
description: "Your company infrastructure monitoring"
class_name: "YourCompanyPlugin"  # Must match class in __init__.py
```

**3. Customize files**:
- `__init__.py` - Replace `YourCompanyPlugin` with your class
- `hostname_parser.py` - Implement your hostname parsing logic
- `alert_patterns.py` - Define your alert patterns
- `monitoring_config.py` - Set your monitoring thresholds

**4. Configure**:
Edit `config.yaml` with your:
- Prometheus URLs
- SSH gateway (if needed)
- Slack channels
- Confluence space

**5. Enable plugin**:
```bash
# Option A: Use config file
# In config/your_company.yaml:
plugins:
  enabled:
    - your_company

# Option B: Use environment variable
export ENABLED_PLUGINS=your_company
poetry run opsmind-server
```

---

## Customization Guide

### Hostname Parsing

Edit `hostname_parser.py` to parse your hostnames:

**Example 1: Simple pattern**
```
Hostnames: web-prod-us-01, db-staging-eu-02
Pattern: {type}-{env}-{region}-{number}
```

**Example 2: Complex pattern**
```
Hostnames: ppfxidb1 (Integral style)
Pattern: {location_prefix}{system_code}{number}
```

Implement `parse()` method:
```python
def parse(self, hostname: str) -> Dict[str, Any]:
    # Your parsing logic
    parts = hostname.split('-')
    return {
        "environment": parts[1],  # "prod", "staging"
        "location": parts[2],     # "us", "eu"
        "server_type": parts[0],  # "web", "db"
        "number": int(parts[3]),
        "full_description": f"{parts[1]} {parts[0]} {parts[3]} in {parts[2]}"
    }
```

### Alert Patterns

Edit `alert_patterns.py` to define your error codes:

```python
def get_patterns(self) -> Dict[str, Any]:
    return {
        "error_families": {
            "DB-001": {
                "description": "Database connection error",
                "severity": "high",
                "action": "Check database connectivity"
            },
            "NET-002": {
                "description": "Network timeout",
                "severity": "medium",
                "action": "Check network latency"
            }
        },
        "high_chatter_services": [
            "cache-server",  # Services that alert frequently (normal)
            "log-processor"
        ],
        "noise_patterns": [
            "DB-001.*retry",  # Patterns to ignore
        ]
    }
```

### Monitoring Thresholds

Edit `monitoring_config.py` with your thresholds:

```python
def get_thresholds(self) -> Dict[str, float]:
    return {
        "cpu_warning": 80,      # Your threshold
        "cpu_critical": 95,
        "memory_warning": 85,
        "memory_critical": 95,
        "disk_warning": 75,
        "disk_critical": 90,
        # Add custom thresholds
        "api_latency_warning": 1000,  # ms
    }
```

### Custom Tools

Create tools in `tools/` directory:

**Example**: `tools/check_api.py`
```python
from mcp.types import Tool

def get_api_monitoring_tools():
    return [
        Tool(
            name="check_api_health",
            description="Check API health and latency",
            inputSchema={
                "type": "object",
                "properties": {
                    "endpoint": {
                        "type": "string",
                        "description": "API endpoint URL"
                    }
                },
                "required": ["endpoint"]
            }
        )
    ]
```

Then in `__init__.py`:
```python
from .tools.check_api import get_api_monitoring_tools

def get_tools(self) -> List[Tool]:
    tools = []
    tools.extend(get_api_monitoring_tools())
    # Add more tool groups
    return tools
```

---

## Configuration

### config.yaml

```yaml
# Your company-specific configuration

prometheus:
  regions:
    us-east: "http://prometheus-us.yourcompany.com"
    eu-west: "http://prometheus-eu.yourcompany.com"

ssh:
  gateway_host: "bastion.yourcompany.com"
  gateway_port: 22
  gateway_user: "admin"

vector_store:
  collections:
    - docs
    - alerts
    - servers

slack:
  alert_channel_id: "C0123456789"
  ops_channel_id: "C0987654321"
```

---

## Testing Your Plugin

**1. Test Loading**:
```bash
poetry run python -c "
from core.plugins.loader import PluginLoader
loader = PluginLoader('plugins')
plugin = loader.load_plugin('your_company')
print('✅ Plugin loaded:', plugin.metadata['name'])
"
```

**2. Test Hostname Parsing**:
```bash
poetry run python -c "
from plugins.your_company import YourCompanyPlugin
plugin = YourCompanyPlugin()
result = plugin.parse_hostname('web-prod-us-01')
print('✅', result)
"
```

**3. Test Full Server**:
```bash
export ENABLED_PLUGINS=your_company
poetry run opsmind-server
```

---

## Common Patterns

### Pattern 1: Inherit from Integral
If your infrastructure is similar to Integral:
```python
from plugins.integral import IntegralPlugin

class YourCompanyPlugin(IntegralPlugin):
    # Override only what's different
    def parse_hostname(self, hostname):
        # Your parsing
        pass
```

### Pattern 2: Minimal Plugin
Start with basics, add tools later:
```python
def get_tools(self):
    return []  # Start empty, add tools incrementally
```

### Pattern 3: Reuse Core Tools
Use generic tools from opsmind package:
```python
def get_tools(self):
    from opsmind.prometheus_live_metrics import ...
    # Create tools using opsmind utilities
```

---

## Support

**Questions?** See:
- Reference: `plugins/integral/` (complete example)
- Simple: `plugins/test_plugin/` (minimal example)
- Docs: `PLUGIN_DEVELOPMENT_GUIDE.md` (detailed guide)

**Estimated Time**:
- First plugin: 6-8 hours
- Subsequent plugins: 2-4 hours (faster with experience)

---

**Last Updated**: 2025-11-06
**Template Version**: 1.0.0
