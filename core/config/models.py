"""
Configuration models with Pydantic validation
Provides type-safe configuration for OpsMind server
"""
from pydantic import BaseModel, Field, validator
from typing import List, Dict, Optional, Literal, Any
from pathlib import Path
import os
import yaml
import re
import logging

logger = logging.getLogger("opsmind.config")


class PrometheusConfig(BaseModel):
    """Prometheus configuration"""
    url: str = Field(..., description="Primary Prometheus URL")
    timeout: int = Field(default=10, ge=1, le=120, description="Query timeout in seconds")
    regions: Dict[str, str] = Field(default_factory=dict, description="Regional Prometheus URLs")

    @validator("url")
    def validate_url(cls, v):
        if not v.startswith(("http://", "https://")):
            raise ValueError("Prometheus URL must start with http:// or https://")
        return v


class SSHConfig(BaseModel):
    """SSH multi-hop configuration"""
    gateway_host: str = Field(..., description="SSH gateway hostname or IP")
    gateway_port: int = Field(default=22, ge=1, le=65535)
    gateway_user: str = Field(..., description="SSH username for gateway")
    use_ssh_keys: bool = Field(default=True, description="Use SSH keys (recommended)")
    key_path: Optional[Path] = Field(default=None, description="Path to SSH private key")
    backup_host: Optional[str] = Field(default=None, description="Intermediate jump host")
    timeout: int = Field(default=30, ge=1, le=300, description="SSH timeout in seconds")

    @validator("gateway_host")
    def validate_host(cls, v):
        import re
        # Allow hostname or IP
        if not re.match(r'^[a-zA-Z0-9\-_.]+$', v):
            raise ValueError("Invalid gateway host format (only alphanumeric, dash, dot, underscore)")
        return v


class VectorStoreConfig(BaseModel):
    """Vector store (ChromaDB) configuration"""
    persist_directory: Path = Field(
        default=Path("opsmind/data/knowledge_base"),
        description="Vector store persistence directory"
    )
    embedding_model: str = Field(
        default="all-MiniLM-L6-v2",
        description="Sentence transformer model for embeddings"
    )
    batch_size: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Batch size for embedding generation"
    )


class ResourceLimitsConfig(BaseModel):
    """Resource limits and thresholds"""
    memory_mb: int = Field(
        default=2000,
        ge=512,
        le=16384,
        description="Memory threshold in MB (triggers GC)"
    )
    max_connections: int = Field(default=100, ge=1, le=10000)
    max_requests_per_minute: int = Field(default=1000, ge=1)


class SecurityConfig(BaseModel):
    """Security configuration"""
    enable_api_key_auth: bool = Field(
        default=False,
        description="Require API key for tool access"
    )
    api_keys: List[str] = Field(
        default_factory=list,
        description="Valid API keys (load from env for production)"
    )
    enable_audit_log: bool = Field(default=True, description="Enable audit logging")
    audit_log_path: Path = Field(default=Path("logs/audit.log"))


class PluginConfig(BaseModel):
    """Plugin system configuration"""
    enabled: List[str] = Field(
        ...,
        min_items=1,
        description="List of enabled plugin names (at least one required)"
    )
    plugins_dir: Path = Field(default=Path("plugins"))
    auto_discover: bool = Field(
        default=False,
        description="Auto-discover plugins (if False, only load enabled list)"
    )


class AutoIngestionConfig(BaseModel):
    """Auto-ingestion configuration"""
    enabled: bool = Field(default=True, description="Enable hourly auto-ingestion")
    interval_hours: int = Field(default=1, ge=1, le=24, description="Ingestion interval")
    slack_lookback_hours: int = Field(default=2, ge=1, le=168)
    confluence_daily: bool = Field(default=True, description="Sync Confluence daily")


