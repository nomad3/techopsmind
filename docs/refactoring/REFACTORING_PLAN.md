# Refactoring Plan: Company-Agnostic SRE MCP Server

**Date**: 2025-11-06
**Version**: 1.0
**Goal**: Transform Integral SRE Assistant into a startup-ready, company-agnostic SRE platform

---

## Executive Summary

Transform the current Integral-specific MCP server into a **pluggable, company-agnostic SRE platform** suitable for a startup/product/service. The refactor will separate core functionality from company-specific implementations using a plugin architecture.

**Current State**: Monolithic, Integral-specific (hardcoded hostnames, specific Prometheus queries, FX trading focus)
**Target State**: Pluggable core + company-specific plugins, generic monitoring patterns, extensible architecture

**Effort Estimate**: 40-60 hours over 2-3 weeks
**Risk**: MEDIUM (breaking changes, requires testing)
**Reward**: HIGH (reusable platform, marketable product)

---

## Analysis of Current Codebase

### Company-Specific Dependencies

**Hardcoded References** (found in 34 files):
1. **Hostnames**: `ppfxidb1`, `spfxiclob5`, etc. (hostname parsing in infrastructure.py)
2. **URLs**: `data1.integral.com`, `GATEWAY_HOST:2222`, `integraldev.atlassian.net`
3. **Naming**: "Integral", "FX", "CLOB", "Forex"
4. **SSH**: Gateway at `GATEWAY_HOST:2222`, user `aguileras`
5. **Slack Channels**: `#critical-alerts-review`, `#apps-ops2`
6. **Confluence Spaces**: `CS`, `INTEGRALWA`, `PLATFORM`

**Domain-Specific Logic**:
1. **Infrastructure Module** (`infrastructure.py`): Integral-specific hostname parsing
   - `pp` = London Primary
   - `fxi`, `adp`, `clob` system types
   - FX trading terminology

2. **Alert Context** (`alert_context.py`): Integral-specific error codes
   - `CLB-XX-029`, `UA-XX-008`, `FCC-XX-008`
   - LClobVS1 high-chatter baseline
   - 8 error families specific to Integral systems

3. **Monitoring** (5 modules): FX trading-specific checks
   - JBoss application servers
   - HAProxy configurations
   - Oracle databases (specific queries)
   - Messaging systems

4. **Data Server Ingestion** (`data_server_ingestion.py`): Scrapes `http://data1.integral.com`

### Core vs Company-Specific Breakdown

**Core (Reusable - 50%)**:
- MCP server framework
- Vector store (ChromaDB)
- Prometheus integration (generic)
- SSH multi-hop (pattern is generic)
- Alert analysis (AI-powered)
- Resource monitoring (NEW)
- Auto-ingestion pattern

**Company-Specific (Needs Abstraction - 50%)**:
- Hostname parsing logic
- Alert error codes and patterns
- Monitoring thresholds
- Server inventory format
- Dashboard URLs
- Operations scripts location

---

## Proposed Architecture

### 1. Core Platform (Company-Agnostic)

```
sre-mcp-platform/
├── core/
│   ├── mcp_server.py          # Generic MCP server framework
│   ├── vector_store.py        # Generic ChromaDB wrapper
│   ├── monitoring_base.py     # Base monitoring classes
│   ├── ssh_manager.py         # Generic SSH multi-hop
│   ├── alert_analyzer.py      # Generic AI alert analysis
│   ├── resource_monitor.py    # Resource tracking
│   └── plugin_loader.py       # Plugin system
│
├── plugins/
│   ├── __init__.py
│   ├── base.py                # Plugin interfaces
│   └── registry.py            # Plugin registration
│
├── config/
│   ├── default.yaml           # Default configuration
│   └── schema.yaml            # Config validation schema
│
└── utils/
    ├── prometheus.py          # Generic Prometheus client
    ├── slack.py               # Generic Slack client
    ├── confluence.py          # Generic Confluence client
    └── validators.py          # Input validation
```

### 2. Company Plugins (Integral Example)

```
plugins/
├── integral/
│   ├── __init__.py
│   ├── plugin.yaml            # Plugin metadata
│   ├── hostname_parser.py     # Integral hostname conventions
│   ├── alert_patterns.py      # Integral error codes
│   ├── monitoring_config.py   # Integral thresholds
│   ├── tools/                 # Integral-specific MCP tools
│   │   ├── fx_trading.py      # FX trading tools
│   │   ├── clob_monitor.py    # CLOB monitoring
│   │   └── oms_monitor.py     # OMS monitoring
│   └── data/
│       ├── alerts_context.yaml
│       └── server_inventory/
│
└── generic_company/           # Template for new companies
    ├── __init__.py
    ├── plugin.yaml
    ├── hostname_parser.py     # Customize naming
    ├── alert_patterns.py      # Customize error codes
    └── monitoring_config.py   # Customize thresholds
```

### 3. Plugin Interface

