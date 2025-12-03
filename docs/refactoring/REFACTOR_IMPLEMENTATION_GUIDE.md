# Refactoring Implementation Guide

**Branch**: `refactor/company-agnostic`
**Created**: 2025-11-06
**Goal**: Transform into startup-ready, company-agnostic SRE platform

---

## Overview

This guide provides step-by-step instructions for refactoring the Integral SRE Assistant into a commercial-grade, company-agnostic platform. Follow the phases sequentially.

**Total Effort**: 40-60 hours (2-3 weeks)
**Team**: 1-2 developers
**Breaking Changes**: YES (requires migration)

---

## Phase 1: Core Framework (Week 1, 16-20 hours)

### Day 1: Setup and Structure (4 hours)

**Step 1.1: Create Directory Structure**
```bash
mkdir -p core/{plugins,security,config,monitoring,utils}
mkdir -p plugins/{integral,template,examples}
mkdir -p cli
mkdir -p tests/{core,plugins,integration}
```

**Step 1.2: Copy Files to Refactor**
```bash
# These will be refactored in place
cp integral_sre/mcp_server.py core/mcp_server.py.wip
cp integral_sre/resource_monitor.py core/resource_monitor.py
cp integral_sre/knowledge_base.py core/vector_store.py.wip
```

**Step 1.3: Create Plugin Interface**

Create `core/plugins/base.py`:
```python
"""
Base plugin interface for SRE platform
All company-specific implementations must inherit from SREPlugin
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from mcp.types import Tool

class SREPlugin(ABC):
    """
    Base class for all SRE plugins

    Each company creates a plugin implementing this interface
    to provide company-specific monitoring, alerting, and operations.
    """

    @property
    @abstractmethod
    def metadata(self) -> Dict[str, Any]:
        """
        Plugin metadata

        Returns:
            Dict with: name, version, author, description, tools_count
        """
        pass

    @abstractmethod
    def get_tools(self) -> List[Tool]:
        """
        Get MCP tools provided by this plugin

        Returns:
            List of MCP Tool objects
        """
        pass

    @abstractmethod
    def parse_hostname(self, hostname: str) -> Dict[str, Any]:
        """
        Parse hostname into components based on company conventions

        Args:
            hostname: Server hostname (e.g., "ppfxidb1" for Integral)

        Returns:
            Dict with: environment, location, server_type, number, description
        """
        pass

    @abstractmethod
    def get_alert_patterns(self) -> Dict[str, Any]:
        """
        Get company-specific alert patterns and error codes

        Returns:
            Dict with error families, high-chatter services, noise patterns
        """
        pass

    @abstractmethod
    def get_monitoring_thresholds(self) -> Dict[str, float]:
        """
        Get monitoring thresholds for health checks

        Returns:
            Dict with cpu_warning, cpu_critical, memory_warning, etc.
        """
        pass

    def initialize(self, config: Dict) -> None:
        """
        Initialize plugin with configuration

        Args:
            config: Plugin-specific configuration dict

        Called once at startup
        """
        pass

    def cleanup(self) -> None:
        """
        Cleanup plugin resources

        Called on shutdown
        """
        pass

    def validate_config(self, config: Dict) -> bool:
        """
        Validate plugin configuration

        Args:
            config: Configuration to validate

        Returns:
            True if valid

        Raises:
            ValueError if invalid
        """
        return True

    def get_vector_collections(self) -> List[str]:
        """
        Get vector store collection names used by this plugin

        Returns:
            List of collection names (e.g., ["confluence_docs", "alerts"])
        """
        return []

    def get_prometheus_regions(self) -> Dict[str, str]:
        """
        Get Prometheus regional endpoints

        Returns:
            Dict mapping region code → Prometheus URL
        """
        return {}

    def get_ssh_config(self) -> Optional[Dict[str, Any]]:
        """
        Get SSH configuration for multi-hop access

        Returns:
            Dict with gateway_host, gateway_port, gateway_user, etc.
            None if SSH not used
        """
        return None
```

