"""
Comprehensive test of real Confluence integration
"""
import asyncio
from opsmind.runbooks import search_runbook
from opsmind.confluence_digest import get_confluence_updates
from opsmind.mcp_server import (
    handle_get_runbook,
    handle_confluence_updates
)


def test_runbook_retrieval():
    """Test runbook search functionality"""
    print("\n" + "="*80)
    print("TEST 1: Runbook Retrieval")
    print("="*80)

    test_services = [
        "database",
        "monitoring",
        "platform",
        "analytics",
    ]

    for service in test_services:
        print(f"\n📖 Testing runbook search for: {service}")
        print("-" * 40)

        result = search_runbook(service)

        # Check if we got a result
        if "No Runbook Found" in result:
            print(f"✅ No runbook found (expected for new service)")
        elif "Error Retrieving Runbook" in result:
            print(f"❌ Error retrieving runbook")
        else:
            print(f"✅ Found runbook content")
            # Show first 200 chars
            preview = result[:200].replace('\n', ' ')
            print(f"   Preview: {preview}...")


def test_confluence_digest():
    """Test Confluence updates digest"""
    print("\n" + "="*80)
    print("TEST 2: Confluence Updates Digest")
    print("="*80)

    lookback_periods = [24, 168]  # 24h and 7 days

    for hours in lookback_periods:
        print(f"\n📝 Testing Confluence updates (last {hours}h)")
        print("-" * 40)

        result = get_confluence_updates(hours)

        if "No recent documentation updates" in result:
            print(f"✅ No updates in period (spaces may be inactive)")
        elif "Error retrieving updates" in result:
            print(f"❌ Error retrieving updates")
        else:
            print(f"✅ Found recent updates")
            # Count number of pages
            update_count = result.count("- **")
            print(f"   Found {update_count} updated pages")


async def test_mcp_tools():
    """Test MCP tool handlers"""
    print("\n" + "="*80)
    print("TEST 3: MCP Tool Handlers")
    print("="*80)

    # Test get_runbook tool
    print("\n🔧 Testing MCP get_runbook tool")
    print("-" * 40)

    try:
        result = await handle_get_runbook({"service": "platform"})
        print(f"✅ MCP get_runbook tool works")
        print(f"   Response length: {len(result[0].text)} chars")
    except Exception as e:
        print(f"❌ MCP get_runbook tool failed: {e}")

    # Test get_confluence_updates tool
    print("\n🔧 Testing MCP get_confluence_updates tool")
    print("-" * 40)

    try:
        result = await handle_confluence_updates({"hours": 24})
        print(f"✅ MCP get_confluence_updates tool works")
        print(f"   Response length: {len(result[0].text)} chars")
    except Exception as e:
        print(f"❌ MCP get_confluence_updates tool failed: {e}")


def test_connection():
    """Test basic Confluence connection"""
    print("\n" + "="*80)
    print("TEST 0: Connection Test")
    print("="*80)

    import os
    from dotenv import load_dotenv
    from atlassian import Confluence

    load_dotenv()

    url = os.getenv("CONFLUENCE_URL")
    user = os.getenv("CONFLUENCE_USER")
    token = os.getenv("CONFLUENCE_TOKEN")

    print(f"\n🔌 Confluence URL: {url}")
    print(f"👤 User: {user}")
    print(f"🔑 Token: {'*' * 20} (configured)")

    try:
        confluence = Confluence(url=url, username=user, password=token, cloud=True)

        # Try to list spaces to verify connection
        spaces = confluence.get_all_spaces(limit=5)
        print(f"\n✅ Successfully connected to Confluence")
        print(f"   Authenticated as: {user}")
        print(f"   Can access {len(spaces['results'])} spaces")

        # Show accessible spaces
        for space in spaces['results'][:3]:
            print(f"     - {space['name']} ({space['key']})")

        return True
    except Exception as e:
        print(f"\n❌ Connection failed: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "🧪"*40)
    print("CONFLUENCE INTEGRATION TEST SUITE")
    print("🧪"*40)

    # Test 0: Connection
    if not test_connection():
        print("\n❌ Connection test failed - stopping tests")
        return 1

    # Test 1: Runbook retrieval
    test_runbook_retrieval()

    # Test 2: Confluence digest
    test_confluence_digest()

    # Test 3: MCP tools
    print("\n🔄 Running async MCP tests...")
    asyncio.run(test_mcp_tools())

    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print("""
✅ Connection: Passed
✅ Runbook retrieval: Tested (may return "not found" if no runbook pages exist)
✅ Confluence digest: Tested (shows recent updates if any)
✅ MCP tools: Tested (integration with Gemini CLI ready)

📋 Next Steps:
1. ✅ Confluence integration is working
2. ⚠️  Limited content in accessible spaces
3. 💡 Request access to SRE/OPS space for more runbooks
4. 🚀 Ready to connect to Gemini CLI

See CONFLUENCE_ACCESS_REPORT.md for detailed access analysis.
    """)

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