```python
# plugins/base.py

from abc import ABC, abstractmethod
from typing import List, Dict, Optional

class SREPlugin(ABC):
    """Base class for all SRE plugins"""

    @property
    @abstractmethod
    def name(self) -> str:
        """Plugin name"""
        pass

    @property
    @abstractmethod
    def version(self) -> str:
        """Plugin version"""
        pass

    @abstractmethod
    def get_tools(self) -> List[Tool]:
        """Return MCP tools provided by this plugin"""
        pass

    @abstractmethod
    def parse_hostname(self, hostname: str) -> Dict:
        """Parse hostname into components"""
        pass

    @abstractmethod
    def get_alert_patterns(self) -> Dict:
        """Return alert pattern configuration"""
        pass

    @abstractmethod
    def get_monitoring_thresholds(self) -> Dict:
        """Return monitoring thresholds"""
        pass

    def initialize(self, config: Dict) -> None:
        """Initialize plugin with configuration"""
        pass

    def cleanup(self) -> None:
        """Cleanup plugin resources"""
        pass
```

---

## Refactoring Phases

### Phase 1: Core Extraction (Week 1, 16-20 hours)

**Goal**: Extract generic functionality into reusable core

**Tasks**:
1. Create `core/` directory structure
2. Extract base classes:
   - MonitoringBase (from *_monitoring.py)
   - AlertAnalyzerBase (from alerts.py)
   - SSHManagerBase (from ssh_helper.py)
   - VectorStoreBase (from knowledge_base.py)

3. Make configurations pluggable:
   - Move hardcoded thresholds to config
   - Extract hostname patterns to plugin
   - Extract alert patterns to plugin

4. Create plugin interface and loader

**Files to Refactor**:
- `mcp_server.py` (4,346 lines) → Split into core + plugin registration
- `infrastructure.py` → Extract to plugin
- `alert_context.py` → Extract to plugin
- `*_monitoring.py` (5 files) → Extract base classes

**Deliverables**:
- ✅ Core framework (company-agnostic)
- ✅ Plugin interface defined
- ✅ Plugin loader working
- ✅ All tests still pass

---

### Phase 2: Integral Plugin Creation (Week 2, 12-16 hours)

**Goal**: Move Integral-specific code into a plugin

**Tasks**:
1. Create `plugins/integral/` structure
2. Move Integral-specific code:
   - Hostname parsing (infrastructure.py)
   - Alert patterns (alert_context.py, data/alerts_context.yaml)
   - Monitoring thresholds (all *_monitoring.py specific values)
   - FX trading tools (if any)

3. Create plugin configuration:
   - plugin.yaml (metadata)
   - config.yaml (Integral-specific settings)

4. Register plugin with core

**Files Created**:
- `plugins/integral/__init__.py`
- `plugins/integral/plugin.yaml`
- `plugins/integral/hostname_parser.py`
- `plugins/integral/alert_patterns.py`
- `plugins/integral/monitoring_config.py`
- `plugins/integral/tools/` (7-10 tool files)

**Deliverables**:
- ✅ Integral plugin complete
- ✅ All 33 tools work via plugin
- ✅ Backward compatible with current setup
- ✅ Tests pass with plugin enabled

---

### Phase 3: Security Hardening (Week 2-3, 8-12 hours)

**Goal**: Production-grade security for startup/SaaS offering

**Security Requirements**:

**1. Secrets Management**
- ✅ Remove hardcoded credentials from .env.example
- ✅ Use secret management service (AWS Secrets Manager, HashiCorp Vault)
- ✅ Encrypt secrets at rest
- ✅ Rotate credentials automatically

**2. Authentication & Authorization**
- ✅ Add API authentication for MCP server (if exposed)
- ✅ Role-based access control (RBAC) for tools
- ✅ Audit logging for all operations
- ✅ Rate limiting per user/plugin

**3. Input Validation**
- ✅ Validate all tool inputs against schemas
- ✅ Sanitize SQL/PromQL queries (prevent injection)
- ✅ Validate file paths (prevent directory traversal)
- ✅ Validate hostnames (prevent command injection)

**4. Network Security**
- ✅ TLS for all external connections
- ✅ Certificate validation
- ✅ Network policy enforcement
- ✅ VPN/bastion requirements documented

**5. Data Protection**
- ✅ Encrypt vector store at rest
- ✅ PII detection and masking
- ✅ Data retention policies
- ✅ GDPR compliance (if applicable)

**Files to Create**:
- `core/security/` directory
  - `auth.py` (authentication)
  - `rbac.py` (authorization)
  - `validators.py` (input validation)
  - `secrets.py` (secrets management)
  - `audit.py` (audit logging)

**Deliverables**:
- ✅ Security audit passing
- ✅ No hardcoded credentials
- ✅ Input validation on all tools
- ✅ Audit logs for all operations

---

### Phase 4: Generic Plugin Template (Week 3, 6-8 hours)

**Goal**: Make it easy for new companies to adopt