**Deliverable**: `core/plugins/base.py` (150 lines)

---

**Step 1.4: Create Plugin Loader**

Create `core/plugins/loader.py`:
```python
"""
Plugin loader and registry
Discovers, loads, and manages SRE plugins
"""
from pathlib import Path
from typing import List, Dict, Optional
import importlib.util
import yaml
from .base import SREPlugin
from ..utils.logger import get_logger

logger = get_logger(__name__)

class PluginLoader:
    """
    Load and manage SRE plugins

    Plugins are discovered in the plugins/ directory
    Each plugin must have:
    - plugin.yaml (metadata)
    - __init__.py (with Plugin class)
    """

    def __init__(self, plugins_dir: str = "plugins"):
        self.plugins_dir = Path(plugins_dir)
        self.loaded_plugins: Dict[str, SREPlugin] = {}
        self._ensure_plugins_dir()

    def _ensure_plugins_dir(self):
        """Ensure plugins directory exists"""
        if not self.plugins_dir.exists():
            self.plugins_dir.mkdir(parents=True)
            logger.warning(f"Created plugins directory: {self.plugins_dir}")

    def discover_plugins(self) -> List[str]:
        """
        Discover available plugins

        Returns:
            List of plugin names
        """
        plugins = []

        for plugin_dir in self.plugins_dir.iterdir():
            if not plugin_dir.is_dir():
                continue

            # Skip template and examples
            if plugin_dir.name in ['template', 'examples', '__pycache__']:
                continue

            # Must have plugin.yaml
            if (plugin_dir / "plugin.yaml").exists():
                plugins.append(plugin_dir.name)
                logger.debug(f"Discovered plugin: {plugin_dir.name}")

        logger.info(f"Discovered {len(plugins)} plugins: {plugins}")
        return plugins

    def load_plugin(self, plugin_name: str) -> SREPlugin:
        """
        Load a specific plugin

        Args:
            plugin_name: Name of plugin to load

        Returns:
            Loaded plugin instance

        Raises:
            ValueError if plugin not found or invalid
        """
        plugin_dir = self.plugins_dir / plugin_name

        if not plugin_dir.exists():
            raise ValueError(f"Plugin directory not found: {plugin_dir}")

        # Load metadata
        metadata_file = plugin_dir / "plugin.yaml"
        if not metadata_file.exists():
            raise ValueError(f"plugin.yaml not found in {plugin_dir}")

        with open(metadata_file) as f:
            metadata = yaml.safe_load(f)

        logger.info(f"Loading plugin: {plugin_name} v{metadata.get('version', 'unknown')}")

        # Load plugin module
        plugin_file = plugin_dir / "__init__.py"
        if not plugin_file.exists():
            raise ValueError(f"__init__.py not found in {plugin_dir}")

        spec = importlib.util.spec_from_file_location(plugin_name, plugin_file)
        if spec is None or spec.loader is None:
            raise ValueError(f"Failed to load plugin spec for {plugin_name}")

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Get plugin class
        class_name = metadata.get("class_name", "Plugin")
        if not hasattr(module, class_name):
            raise ValueError(f"Plugin class '{class_name}' not found in {plugin_name}")

        plugin_class = getattr(module, class_name)
        plugin = plugin_class()

        # Load plugin-specific config
        config_file = plugin_dir / "config.yaml"
        if config_file.exists():
            with open(config_file) as f:
                config = yaml.safe_load(f)

            # Validate config
            if not plugin.validate_config(config):
                raise ValueError(f"Invalid configuration for plugin {plugin_name}")

            # Initialize plugin
            plugin.initialize(config)

        self.loaded_plugins[plugin_name] = plugin
        logger.info(f"✅ Loaded plugin: {plugin_name} ({len(plugin.get_tools())} tools)")

        return plugin

    def load_all_plugins(self, enabled_plugins: Optional[List[str]] = None) -> Dict[str, SREPlugin]:
        """
        Load all enabled plugins

        Args:
            enabled_plugins: List of plugin names to load (None = discover all)

        Returns:
            Dict mapping plugin name → plugin instance
        """
        if enabled_plugins is None:
            enabled_plugins = self.discover_plugins()

        loaded_count = 0
        failed_count = 0

        for plugin_name in enabled_plugins:
            try:
                self.load_plugin(plugin_name)
                loaded_count += 1
            except Exception as e:
                logger.error(f"Failed to load plugin {plugin_name}: {e}")
                failed_count += 1

        logger.info(f"Plugin loading complete: {loaded_count} loaded, {failed_count} failed")

        return self.loaded_plugins

    def get_plugin(self, plugin_name: str) -> Optional[SREPlugin]:
        """Get loaded plugin by name"""
        return self.loaded_plugins.get(plugin_name)

    def get_all_tools(self) -> List[Tool]:
        """Get all tools from all loaded plugins"""
        tools = []
        for plugin_name, plugin in self.loaded_plugins.items():
            plugin_tools = plugin.get_tools()
            logger.debug(f"Plugin {plugin_name}: {len(plugin_tools)} tools")
            tools.extend(plugin_tools)

        return tools

    def cleanup_all(self):
        """Cleanup all loaded plugins"""
        for plugin_name, plugin in self.loaded_plugins.items():
            try:
                plugin.cleanup()
                logger.info(f"Cleaned up plugin: {plugin_name}")
            except Exception as e:
                logger.error(f"Error cleaning up plugin {plugin_name}: {e}")

        self.loaded_plugins.clear()
```

