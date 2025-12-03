"""
Plugin loader and registry
Discovers, loads, and manages SRE plugins
"""
from pathlib import Path
from typing import List, Dict, Optional
import importlib.util
import yaml
import logging
from mcp.types import Tool
from .base import SREPlugin

logger = logging.getLogger("opsmind.plugins")


class PluginLoader:
    """
    Load and manage SRE plugins

    Plugins are discovered in the plugins/ directory.
    Each plugin must have:
    - plugin.yaml (metadata)
    - __init__.py (with Plugin class)

    Usage:
        loader = PluginLoader("plugins")
        plugins = loader.load_all_plugins(["integral", "acme"])
        tools = loader.get_all_tools()
    """

    def __init__(self, plugins_dir: str = "plugins"):
        """
        Initialize plugin loader

        Args:
            plugins_dir: Path to plugins directory (default: "plugins")
        """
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
            List of plugin names found in plugins/ directory

        A valid plugin has a plugin.yaml file.
        """
        plugins = []

        if not self.plugins_dir.exists():
            logger.warning(f"Plugins directory not found: {self.plugins_dir}")
            return plugins

        for plugin_dir in self.plugins_dir.iterdir():
            if not plugin_dir.is_dir():
                continue

            # Skip special directories
            if plugin_dir.name in ['template', 'examples', '__pycache__', '.git']:
                continue

            # Must have plugin.yaml
            if (plugin_dir / "plugin.yaml").exists():
                plugins.append(plugin_dir.name)
                logger.debug(f"Discovered plugin: {plugin_dir.name}")

        logger.info(f"Discovered {len(plugins)} plugins: {plugins}")
        return plugins

    def load_plugin(self, plugin_name: str) -> SREPlugin:
        """
        Load a specific plugin by name

        Args:
            plugin_name: Name of plugin to load (must match directory name)

        Returns:
            Loaded plugin instance

        Raises:
            ValueError: If plugin not found or invalid
            ImportError: If plugin module fails to load
        """
        plugin_dir = self.plugins_dir / plugin_name

        if not plugin_dir.exists():
            raise ValueError(f"Plugin directory not found: {plugin_dir}")

        # Load metadata from plugin.yaml
        metadata_file = plugin_dir / "plugin.yaml"
        if not metadata_file.exists():
            raise ValueError(f"plugin.yaml not found in {plugin_dir}")

        with open(metadata_file) as f:
            metadata = yaml.safe_load(f)

        logger.info(f"Loading plugin: {plugin_name} v{metadata.get('version', 'unknown')}")

        # Load plugin module (__init__.py)
        plugin_file = plugin_dir / "__init__.py"
        if not plugin_file.exists():
            raise ValueError(f"__init__.py not found in {plugin_dir}")

        # Import the plugin module
        spec = importlib.util.spec_from_file_location(f"plugins.{plugin_name}", plugin_file)
        if spec is None or spec.loader is None:
            raise ImportError(f"Failed to load plugin spec for {plugin_name}")

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Get the plugin class (specified in plugin.yaml or default to "Plugin")
        class_name = metadata.get("class_name", "Plugin")
        if not hasattr(module, class_name):
            raise ValueError(f"Plugin class '{class_name}' not found in {plugin_name}/__init__.py")

        plugin_class = getattr(module, class_name)
        plugin_instance = plugin_class()

        # Validate it's actually an SREPlugin
        if not isinstance(plugin_instance, SREPlugin):
            raise TypeError(f"Plugin class must inherit from SREPlugin")

        # Load plugin-specific configuration
        config_file = plugin_dir / "config.yaml"
        if config_file.exists():
            with open(config_file) as f:
                config = yaml.safe_load(f) or {}

            # Validate config
            try:
                if not plugin_instance.validate_config(config):
                    raise ValueError(f"Invalid configuration for plugin {plugin_name}")
            except Exception as e:
                logger.error(f"Config validation failed for {plugin_name}: {e}")
                raise

            # Initialize plugin with config
            plugin_instance.initialize(config)
        else:
            logger.warning(f"No config.yaml found for {plugin_name}, using defaults")
            plugin_instance.initialize({})

        # Store loaded plugin
        self.loaded_plugins[plugin_name] = plugin_instance

        # Log success (don't call get_tools() yet to avoid circular imports)
        tools_count = plugin_instance.metadata.get('tools_count', '?')
        logger.info(f"✅ Loaded plugin: {plugin_name} ({tools_count} tools)")

        return plugin_instance

    def load_all_plugins(self, enabled_plugins: Optional[List[str]] = None) -> Dict[str, SREPlugin]:
        """
        Load all enabled plugins

        Args:
            enabled_plugins: List of plugin names to load
                            If None, discover and load all available plugins

        Returns:
            Dict mapping plugin name → plugin instance

        Example:
            plugins = loader.load_all_plugins(["integral", "acme"])
            # Returns: {"integral": IntegralPlugin(), "acme": AcmePlugin()}
        """
        if enabled_plugins is None:
            enabled_plugins = self.discover_plugins()

        if not enabled_plugins:
            logger.warning("No plugins enabled!")
            return {}

        loaded_count = 0
        failed_count = 0

        for plugin_name in enabled_plugins:
            try:
                self.load_plugin(plugin_name)
                loaded_count += 1
            except Exception as e:
                logger.error(f"Failed to load plugin '{plugin_name}': {e}")
                failed_count += 1

        logger.info(f"Plugin loading complete: {loaded_count} loaded, {failed_count} failed")

        if loaded_count == 0:
            raise RuntimeError("No plugins loaded successfully! Server cannot start without plugins.")

        return self.loaded_plugins

    def get_plugin(self, plugin_name: str) -> Optional[SREPlugin]:
        """
        Get a loaded plugin by name

        Args:
            plugin_name: Name of plugin

        Returns:
            Plugin instance or None if not loaded
        """
        return self.loaded_plugins.get(plugin_name)

    def get_all_tools(self) -> List[Tool]:
        """
        Get all MCP tools from all loaded plugins

        Returns:
            List of all tools from all plugins

        Tools from all plugins are merged into a single list.
        If multiple plugins provide tools with the same name, last wins.
        """
        tools = []
        for plugin_name, plugin in self.loaded_plugins.items():
            plugin_tools = plugin.get_tools()
            logger.debug(f"Plugin '{plugin_name}': {len(plugin_tools)} tools")
            tools.extend(plugin_tools)

        logger.info(f"Total tools from {len(self.loaded_plugins)} plugins: {len(tools)}")
        return tools

    def cleanup_all(self):
        """
        Cleanup all loaded plugins

        Calls cleanup() on each plugin and clears the registry.
        Use this on server shutdown.
        """
        for plugin_name, plugin in self.loaded_plugins.items():
            try:
                plugin.cleanup()
                logger.info(f"Cleaned up plugin: {plugin_name}")
            except Exception as e:
                logger.error(f"Error cleaning up plugin {plugin_name}: {e}")

        self.loaded_plugins.clear()
        logger.info("All plugins cleaned up")