**Tasks**:
1. Create `plugins/template/` (copy-paste starter)
2. Create setup wizard: `poetry run setup-plugin --name=<company>`
3. Documentation: How to create a plugin
4. Example plugins:
   - `plugins/examples/simple/` - Minimal plugin
   - `plugins/examples/aws/` - AWS monitoring
   - `plugins/examples/kubernetes/` - K8s monitoring

**Plugin Template Structure**:
```
plugins/template/
├── README.md                  # Quick start guide
├── plugin.yaml                # Metadata (name, version, tools)
├── config.yaml.example        # Configuration template
├── __init__.py                # Plugin registration
├── hostname_parser.py         # Customize hostname parsing
├── alert_patterns.py          # Customize alert patterns
├── monitoring_config.py       # Customize thresholds
└── tools/                     # Custom MCP tools
    ├── __init__.py
    └── example_tool.py        # Example custom tool
```

**Deliverables**:
- ✅ Template plugin working
- ✅ Setup wizard functional
- ✅ Documentation complete
- ✅ 2-3 example plugins

---

### Phase 5: Best Practices & Productization (Week 3, 6-8 hours)

**Goal**: Production-ready, commercial-grade codebase

**Software Engineering Best Practices**:

**1. Code Quality**
- ✅ Type hints on all functions (mypy strict mode)
- ✅ Docstrings in Google style
- ✅ Unit test coverage >80%
- ✅ Integration test suite
- ✅ Performance benchmarks

**2. Architecture Patterns**
- ✅ Dependency injection
- ✅ Interface segregation
- ✅ Single responsibility principle
- ✅ Factory pattern for plugins
- ✅ Repository pattern for data access

**3. Error Handling**
- ✅ Custom exception hierarchy
- ✅ Graceful degradation
- ✅ Retry logic with exponential backoff
- ✅ Circuit breakers for external services
- ✅ Detailed error messages

**4. Observability**
- ✅ Structured logging (JSON)
- ✅ Metrics export (Prometheus format)
- ✅ Distributed tracing (OpenTelemetry)
- ✅ Health check endpoints
- ✅ Performance profiling

**5. Configuration**
- ✅ Environment-based config (dev, staging, prod)
- ✅ Config validation with Pydantic
- ✅ Hot reload support
- ✅ Feature flags
- ✅ Multi-tenancy support

**Files to Create/Refactor**:
- `core/exceptions.py` (custom exceptions)
- `core/logging.py` (structured logging)
- `core/metrics.py` (metrics export)
- `core/health.py` (health checks)
- `core/config.py` (config management with Pydantic)
- `tests/` (comprehensive test suite)

**Deliverables**:
- ✅ >80% test coverage
- ✅ Type checking passing (mypy strict)
- ✅ Linting passing (ruff, black)
- ✅ Performance benchmarks documented
- ✅ Production deployment guide

---

## Detailed Refactoring Steps

### Step 1: Create Plugin Architecture (4-6 hours)

**1.1 Define Plugin Interface**
```python
# core/plugins/base.py

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from mcp.types import Tool

class SREPlugin(ABC):
    """Base class for all SRE plugins"""

    @property
    @abstractmethod
    def metadata(self) -> Dict[str, Any]:
        """Plugin metadata (name, version, author, description)"""
        pass

    @abstractmethod
    def get_tools(self) -> List[Tool]:
        """MCP tools provided by this plugin"""
        pass

    @abstractmethod
    def parse_hostname(self, hostname: str) -> Dict[str, Any]:
        """Parse hostname into structured data"""
        pass

    @abstractmethod
    def get_alert_patterns(self) -> Dict[str, Any]:
        """Alert pattern configuration"""
        pass

    @abstractmethod
    def get_monitoring_thresholds(self) -> Dict[str, float]:
        """Monitoring thresholds (cpu, memory, disk, etc.)"""
        pass

    def initialize(self, config: Dict) -> None:
        """Initialize plugin (called once at startup)"""
        pass

    def cleanup(self) -> None:
        """Cleanup resources (called on shutdown)"""
        pass

    def validate_config(self, config: Dict) -> bool:
        """Validate plugin configuration"""
        return True
```