**Deliverable**: `core/plugins/loader.py` (200 lines)

---

### Day 2: Configuration Management (4 hours)

**Step 2.1: Create Config Models with Pydantic**

Create `core/config/models.py`:
```python
"""
Configuration models with validation
Uses Pydantic for type safety and validation
"""
from pydantic import BaseModel, Field, validator, SecretStr
from typing import List, Dict, Optional, Literal
from pathlib import Path

class PrometheusConfig(BaseModel):
    """Prometheus configuration"""
    url: str = Field(..., description="Primary Prometheus URL")
    timeout: int = Field(default=10, ge=1, le=120)
    regions: Dict[str, str] = Field(default_factory=dict)

    @validator("url")
    def validate_url(cls, v):
        if not v.startswith(("http://", "https://")):
            raise ValueError("Prometheus URL must start with http:// or https://")
        return v

class SSHConfig(BaseModel):
    """SSH configuration"""
    gateway_host: str
    gateway_port: int = Field(default=22, ge=1, le=65535)
    gateway_user: str
    use_ssh_keys: bool = True
    key_path: Optional[Path] = None
    backup_host: Optional[str] = None
    timeout: int = Field(default=30, ge=1, le=300)

    @validator("gateway_host")
    def validate_host(cls, v):
        import re
        # Allow hostname or IP
        if not re.match(r'^[a-zA-Z0-9\-_.]+$', v):
            raise ValueError("Invalid gateway host format")
        return v

class VectorStoreConfig(BaseModel):
    """Vector store configuration"""
    persist_directory: Path = Field(default=Path("data/vector_store"))
    embedding_model: str = "all-MiniLM-L6-v2"
    batch_size: int = Field(default=100, ge=1, le=1000)
    encryption_enabled: bool = False
    encryption_key_name: Optional[str] = None

class ResourceLimitsConfig(BaseModel):
    """Resource limits"""
    memory_mb: int = Field(default=2000, ge=512, le=16384)
    max_connections: int = Field(default=100, ge=1, le=10000)
    max_requests_per_minute: int = Field(default=1000, ge=1)

class SecurityConfig(BaseModel):
    """Security configuration"""
    secrets_backend: Literal["env", "aws", "vault"] = "env"
    enable_audit_log: bool = True
    audit_log_path: Path = Field(default=Path("logs/audit.log"))
    rbac_enabled: bool = False
    api_key_required: bool = False

class PluginConfig(BaseModel):
    """Plugin configuration"""
    enabled: List[str] = Field(default_factory=lambda: ["integral"])
    plugins_dir: Path = Field(default=Path("plugins"))
    auto_discover: bool = True

class ServerConfig(BaseModel):
    """Main server configuration"""
    name: str = "sre-mcp-server"
    version: str = "1.0.0"
    environment: Literal["development", "staging", "production"] = "development"

    # Components
    prometheus: PrometheusConfig
    ssh: Optional[SSHConfig] = None
    vector_store: VectorStoreConfig
    resource_limits: ResourceLimitsConfig
    security: SecurityConfig
    plugins: PluginConfig

    # Auto-ingestion
    enable_auto_ingestion: bool = True
    ingestion_interval_hours: int = Field(default=1, ge=1, le=24)

    class Config:
        extra = "forbid"  # Raise error on unknown fields
```

