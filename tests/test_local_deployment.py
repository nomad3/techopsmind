import asyncio
import os
import logging
from backend.api.mcp_service import MCPService
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_local_deployment():
    print("\n🚀 Starting Local Deployment Verification...")

    # Load environment variables
    load_dotenv()

    # 1. Initialize MCP Service
    print("\n1️⃣  Initializing MCP Service...")
    service = MCPService()
    await service.load_plugins()

    # Verify plugins loaded
    loaded_plugins = service.plugins.keys()
    print(f"   ✅ Loaded plugins: {list(loaded_plugins)}")

    if "integral" not in loaded_plugins or "datalake" not in loaded_plugins:
        print("   ❌ Error: Missing required plugins!")
        return

    # 2. Test Legacy Tool (Integral)
    print("\n2️⃣  Testing Legacy Tool (check_server_health)...")
    try:
        # We use a mock server name that might not exist, but the tool should run
        result = await service.call_tool("check_server_health", {
            "server": "ppfxidb1",
            "server_type": "database"
        })
        print(f"   ✅ Legacy Tool Result (truncated): {result[:100]}...")
    except Exception as e:
        print(f"   ❌ Legacy Tool Failed: {e}")

    # 3. Test Datalake Plugin Tool
    print("\n3️⃣  Testing Datalake Plugin (ingest_datalake_bronze)...")
    try:
        result = await service.call_tool("ingest_datalake_bronze", {
            "source": "test_verification",
            "data": {"status": "verified", "timestamp": "2025-12-01T12:00:00Z"}
        })
        print(f"   ✅ Datalake Tool Result: {result}")
    except Exception as e:
        print(f"   ❌ Datalake Tool Failed: {e}")

    # 4. Test Slack Ingestion (Both Channels)
    print("\n4️⃣  Testing Slack Ingestion (run_hourly_ingestion)...")
    print("   ℹ️  This will attempt to fetch from Slack. Ensure SLACK_BOT_TOKEN is set.")
    try:
        # force=True to ensure it runs even if recently run
        result = await service.call_tool("run_hourly_ingestion", {"force": True})
        print(f"   ✅ Ingestion Result: {result}")
    except Exception as e:
        print(f"   ❌ Ingestion Failed: {e}")

    print("\n✨ Verification Complete!")

if __name__ == "__main__":
    asyncio.run(test_local_deployment())