class ServerConfig(BaseModel):
    """Main OpsMind server configuration"""
    name: str = Field(default="opsmind-server", description="Server name")
    version: str = Field(default="1.0.0", description="Server version")
    environment: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Deployment environment"
    )

    # Component configurations
    prometheus: PrometheusConfig
    ssh: Optional[SSHConfig] = None
    vector_store: VectorStoreConfig = Field(default_factory=VectorStoreConfig)
    resource_limits: ResourceLimitsConfig = Field(default_factory=ResourceLimitsConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)
    plugins: PluginConfig
    auto_ingestion: AutoIngestionConfig = Field(default_factory=AutoIngestionConfig)

    class Config:
        extra = "forbid"  # Raise error on unknown config fields


class ConfigLoader:
    """
    Load and validate configuration from YAML files
    Supports environment variable substitution
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize config loader

        Args:
            config_path: Path to config file (if None, auto-discover)
        """
        self.config_path = config_path or self._find_config_file()

    def _find_config_file(self) -> Path:
        """
        Find config file by checking multiple locations

        Priority:
        1. config/{ENVIRONMENT}.yaml (from env var)
        2. config/production.yaml
        3. config/development.yaml
        4. config/default.yaml

        Returns:
            Path to config file

        Raises:
            FileNotFoundError: If no config file found
        """
        import os

        # Check environment-specific config
        env = os.getenv("ENVIRONMENT", "development")
        env_config = Path(f"config/{env}.yaml")
        if env_config.exists():
            logger.info(f"Using environment config: {env_config}")
            return env_config

        # Try standard locations
        candidates = [
            Path("config/production.yaml"),
            Path("config/development.yaml"),
            Path("config/default.yaml"),
        ]

        for candidate in candidates:
            if candidate.exists():
                logger.info(f"Using config: {candidate}")
                return candidate

        raise FileNotFoundError(
            "No configuration file found. Create config/default.yaml or set ENVIRONMENT variable."
        )

    def load(self) -> ServerConfig:
        """
        Load and validate configuration

        Returns:
            Validated ServerConfig instance

        Raises:
            ValidationError: If configuration is invalid
            FileNotFoundError: If config file not found
        """
        logger.info(f"Loading configuration from: {self.config_path}")

        with open(self.config_path) as f:
            config_dict = yaml.safe_load(f)

        if not config_dict:
            raise ValueError(f"Config file is empty: {self.config_path}")

        # Substitute environment variables
        config_dict = self._substitute_env_vars(config_dict)

        # Validate with Pydantic
        try:
            config = ServerConfig(**config_dict)
        except Exception as e:
            logger.error(f"Configuration validation failed: {e}")
            raise

        logger.info(f"✅ Configuration loaded and validated")
        logger.info(f"  Environment: {config.environment}")
        logger.info(f"  Plugins: {config.plugins.enabled}")
        logger.info(f"  Security: API auth={config.security.enable_api_key_auth}, Audit={config.security.enable_audit_log}")

        return config

    def _substitute_env_vars(self, config: Any) -> Any:
        """
        Recursively substitute ${VAR} or ${VAR:default} with environment variables

        Args:
            config: Configuration value (dict, list, str, or primitive)

        Returns:
            Configuration with environment variables substituted

        Example:
            "${PROMETHEUS_URL}" → "http://prometheus.example.com"
            "${API_KEY:default_key}" → "default_key" (if API_KEY not set)
        """
        import os
        import re

        if isinstance(config, dict):
            return {k: self._substitute_env_vars(v) for k, v in config.items()}
        elif isinstance(config, list):
            return [self._substitute_env_vars(item) for item in config]
        elif isinstance(config, str):
            # Substitute ${VAR} or ${VAR:default}
            pattern = r'\$\{([^:}]+)(?::([^}]+))?\}'

            def replacer(match):
                var_name = match.group(1)
                default = match.group(2)
                value = os.getenv(var_name)

                if value is None and default is None:
                    logger.warning(f"Environment variable ${{{var_name}}} not set and no default provided")
                    return ""

                return value if value is not None else default

            return re.sub(pattern, replacer, config)
        else:
            return config