**Deliverable**: `core/config/models.py` (150 lines)

**Step 2.2: Create Config Loader**

Create `core/config/loader.py`:
```python
"""
Configuration loader with environment variable substitution
"""
import os
import yaml
from pathlib import Path
from typing import Dict, Any
from .models import ServerConfig
from ..utils.logger import get_logger

logger = get_logger(__name__)

class ConfigLoader:
    """Load and validate configuration"""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or self._find_config_file()

    def _find_config_file(self) -> Path:
        """Find config file (try multiple locations)"""
        candidates = [
            Path("config/production.yaml"),
            Path("config/staging.yaml"),
            Path("config/development.yaml"),
            Path("config/default.yaml"),
        ]

        # Check environment
        env = os.getenv("ENVIRONMENT", "development")
        env_config = Path(f"config/{env}.yaml")
        if env_config.exists():
            return env_config

        # Try candidates
        for candidate in candidates:
            if candidate.exists():
                logger.info(f"Using config: {candidate}")
                return candidate

        raise FileNotFoundError("No configuration file found")

    def load(self) -> ServerConfig:
        """
        Load and validate configuration

        Returns:
            Validated ServerConfig instance

        Raises:
            ValidationError if config invalid
        """
        logger.info(f"Loading configuration from: {self.config_path}")

        with open(self.config_path) as f:
            config_dict = yaml.safe_load(f)

        # Substitute environment variables
        config_dict = self._substitute_env_vars(config_dict)

        # Validate with Pydantic
        config = ServerConfig(**config_dict)

        logger.info(f"✅ Configuration loaded and validated")
        logger.info(f"  Environment: {config.environment}")
        logger.info(f"  Plugins: {config.plugins.enabled}")
        logger.info(f"  Security: audit={config.security.enable_audit_log}, rbac={config.security.rbac_enabled}")

        return config

    def _substitute_env_vars(self, config: Any) -> Any:
        """Recursively substitute ${VAR} with environment variables"""
        if isinstance(config, dict):
            return {k: self._substitute_env_vars(v) for k, v in config.items()}
        elif isinstance(config, list):
            return [self._substitute_env_vars(item) for item in config]
        elif isinstance(config, str):
            # Substitute ${VAR} or ${VAR:default}
            import re
            pattern = r'\$\{([^:}]+)(?::([^}]+))?\}'

            def replacer(match):
                var_name = match.group(1)
                default = match.group(2)
                return os.getenv(var_name, default or '')

            return re.sub(pattern, replacer, config)
        else:
            return config
```

**Deliverable**: `core/config/loader.py` (120 lines)

---

### Day 3-4: Extract Core Monitoring (8 hours)

**Step 3.1: Create Monitoring Base Class**