**1.2 Create Plugin Loader**
```python
# core/plugins/loader.py

from pathlib import Path
from typing import List, Dict
import importlib.util
import yaml

class PluginLoader:
    """Load and manage SRE plugins"""

    def __init__(self, plugins_dir: str = "plugins"):
        self.plugins_dir = Path(plugins_dir)
        self.loaded_plugins: Dict[str, SREPlugin] = {}

    def discover_plugins(self) -> List[str]:
        """Discover available plugins"""
        plugins = []
        for plugin_dir in self.plugins_dir.iterdir():
            if plugin_dir.is_dir() and (plugin_dir / "plugin.yaml").exists():
                plugins.append(plugin_dir.name)
        return plugins

    def load_plugin(self, plugin_name: str) -> SREPlugin:
        """Load a plugin by name"""
        plugin_dir = self.plugins_dir / plugin_name
        plugin_file = plugin_dir / "__init__.py"

        if not plugin_file.exists():
            raise ValueError(f"Plugin {plugin_name} not found")

        # Load plugin metadata
        metadata_file = plugin_dir / "plugin.yaml"
        with open(metadata_file) as f:
            metadata = yaml.safe_load(f)

        # Load plugin module
        spec = importlib.util.spec_from_file_location(plugin_name, plugin_file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Get plugin class
        plugin_class = getattr(module, metadata.get("class_name", "Plugin"))
        plugin = plugin_class()

        # Initialize with config
        config_file = plugin_dir / "config.yaml"
        if config_file.exists():
            with open(config_file) as f:
                config = yaml.safe_load(f)
                plugin.initialize(config)

        self.loaded_plugins[plugin_name] = plugin
        return plugin

    def load_all_plugins(self, enabled_plugins: List[str] = None) -> Dict[str, SREPlugin]:
        """Load all enabled plugins"""
        if enabled_plugins is None:
            enabled_plugins = self.discover_plugins()

        for plugin_name in enabled_plugins:
            try:
                self.load_plugin(plugin_name)
            except Exception as e:
                logger.error(f"Failed to load plugin {plugin_name}: {e}")

        return self.loaded_plugins
```

**1.3 Update MCP Server**
```python
# core/mcp_server.py (refactored)

from core.plugins.loader import PluginLoader

# Initialize plugin system
plugin_loader = PluginLoader("plugins")
enabled_plugins = os.getenv("ENABLED_PLUGINS", "integral").split(",")
plugins = plugin_loader.load_all_plugins(enabled_plugins)

@server.list_tools()
async def list_tools() -> list[Tool]:
    """List all tools from core + plugins"""
    tools = []

    # Add core tools
    tools.extend(get_core_tools())

    # Add plugin tools
    for plugin_name, plugin in plugins.items():
        tools.extend(plugin.get_tools())

    return tools
```

---

### Step 2: Extract Core Monitoring (6-8 hours)

**2.1 Create Base Monitoring Class**
```python
# core/monitoring_base.py

from abc import ABC, abstractmethod
from typing import Dict, List, Any

class MonitoringBase(ABC):
    """Base class for all monitoring modules"""

    def __init__(self, prometheus_url: str, config: Dict = None):
        self.prometheus_url = prometheus_url
        self.config = config or {}

    @abstractmethod
    def get_health_queries(self) -> Dict[str, str]:
        """Return PromQL queries for health checks"""
        pass

    @abstractmethod
    def evaluate_health(self, metrics: Dict) -> Dict[str, Any]:
        """Evaluate health based on metrics and thresholds"""
        pass

    def check_health(self, instance: str) -> Dict[str, Any]:
        """Generic health check implementation"""
        # 1. Get queries
        queries = self.get_health_queries()

        # 2. Execute queries against Prometheus
        metrics = self._execute_queries(queries, instance)

        # 3. Evaluate health (plugin-specific)
        health = self.evaluate_health(metrics)

        return health
```

**2.2 Refactor Existing Monitors**
```python
# plugins/integral/monitoring/jboss_monitor.py (moved from core)

from core.monitoring_base import MonitoringBase

class IntegralJBossMonitoring(MonitoringBase):
    """Integral-specific JBoss monitoring"""

    def get_health_queries(self) -> Dict[str, str]:
        """Integral JBoss PromQL queries"""
        return {
            "jvm_heap": 'jvm_memory_used_bytes{area="heap"} / jvm_memory_max_bytes{area="heap"} * 100',
            "gc_count": 'jvm_gc_pause_seconds_count',
            # ... Integral-specific queries
        }

    def evaluate_health(self, metrics: Dict) -> Dict[str, Any]:
        """Evaluate using Integral thresholds"""
        thresholds = self.config.get("thresholds", {})
        # ... evaluation logic
```

---

### Step 3: Configuration Management (4-6 hours)

**3.1 Create Config Schema**
```python
# core/config.py

from pydantic import BaseModel, Field, validator
from typing import List, Dict, Optional

class PrometheusConfig(BaseModel):
    """Prometheus configuration"""
    url: str
    timeout: int = Field(default=10, ge=1, le=60)
    regions: Dict[str, str] = Field(default_factory=dict)

class SSHConfig(BaseModel):
    """SSH configuration"""
    gateway_host: str
    gateway_port: int = Field(default=22, ge=1, le=65535)
    gateway_user: str
    # No password here - use secrets manager
    use_ssh_keys: bool = True
    key_path: Optional[str] = None

class VectorStoreConfig(BaseModel):
    """Vector store configuration"""
    persist_directory: str = "data/vector_store"
    embedding_model: str = "all-MiniLM-L6-v2"
    batch_size: int = Field(default=100, ge=1, le=1000)

class ServerConfig(BaseModel):
    """MCP server configuration"""
    name: str
    version: str
    enabled_plugins: List[str] = Field(default_factory=lambda: ["integral"])
    prometheus: PrometheusConfig
    ssh: Optional[SSHConfig] = None
    vector_store: VectorStoreConfig
    resource_limits: Dict[str, int] = Field(default_factory=lambda: {"memory_mb": 2000})

    @validator("enabled_plugins")
    def validate_plugins(cls, v):
        if not v:
            raise ValueError("At least one plugin must be enabled")
        return v
```

