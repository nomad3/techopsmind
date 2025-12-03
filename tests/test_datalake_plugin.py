import asyncio
import os
from core.plugins.loader import PluginLoader
from plugins.datalake import DatalakePlugin

async def test_datalake_plugin():
    print("Testing Datalake Plugin...")

    # 1. Test Loading
    loader = PluginLoader('plugins')
    # We need to ensure the plugin is discoverable.
    # Since I created it in plugins/datalake, it should be.

    try:
        plugin = loader.load_plugin('datalake')
        print(f"✅ Plugin loaded: {plugin.metadata['name']}")
    except Exception as e:
        print(f"❌ Failed to load plugin: {e}")
        return

    # 2. Test Initialization
    config = {
        "databricks_host": "test-host",
        "databricks_token": "test-token",
        "databricks_http_path": "test-path"
    }
    plugin.initialize(config)
    print("✅ Plugin initialized")

    # 3. Test Tools Retrieval
    tools = plugin.get_tools()
    print(f"✅ Retrieved {len(tools)} tools")
    for tool in tools:
        print(f"  - {tool.name}")

    # 4. Test Tool Execution (Mocked)
    # We expect the DatalakeClient to be in 'mock' mode or we can mock it.
    # In my implementation, DatalakeClient returns mock data if not connected,
    # but I passed credentials so it might try to connect.
    # Actually, my DatalakeClient.connect() just sets self.connected = True if creds are present.
    # And execute_query returns mock data.

    print("\nTesting Tool Execution:")

    # Test ingest_datalake_bronze
    result = await plugin.execute_tool("ingest_datalake_bronze", {
        "source": "test_script",
        "data": {"foo": "bar"}
    })
    print(f"  ingest_datalake_bronze: {result[0].text}")

    # Test process_datalake_silver
    result = await plugin.execute_tool("process_datalake_silver", {})
    print(f"  process_datalake_silver: {result[0].text}")

    # Test query_datalake_metrics
    result = await plugin.execute_tool("query_datalake_metrics", {"layer": "gold"})
    print(f"  query_datalake_metrics: {result[0].text}")

if __name__ == "__main__":
    asyncio.run(test_datalake_plugin())