Create `core/monitoring/base.py`:
```python
"""
Base monitoring class for all service types
Company-specific monitors inherit from this
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
from enum import Enum

class HealthStatus(Enum):
    """Health status levels"""
    OK = "ok"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"

class MonitoringBase(ABC):
    """
    Base class for all monitoring modules

    Subclasses implement service-specific health checks
    """

    def __init__(self, prometheus_url: str, config: Dict = None):
        self.prometheus_url = prometheus_url
        self.config = config or {}
        self.thresholds = self._load_thresholds()

    @abstractmethod
    def get_health_queries(self, instance: str) -> Dict[str, str]:
        """
        Get PromQL queries for health metrics

        Args:
            instance: Service instance to query

        Returns:
            Dict mapping metric name → PromQL query
        """
        pass

    @abstractmethod
    def evaluate_health(self, metrics: Dict[str, float]) -> Dict[str, Any]:
        """
        Evaluate health based on metrics

        Args:
            metrics: Dict of metric name → value

        Returns:
            Dict with: status, issues, metrics, recommendations
        """
        pass

    def _load_thresholds(self) -> Dict[str, float]:
        """Load thresholds from config"""
        return self.config.get("thresholds", {})

    def check_health(self, instance: str) -> Dict[str, Any]:
        """
        Perform health check

        Args:
            instance: Service instance

        Returns:
            Health check result
        """
        from ..utils.prometheus import PrometheusClient

        # Get queries
        queries = self.get_health_queries(instance)

        # Execute queries
        prom_client = PrometheusClient(self.prometheus_url)
        metrics = {}

        for metric_name, query in queries.items():
            try:
                result = prom_client.query(query)
                if result:
                    metrics[metric_name] = float(result[0]['value'][1])
            except Exception as e:
                logger.warning(f"Failed to query {metric_name}: {e}")
                metrics[metric_name] = None

        # Evaluate health (plugin-specific)
        health = self.evaluate_health(metrics)

        return {
            "instance": instance,
            "timestamp": datetime.now().isoformat(),
            "status": health.get("status", HealthStatus.UNKNOWN.value),
            "metrics": metrics,
            "issues": health.get("issues", []),
            "recommendations": health.get("recommendations", [])
        }
```

**Deliverable**: `core/monitoring/base.py` (180 lines)

**Step 3.2: Create Generic Prometheus Client**

Create `core/utils/prometheus.py`:
```python
"""
Generic Prometheus client
Handles queries, connection management, error handling
"""
import requests
from typing import List, Dict, Optional
from ..utils.logger import get_logger

logger = get_logger(__name__)

class PrometheusClient:
    """
    Generic Prometheus client with connection pooling

    Supports:
    - Query execution with timeout
    - Connection reuse
    - Automatic retry
    - Proper cleanup
    """

    def __init__(self, base_url: str, timeout: int = 10):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({'Accept': 'application/json'})

    def query(self, promql: str) -> List[Dict]:
        """
        Execute PromQL query

        Args:
            promql: Prometheus query

        Returns:
            List of result dicts with metric and value
        """
        try:
            url = f"{self.base_url}/api/v1/query"
            response = self.session.get(
                url,
                params={'query': promql},
                timeout=self.timeout
            )
            response.raise_for_status()

            data = response.json()

            if data.get('status') != 'success':
                logger.error(f"Prometheus query failed: {data.get('error')}")
                return []

            return data.get('data', {}).get('result', [])

        except requests.Timeout:
            logger.error(f"Prometheus query timeout ({self.timeout}s): {promql[:100]}")
            return []
        except Exception as e:
            logger.error(f"Prometheus query error: {e}")
            return []

    def query_range(self, promql: str, start: str, end: str, step: str = "1m") -> List[Dict]:
        """Execute range query"""
        # ... implementation

    def close(self):
        """Close HTTP session"""
        if hasattr(self, 'session') and self.session:
            self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def __del__(self):
        self.close()
```

**Deliverable**: `core/utils/prometheus.py` (150 lines)

---

### Day 5: Testing Framework (4 hours)

**Step 5.1: Create Test Structure**
```bash
tests/
├── core/
│   ├── test_plugins.py        # Plugin loading tests
│   ├── test_config.py         # Config validation tests
│   ├── test_monitoring.py     # Monitoring base tests
│   └── test_security.py       # Security tests
├── plugins/
│   └── test_integral.py       # Integral plugin tests
└── integration/
    └── test_end_to_end.py     # Full system tests
```