**3.2 Environment-Specific Configs**
```yaml
# config/production.yaml
server:
  name: "sre-mcp-server"
  version: "1.0.0"
  enabled_plugins:
    - integral
  resource_limits:
    memory_mb: 4000
    max_connections: 100
    max_requests_per_minute: 1000

prometheus:
  url: "${PROMETHEUS_URL}"
  timeout: 30
  regions:
    NY: "${PROMETHEUS_NY_URL}"
    LDN: "${PROMETHEUS_LDN_URL}"

vector_store:
  persist_directory: "/var/lib/sre-mcp/vector_store"
  embedding_model: "all-MiniLM-L6-v2"
  encryption_enabled: true

security:
  secrets_backend: "aws_secrets_manager"
  enable_audit_log: true
  audit_log_path: "/var/log/sre-mcp/audit.log"
  rbac_enabled: true
```

---

### Step 4: Security Implementation (8-10 hours)

**4.1 Secrets Management**
```python
# core/security/secrets.py

from abc import ABC, abstractmethod
from typing import Optional
import boto3
import hvac  # HashiCorp Vault
from cryptography.fernet import Fernet

class SecretsManager(ABC):
    @abstractmethod
    def get_secret(self, key: str) -> Optional[str]:
        """Retrieve a secret"""
        pass

class AWSSecretsManager(SecretsManager):
    def __init__(self, region: str = "us-east-1"):
        self.client = boto3.client('secretsmanager', region_name=region)

    def get_secret(self, key: str) -> Optional[str]:
        try:
            response = self.client.get_secret_value(SecretId=key)
            return response['SecretString']
        except Exception as e:
            logger.error(f"Failed to get secret {key}: {e}")
            return None

class VaultSecretsManager(SecretsManager):
    def __init__(self, vault_url: str, token: str):
        self.client = hvac.Client(url=vault_url, token=token)

    def get_secret(self, key: str) -> Optional[str]:
        try:
            secret = self.client.secrets.kv.v2.read_secret_version(path=key)
            return secret['data']['data']['value']
        except Exception as e:
            logger.error(f"Failed to get secret {key}: {e}")
            return None

class LocalSecretsManager(SecretsManager):
    """Local secrets (development only)"""
    def __init__(self, encryption_key: Optional[bytes] = None):
        self.cipher = Fernet(encryption_key) if encryption_key else None

    def get_secret(self, key: str) -> Optional[str]:
        value = os.getenv(key)
        if value and self.cipher:
            return self.cipher.decrypt(value.encode()).decode()
        return value
```

**4.2 Input Validation**
```python
# core/security/validators.py

import re
from typing import Any

class InputValidator:
    """Validate and sanitize inputs"""

    @staticmethod
    def validate_hostname(hostname: str) -> bool:
        """Validate hostname format (prevent command injection)"""
        # Only allow alphanumeric, dash, underscore, dot
        pattern = r'^[a-zA-Z0-9\-_.]+$'
        if not re.match(pattern, hostname):
            raise ValueError(f"Invalid hostname format: {hostname}")
        if len(hostname) > 255:
            raise ValueError("Hostname too long (max 255 chars)")
        return True

    @staticmethod
    def validate_promql(query: str) -> bool:
        """Validate PromQL query (prevent injection)"""
        # Block dangerous patterns
        forbidden = ['__', 'system', 'process_', 'node_filesystem_']
        for pattern in forbidden:
            if pattern in query.lower():
                raise ValueError(f"Forbidden pattern in query: {pattern}")

        # Only allow safe characters
        if not re.match(r'^[a-zA-Z0-9_{}()\[\]\'",.<>=+\-*/ ]+$', query):
            raise ValueError("Invalid characters in PromQL query")

        return True

    @staticmethod
    def validate_file_path(path: str, allowed_base: str) -> bool:
        """Validate file path (prevent directory traversal)"""
        from pathlib import Path

        resolved = Path(path).resolve()
        allowed = Path(allowed_base).resolve()

        if not str(resolved).startswith(str(allowed)):
            raise ValueError(f"Path outside allowed directory: {path}")

        return True

    @staticmethod
    def sanitize_command(command: str) -> str:
        """Sanitize shell command (prevent injection)"""
        # Remove dangerous characters
        forbidden_chars = [';', '|', '&', '$', '`', '\n', '\r']
        for char in forbidden_chars:
            if char in command:
                raise ValueError(f"Forbidden character in command: {char}")
        return command
```

**4.3 RBAC**
```python
# core/security/rbac.py

