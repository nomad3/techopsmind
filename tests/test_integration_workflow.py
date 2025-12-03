import asyncio
import os
from core.plugins.loader import PluginLoader
from mcp.types import Tool

async def test_integration_workflow():
    print("Testing Integration Workflow (Integral + Datalake)...")

    # 1. Initialize Plugin Loader
    loader = PluginLoader('plugins')

    # 2. Load Plugins
    try:
        integral_plugin = loader.load_plugin('integral')
        datalake_plugin = loader.load_plugin('datalake')
        print(f"✅ Loaded plugins: {integral_plugin.metadata['name']}, {datalake_plugin.metadata['name']}")
    except Exception as e:
        print(f"❌ Failed to load plugins: {e}")
        return

    # 3. Initialize Plugins
    integral_plugin.initialize({})
    datalake_plugin.initialize({
        "databricks_host": "test-host",
        "databricks_token": "test-token",
        "databricks_http_path": "test-path"
    })
    print("✅ Plugins initialized")

    # 4. Verify Tool Availability
    integral_tools = integral_plugin.get_tools()
    datalake_tools = datalake_plugin.get_tools()
    print(f"✅ Integral Tools: {len(integral_tools)}")
    print(f"✅ Datalake Tools: {len(datalake_tools)}")

    # 5. Simulate Workflow: Get Data from Integral -> Ingest to Datalake
    print("\nSimulating Workflow:")

    # Step A: Get "Server Health" (Mocked result as we can't run actual tool without env)
    # In a real scenario, we would call: result = await integral_plugin.execute_tool("check_server_health", {"server": "ppfxidb1"})
    # But IntegralPlugin doesn't implement execute_tool yet, it relies on mcp_server.
    # For this test, we'll simulate the data that check_server_health would return.

    server_health_data = {
        "server": "ppfxidb1",
        "cpu_usage": 45.0,
        "memory_usage": 60.0,
        "disk_usage": 75.0,
        "status": "OK"
    }
    print(f"  1. Retrieved server health for {server_health_data['server']}")

    # Step B: Ingest into Datalake Bronze
    ingest_args = {
        "source": "integral_monitoring",
        "data": server_health_data
    }

    # Datalake plugin implements execute_tool
    ingest_result = await datalake_plugin.execute_tool("ingest_datalake_bronze", ingest_args)
    print(f"  2. Ingested to Bronze: {ingest_result[0].text}")

    # Step C: Process to Silver
    process_result = await datalake_plugin.execute_tool("process_datalake_silver", {})
    print(f"  3. Processed to Silver: {process_result[0].text}")

    # Step D: Query Gold Metrics
    query_result = await datalake_plugin.execute_tool("query_datalake_metrics", {"layer": "gold"})
    print(f"  4. Queried Gold Metrics: {query_result[0].text}")

    print("\n✅ Integration Workflow Successful")

if __name__ == "__main__":
    asyncio.run(test_integration_workflow())