**Step 5.2: Plugin Loading Tests**
```python
# tests/core/test_plugins.py

import pytest
from core.plugins.loader import PluginLoader
from core.plugins.base import SREPlugin

def test_plugin_discovery():
    """Test plugin discovery"""
    loader = PluginLoader("plugins")
    plugins = loader.discover_plugins()

    assert len(plugins) > 0
    assert "integral" in plugins

def test_plugin_loading():
    """Test loading a plugin"""
    loader = PluginLoader("plugins")
    plugin = loader.load_plugin("integral")

    assert isinstance(plugin, SREPlugin)
    assert plugin.metadata["name"] == "integral"
    assert len(plugin.get_tools()) > 0

def test_all_plugins_load():
    """Test loading all plugins"""
    loader = PluginLoader("plugins")
    plugins = loader.load_all_plugins()

    assert len(plugins) > 0
    tools = loader.get_all_tools()
    assert len(tools) >= 33  # Integral has 33 tools

def test_plugin_cleanup():
    """Test plugin cleanup"""
    loader = PluginLoader("plugins")
    loader.load_all_plugins()
    loader.cleanup_all()

    assert len(loader.loaded_plugins) == 0
```

**Deliverable**: Test suite for core functionality

---

## Phase 2: Integral Plugin Migration (Week 2, 12-16 hours)

### Step 6: Create Integral Plugin (8 hours)

**Step 6.1: Plugin Structure**
```bash
plugins/integral/
├── __init__.py                # IntegralPlugin class
├── plugin.yaml                # Metadata
├── config.yaml                # Integral configuration
├── hostname_parser.py         # From infrastructure.py
├── alert_patterns.py          # From alert_context.py
├── monitoring_config.py       # Thresholds from monitors
├── tools/
│   ├── __init__.py
│   ├── infrastructure.py     # 5 tools
│   ├── alerts.py             # 4 tools
│   ├── vector_store.py       # 10 tools
│   ├── ssh.py                # 4 tools
│   ├── prometheus.py         # 2 tools
│   ├── ops_intelligence.py   # 2 tools
│   ├── scripts.py            # 2 tools
│   ├── knowledge.py          # 3 tools
│   └── ingestion.py          # 1 tool
└── data/
    ├── alerts_context.yaml    # Copied from integral_sre/data/
    └── server_inventory/      # CSV files
```

**Step 6.2: Implement Plugin**