from enum import Enum
from typing import Set, List

class Permission(Enum):
    """Available permissions"""
    READ_METRICS = "read:metrics"
    WRITE_DATA = "write:data"
    EXECUTE_SSH = "execute:ssh"
    MANAGE_PLUGINS = "manage:plugins"
    ADMIN = "admin"

class Role:
    """User role with permissions"""
    def __init__(self, name: str, permissions: Set[Permission]):
        self.name = name
        self.permissions = permissions

# Predefined roles
ROLES = {
    "viewer": Role("viewer", {Permission.READ_METRICS}),
    "operator": Role("operator", {Permission.READ_METRICS, Permission.WRITE_DATA}),
    "admin": Role("admin", {Permission.ADMIN, Permission.READ_METRICS, Permission.WRITE_DATA, Permission.EXECUTE_SSH, Permission.MANAGE_PLUGINS}),
}

class RBACManager:
    """Manage role-based access control"""

    def __init__(self):
        self.user_roles: Dict[str, Role] = {}

    def assign_role(self, user: str, role_name: str):
        """Assign role to user"""
        if role_name not in ROLES:
            raise ValueError(f"Unknown role: {role_name}")
        self.user_roles[user] = ROLES[role_name]

    def check_permission(self, user: str, permission: Permission) -> bool:
        """Check if user has permission"""
        role = self.user_roles.get(user)
        if not role:
            return False
        return permission in role.permissions or Permission.ADMIN in role.permissions
```

**4.4 Audit Logging**
```python
# core/security/audit.py

import json
from datetime import datetime
from typing import Dict, Any

class AuditLogger:
    """Audit log for all operations"""

    def __init__(self, log_path: str = "logs/audit.log"):
        self.log_path = log_path

    def log_operation(
        self,
        user: str,
        tool: str,
        action: str,
        parameters: Dict[str, Any],
        result: str,
        success: bool
    ):
        """Log an operation"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "user": user,
            "tool": tool,
            "action": action,
            "parameters": self._sanitize_params(parameters),
            "result": result[:200],  # Truncate long results
            "success": success
        }

        with open(self.log_path, 'a') as f:
            f.write(json.dumps(entry) + "\n")

    def _sanitize_params(self, params: Dict) -> Dict:
        """Remove sensitive data from parameters"""
        sanitized = params.copy()
        sensitive_keys = ['password', 'token', 'secret', 'key', 'credential']

        for key in list(sanitized.keys()):
            if any(s in key.lower() for s in sensitive_keys):
                sanitized[key] = "***REDACTED***"

        return sanitized
```

---

### Step 5: Integral Plugin Migration (8-10 hours)

**5.1 Create Plugin Structure**
```bash
plugins/integral/
├── __init__.py                # Plugin registration
├── plugin.yaml                # Metadata
├── config.yaml                # Integral configuration
├── hostname_parser.py         # Infrastructure.py logic
├── alert_patterns.py          # Alert_context.py logic
├── monitoring_config.py       # Thresholds from all monitors
├── tools/
│   ├── __init__.py
│   ├── fx_trading.py         # FX-specific tools
│   ├── infrastructure.py     # Server health tools
│   ├── alerts.py             # Alert tools
│   ├── vector_store.py       # Vector store tools
│   └── ssh.py                # SSH tools
└── data/
    ├── alerts_context.yaml
    └── server_inventory/
```

**5.2 Plugin Metadata**
```yaml
# plugins/integral/plugin.yaml

name: "integral"
version: "1.0.0"
author: "Integral SRE Team"
description: "Integral FX trading infrastructure monitoring plugin"
class_name: "IntegralPlugin"

tools:
  - analyze_alerts
  - triage_service
  - check_server_health
  - check_jboss_health
  - check_database_health
  - check_haproxy_health
  - check_messaging_health
  # ... all 33 tools

dependencies:
  prometheus_regions:
    - NY
    - LDN
    - TYO
    - SG
    - UAT
  ssh_required: true
  vector_store_collections:
    - confluence_docs
    - server_inventory
    - slack_messages
    - ops_channel_messages
```

**5.3 Plugin Implementation**
```python
# plugins/integral/__init__.py

from core.plugins.base import SREPlugin
from .hostname_parser import IntegralHostnameParser
from .alert_patterns import IntegralAlertPatterns
from .monitoring_config import IntegralMonitoringConfig
from .tools import get_integral_tools

class IntegralPlugin(SREPlugin):
    """Integral FX trading infrastructure plugin"""

    def __init__(self):
        self.hostname_parser = IntegralHostnameParser()
        self.alert_patterns = IntegralAlertPatterns()
        self.monitoring_config = IntegralMonitoringConfig()
        self.config = {}

    @property
    def metadata(self) -> Dict[str, Any]:
        return {
            "name": "integral",
            "version": "1.0.0",
            "author": "Integral SRE Team",
            "description": "Integral FX trading monitoring"
        }

    def get_tools(self) -> List[Tool]:
        """Return all 33 Integral tools"""
        return get_integral_tools(
            self.hostname_parser,
            self.alert_patterns,
            self.monitoring_config,
            self.config
        )

    def parse_hostname(self, hostname: str) -> Dict[str, Any]:
        """Integral hostname parsing (pp, sp, fxi, etc.)"""
        return self.hostname_parser.parse(hostname)

    def get_alert_patterns(self) -> Dict[str, Any]:
        """Integral alert patterns (CLB-XX-029, etc.)"""
        return self.alert_patterns.get_patterns()

    def get_monitoring_thresholds(self) -> Dict[str, float]:
        """Integral monitoring thresholds"""
        return self.monitoring_config.get_thresholds()

    def initialize(self, config: Dict) -> None:
        """Initialize with Integral-specific config"""
        self.config = config
        # Load alerts_context.yaml
        # Initialize SSH to GATEWAY_HOST:2222
        # Setup Integral Prometheus URLs
```

---

### Step 6: Generic Plugin Template (4-6 hours)

**6.1 Template Structure**
```
plugins/template/
├── README.md
├── plugin.yaml.example
├── config.yaml.example
├── __init__.py
├── hostname_parser.py
├── alert_patterns.py
├── monitoring_config.py
└── tools/
    └── example_tool.py
```

**6.2 Setup Wizard**
```python
# cli/setup_plugin.py

import click
from pathlib import Path
import shutil

@click.command()
@click.option('--name', prompt='Plugin name', help='Name of the plugin')
@click.option('--author', prompt='Author', help='Plugin author')
@click.option('--company', prompt='Company name', help='Company name')
def setup_plugin(name: str, author: str, company: str):
    """Create a new plugin from template"""

    plugin_dir = Path(f"plugins/{name}")

    if plugin_dir.exists():
        click.echo(f"Error: Plugin '{name}' already exists")
        return 1

    # Copy template
    template_dir = Path("plugins/template")
    shutil.copytree(template_dir, plugin_dir)

    # Customize files
    plugin_yaml = plugin_dir / "plugin.yaml"
    content = plugin_yaml.read_text()
    content = content.replace("{{NAME}}", name)
    content = content.replace("{{AUTHOR}}", author)
    content = content.replace("{{COMPANY}}", company)
    plugin_yaml.write_text(content)

    click.echo(f"✅ Plugin '{name}' created at {plugin_dir}")
    click.echo(f"\nNext steps:")
    click.echo(f"1. Edit {plugin_dir}/config.yaml")
    click.echo(f"2. Implement hostname_parser.py")
    click.echo(f"3. Add custom tools in tools/")
    click.echo(f"4. Enable: ENABLED_PLUGINS={name}")

if __name__ == '__main__':
    setup_plugin()
```

---

## Security Hardening Checklist

### Secrets & Credentials
- [ ] Remove all hardcoded credentials from code
- [ ] Move .env values to secrets manager (AWS/Vault)
- [ ] Encrypt .env file for local development
- [ ] Implement credential rotation
- [ ] Add secrets scanning in CI/CD

### Authentication & Authorization
- [ ] Add API key authentication for MCP server (if exposed)
- [ ] Implement RBAC for tool access
- [ ] Add user management system
- [ ] Audit log all operations
- [ ] Rate limiting per user

### Input Validation
- [ ] Validate all tool inputs against schemas
- [ ] Sanitize hostnames (prevent command injection)
- [ ] Validate PromQL queries (prevent injection)
- [ ] Validate file paths (prevent traversal)
- [ ] Escape shell commands

### Network Security
- [ ] TLS for all external connections
- [ ] Certificate pinning for Prometheus
- [ ] VPN/bastion documentation
- [ ] Network segmentation guidelines
- [ ] Firewall rules documented

### Data Protection
- [ ] Encrypt vector store at rest
- [ ] PII detection in logs
- [ ] Data retention policies
- [ ] GDPR compliance plan
- [ ] Backup encryption

### Dependency Security
- [ ] Pin all dependencies (poetry.lock)
- [ ] Regular security scans (safety, bandit)
- [ ] Vulnerability monitoring
- [ ] Update policy documented
- [ ] CVE response plan

---

## Startup-Ready Features

### Multi-Tenancy
```python
# core/tenancy.py

class Tenant:
    """Represents a customer/company"""
    def __init__(self, tenant_id: str, config: Dict):
        self.id = tenant_id
        self.config = config
        self.plugin = self._load_plugin()

class TenantManager:
    """Manage multiple tenants (customers)"""
    def __init__(self):
        self.tenants: Dict[str, Tenant] = {}

    def add_tenant(self, tenant_id: str, config: Dict):
        """Onboard new customer"""
        tenant = Tenant(tenant_id, config)
        self.tenants[tenant_id] = tenant

    def get_tools_for_tenant(self, tenant_id: str) -> List[Tool]:
        """Get tools for specific tenant"""
        tenant = self.tenants.get(tenant_id)
        return tenant.plugin.get_tools() if tenant else []
```

### SaaS Features
- [ ] Multi-tenant isolation
- [ ] Usage metering (for billing)
- [ ] Rate limiting per tenant
- [ ] Quotas (API calls, vector store size)
- [ ] White-labeling support
- [ ] SSO integration (SAML, OAuth)

### Productization
- [ ] Web UI (React dashboard)
- [ ] Public API documentation
- [ ] SDK for custom integrations
- [ ] Marketplace for plugins
- [ ] Example integrations (AWS, GCP, Kubernetes)
- [ ] Helm charts for K8s deployment
- [ ] Docker images for easy deployment

---

## Refactoring Execution Plan

### Phase 1: Preparation (Week 1)
**Day 1-2**: Core extraction + plugin interface
**Day 3-4**: Configuration management + validation
**Day 5**: Testing and documentation

### Phase 2: Migration (Week 2)
**Day 6-7**: Create Integral plugin
**Day 8-9**: Security hardening
**Day 10**: Testing and validation

### Phase 3: Productization (Week 3)
**Day 11-12**: Generic plugin template + setup wizard
**Day 13-14**: Documentation + examples
**Day 15**: Final testing + deployment guide

---

## Success Criteria

### Technical
- ✅ Core framework is company-agnostic (zero hardcoded company refs)
- ✅ Integral functionality preserved via plugin
- ✅ New companies can create plugins in <4 hours
- ✅ All 33 tools work via plugin system
- ✅ Test coverage >80%
- ✅ Security audit passing
- ✅ No memory/CPU leaks

### Business
- ✅ Deployable to any company in <1 day
- ✅ SaaS-ready (multi-tenant support)
- ✅ Extensible (plugin marketplace potential)
- ✅ Commercial-grade documentation
- ✅ Enterprise security standards

---

## Files to Create/Move

### New Structure
```
sre-mcp-platform/
├── core/                      # Company-agnostic core
│   ├── mcp_server.py         # Refactored from integral_sre/
│   ├── vector_store.py       # Generic wrapper
│   ├── monitoring_base.py    # Base classes
│   ├── ssh_manager.py        # Generic SSH
│   ├── alert_analyzer.py     # Generic AI analysis
│   ├── resource_monitor.py   # Moved from integral_sre/
│   ├── plugins/
│   │   ├── base.py           # Plugin interface
│   │   ├── loader.py         # Plugin loader
│   │   └── registry.py       # Plugin registry
│   ├── security/
│   │   ├── secrets.py        # Secrets management
│   │   ├── rbac.py           # Authorization
│   │   ├── validators.py     # Input validation
│   │   └── audit.py          # Audit logging
│   └── config/
│       ├── config.py         # Pydantic models
│       └── loader.py         # Config loader
│
├── plugins/
│   ├── integral/             # Integral-specific plugin
│   │   ├── ... (see above)
│   ├── template/             # Template for new plugins
│   └── examples/             # Example plugins
│
├── cli/
│   ├── setup_plugin.py       # Plugin setup wizard
│   └── admin.py              # Admin CLI
│
├── tests/
│   ├── core/                 # Core tests
│   ├── plugins/              # Plugin tests
│   └── integration/          # E2E tests
│
└── docs/
    ├── ARCHITECTURE.md        # System architecture
    ├── PLUGIN_GUIDE.md        # How to create plugins
    ├── SECURITY.md            # Security guidelines
    ├── DEPLOYMENT.md          # Deployment guide
    └── API_REFERENCE.md       # API documentation
```

---

## Backward Compatibility Strategy

### Migration Path
1. **Week 1**: Core + plugin system (Integral works via plugin)
2. **Week 2**: Both old and new structures supported
3. **Week 3**: Deprecate old structure, new only

### Compatibility Layer
```python
# compatibility.py (temporary)

# Provide backward compatible imports
from core.mcp_server import Server as CoreServer
from plugins.integral import IntegralPlugin

# Legacy compatibility
def get_legacy_server():
    """Create server with Integral plugin (backward compatible)"""
    plugin = IntegralPlugin()
    server = CoreServer(plugins=[plugin])
    return server

# Allow old imports
__all__ = ['get_legacy_server', 'CoreServer']
```

---

## Next Steps

**Immediate**:
1. Create refactor branch: `git checkout -b refactor/company-agnostic`
2. Review and approve this plan
3. Begin Phase 1 (core extraction)

**Questions to Answer**:
1. Target market: Small companies, enterprises, or both?
2. Pricing model: Open source core + paid plugins? SaaS?
3. Support model: Community, commercial, or both?
4. Branding: Keep "Integral SRE" or rename?
5. License: MIT, Apache 2.0, or proprietary?

---

**Status**: Plan ready for approval
**Estimated Effort**: 40-60 hours (2-3 weeks)
**Risk**: Medium (breaking changes)
**Reward**: High (reusable platform, marketable product)