Create `plugins/integral/__init__.py`:
```python
"""
Integral FX Trading Infrastructure Plugin

Provides 33 MCP tools for monitoring Integral's FX trading platform
across 6 datacenters (1,545 servers)
"""
from typing import List, Dict, Any
from pathlib import Path
import yaml

from core.plugins.base import SREPlugin
from mcp.types import Tool

from .hostname_parser import IntegralHostnameParser
from .alert_patterns import IntegralAlertPatterns
from .monitoring_config import IntegralMonitoringConfig
from .tools import (
    get_infrastructure_tools,
    get_alert_tools,
    get_vector_store_tools,
    get_ssh_tools,
    get_prometheus_tools,
    get_ops_intelligence_tools,
    get_script_tools,
    get_knowledge_tools,
    get_ingestion_tools,
)

class IntegralPlugin(SREPlugin):
    """Integral-specific SRE plugin"""

    def __init__(self):
        self.hostname_parser = IntegralHostnameParser()
        self.alert_patterns = IntegralAlertPatterns()
        self.monitoring_config = IntegralMonitoringConfig()
        self.config = {}
        self._tools = None

    @property
    def metadata(self) -> Dict[str, Any]:
        return {
            "name": "integral",
            "version": "1.0.0",
            "author": "Integral SRE Team",
            "description": "Integral FX trading infrastructure monitoring",
            "tools_count": 33,
            "infrastructure": "1,545 servers across 6 datacenters",
            "regions": ["NY", "LDN", "TYO", "SG", "UAT", "DR"]
        }

    def get_tools(self) -> List[Tool]:
        """Get all 33 Integral MCP tools"""
        if self._tools is None:
            self._tools = self._build_tools()
        return self._tools

    def _build_tools(self) -> List[Tool]:
        """Build all tools"""
        tools = []

        # Infrastructure monitoring (5 tools)
        tools.extend(get_infrastructure_tools(self.config))

        # Alert intelligence (4 tools)
        tools.extend(get_alert_tools(self.config, self.alert_patterns))

        # Vector store (10 tools)
        tools.extend(get_vector_store_tools(self.config))

        # SSH operations (4 tools)
        tools.extend(get_ssh_tools(self.config))

        # Prometheus (2 tools)
        tools.extend(get_prometheus_tools(self.config))

        # Ops intelligence (2 tools)
        tools.extend(get_ops_intelligence_tools(self.config))

        # Scripts (2 tools)
        tools.extend(get_script_tools(self.config))

        # Knowledge (3 tools)
        tools.extend(get_knowledge_tools(self.config))

        # Auto-ingestion (1 tool)
        tools.extend(get_ingestion_tools(self.config))

        return tools

    def parse_hostname(self, hostname: str) -> Dict[str, Any]:
        """Parse Integral hostname (ppfxidb1, spfxiclob5, etc.)"""
        return self.hostname_parser.parse(hostname)

    def get_alert_patterns(self) -> Dict[str, Any]:
        """Get Integral alert patterns"""
        return self.alert_patterns.get_patterns()

    def get_monitoring_thresholds(self) -> Dict[str, float]:
        """Get Integral monitoring thresholds"""
        return self.monitoring_config.get_thresholds()

    def initialize(self, config: Dict) -> None:
        """Initialize Integral plugin"""
        self.config = config

        # Load alerts context
        data_dir = Path(__file__).parent / "data"
        alerts_file = data_dir / "alerts_context.yaml"
        if alerts_file.exists():
            with open(alerts_file) as f:
                self.alert_patterns.load_from_file(alerts_file)

        logger.info("✅ Integral plugin initialized")

    def cleanup(self) -> None:
        """Cleanup Integral plugin resources"""
        self._tools = None
        logger.info("Integral plugin cleaned up")

    def get_vector_collections(self) -> List[str]:
        """Integral vector store collections"""
        return [
            "confluence_docs",
            "server_inventory",
            "slack_messages",
            "ops_channel_messages",
            "monitoring_urls",
            "alert_history"
        ]

    def get_prometheus_regions(self) -> Dict[str, str]:
        """Integral Prometheus regional URLs"""
        return {
            "NY": "http://data1.integral.com",
            "LDN": "http://data4.integral.com",
            "TYO": "http://data3.integral.com",
            "SG": "http://prometheus.sg.integral.com",
            "UAT": "http://data2.integral.com"
        }

    def get_ssh_config(self) -> Dict[str, Any]:
        """Integral SSH multi-hop configuration"""
        return {
            "gateway_host": "GATEWAY_HOST",
            "gateway_port": 2222,
            "gateway_user": "aguileras",
            "backup_host": "backup",
            "use_ssh_keys": False,  # Currently password-based
        }
```

**Deliverable**: `plugins/integral/__init__.py` (200 lines)

---

### Step 7: Move Company-Specific Code (4 hours)

**7.1 Extract Hostname Parser**

Create `plugins/integral/hostname_parser.py`:
```python
"""
Integral hostname parsing logic
Moved from integral_sre/infrastructure.py
"""
# Copy entire HostnameParser class from infrastructure.py
# Keep all Integral-specific logic (pp, sp, fxi, adp, clob, etc.)
```

**7.2 Extract Alert Patterns**

Create `plugins/integral/alert_patterns.py`:
```python
"""
Integral alert patterns and error codes
Moved from integral_sre/alert_context.py
"""
# Copy alert pattern logic
# Load from plugins/integral/data/alerts_context.yaml
```

**7.3 Extract Monitoring Config**

Create `plugins/integral/monitoring_config.py`:
```python
"""
Integral monitoring thresholds
Extracted from *_monitoring.py files
"""

class IntegralMonitoringConfig:
    """Integral-specific monitoring thresholds"""

    def get_thresholds(self) -> Dict[str, float]:
        """Get all monitoring thresholds"""
        return {
            # Database
            "db_cpu_warning": 60,
            "db_cpu_critical": 80,
            "db_memory_warning": 80,
            "db_memory_critical": 90,
            "db_replication_lag_warning": 5,     # seconds (local)
            "db_replication_lag_critical": 90,   # seconds (cross-region)

            # Application (JBoss)
            "jvm_heap_warning": 80,
            "jvm_heap_critical": 90,
            "full_gc_warning": 1,                # per hour
            "full_gc_critical": 5,

            # CLOB
            "clob_disk_iops_warning": 2,         # ms await (NVMe SSD)
            "clob_disk_iops_critical": 5,

            # HAProxy
            "haproxy_session_warning": 80,       # % utilization
            "haproxy_session_critical": 95,

            # Generic
            "cpu_warning": 75,
            "cpu_critical": 85,
            "memory_warning": 80,
            "memory_critical": 90,
            "disk_warning": 75,
            "disk_critical": 85,
        }
```

**Deliverable**: Integral plugin with all company-specific logic

---

## Phase 3: Security Hardening (Week 2-3, 8-12 hours)

### Step 8: Implement Security Layer (8 hours)

**8.1 Secrets Management** (2 hours)
- Implement `core/security/secrets.py` (AWS, Vault, local)
- Remove hardcoded credentials from .env.example
- Update SSH helper to use secrets manager
- Test with AWS Secrets Manager

**8.2 Input Validation** (2 hours)
- Implement `core/security/validators.py`
- Add validation to all tool handlers
- Test with malicious inputs

**8.3 RBAC** (2 hours)
- Implement `core/security/rbac.py`
- Add permission checks to tools
- Create default roles

**8.4 Audit Logging** (2 hours)
- Implement `core/security/audit.py`
- Log all tool calls
- Add audit log viewer

---

## Phase 4: Template & Examples (Week 3, 6-8 hours)

### Step 9: Create Plugin Template (4 hours)

Create complete template in `plugins/template/` with:
- README.md (how to customize)
- All boilerplate files
- Example custom tool
- Configuration examples

### Step 10: Setup Wizard (2 hours)

Implement `cli/setup_plugin.py`:
- Interactive plugin creation
- Copy template and customize
- Generate config files
- Add to enabled plugins

---

## Migration Guide for Existing Installation

### Backward Compatibility

**Option 1: Keep Current Structure Working**
```bash
# Old way (still works during migration)
ENABLED_PLUGINS=integral poetry run integral-sre-server

# New way (after refactor)
poetry run sre-mcp-server --config config/integral.yaml
```

**Option 2: Symlink Migration**
```bash
# Create symlinks for backward compat
ln -s core/mcp_server.py integral_sre/mcp_server.py
ln -s plugins/integral/tools/ integral_sre/tools/
```

### Migration Checklist
- [ ] Create refactor branch
- [ ] Implement core framework (Phase 1)
- [ ] Migrate Integral to plugin (Phase 2)
- [ ] Test all 33 tools work
- [ ] Implement security (Phase 3)
- [ ] Create template (Phase 4)
- [ ] Update documentation
- [ ] Merge to main

---

## Success Metrics

### Technical Metrics
- [ ] Zero company-specific code in core/
- [ ] All 33 tools work via Integral plugin
- [ ] New plugin can be created in <4 hours
- [ ] Test coverage >80%
- [ ] No memory/CPU leaks
- [ ] Security audit passing

### Business Metrics
- [ ] Time to deploy to new company: <1 day
- [ ] Plugin creation time: <4 hours
- [ ] Documentation completeness: 100%
- [ ] SaaS-ready (multi-tenant)
- [ ] Commercial-grade quality

---

**Next**: Review plan, then begin Phase 1 implementation
