"""
Test script for all SRE MCP tools
"""
import asyncio
import sys
from opsmind.mcp_server import (
    handle_analyze_alerts,
    handle_triage_service,
    handle_get_runbook,
    handle_generate_digest,
    handle_confluence_updates,
    handle_search_service
)


async def test_analyze_alerts():
    """Test 1: Analyze Alerts Tool"""
    print("\n" + "="*80)
    print("TEST 1: analyze_alerts")
    print("="*80)

    # Test with all regions
    print("\n📊 Testing: Analyze all alerts")
    result = await handle_analyze_alerts({"region": "ALL", "limit": 30})
    print(result[0].text[:500] + "...\n")

    # Test with specific region
    print("\n📊 Testing: Analyze Singapore alerts only")
    result = await handle_analyze_alerts({"region": "SG", "limit": 10})
    print(result[0].text[:500] + "...\n")

    return "✅ PASS"


async def test_triage_service():
    """Test 2: Triage Service Tool"""
    print("\n" + "="*80)
    print("TEST 2: triage_service")
    print("="*80)

    # Test with Singapore service
    print("\n🔍 Testing: Triage sgfxiadp14")
    result = await handle_triage_service({"service": "sgfxiadp14"})
    print(result[0].text[:500] + "...\n")

    # Test with New York service
    print("\n🔍 Testing: Triage ppfxiadp75")
    result = await handle_triage_service({"service": "ppfxiadp75"})
    print(result[0].text[:500] + "...\n")

    return "✅ PASS"


async def test_get_runbook():
    """Test 3: Get Runbook Tool"""
    print("\n" + "="*80)
    print("TEST 3: get_runbook")
    print("="*80)

    print("\n📖 Testing: Get runbook for sgfxiadp14")
    result = await handle_get_runbook({"service": "sgfxiadp14"})
    print(result[0].text[:500] + "...\n")

    return "✅ PASS"


async def test_generate_digest():
    """Test 4: Generate Digest Tool"""
    print("\n" + "="*80)
    print("TEST 4: generate_digest")
    print("="*80)

    print("\n📰 Testing: Generate daily digest (console)")
    result = await handle_generate_digest({"send_to_slack": False})
    print(result[0].text[:800] + "...\n")

    return "✅ PASS"


async def test_confluence_updates():
    """Test 5: Confluence Updates Tool"""
    print("\n" + "="*80)
    print("TEST 5: get_confluence_updates")
    print("="*80)

    print("\n📝 Testing: Get Confluence updates (last 24h)")
    result = await handle_confluence_updates({"hours": 24})
    print(result[0].text[:500] + "...\n")

    return "✅ PASS"


async def test_search_service():
    """Test 6: Search Service Tool"""
    print("\n" + "="*80)
    print("TEST 6: search_service")
    print("="*80)

    # Test search by pattern
    print("\n🔎 Testing: Search services with 'iadp' pattern")
    result = await handle_search_service({"pattern": "iadp"})
    print(result[0].text[:500] + "...\n")

    # Test search by region
    print("\n🔎 Testing: Search services in Singapore")
    result = await handle_search_service({"pattern": "", "region": "SG"})
    print(result[0].text[:500] + "...\n")

    return "✅ PASS"


async def run_all_tests():
    """Run all tool tests"""
    print("\n" + "🧪" * 40)
    print("INTEGRAL SRE ASSISTANT - TOOL TESTS")
    print("🧪" * 40)

    results = {}

    try:
        results["analyze_alerts"] = await test_analyze_alerts()
    except Exception as e:
        results["analyze_alerts"] = f"❌ FAIL: {e}"
        print(f"❌ Error: {e}")

    try:
        results["triage_service"] = await test_triage_service()
    except Exception as e:
        results["triage_service"] = f"❌ FAIL: {e}"
        print(f"❌ Error: {e}")

    try:
        results["get_runbook"] = await test_get_runbook()
    except Exception as e:
        results["get_runbook"] = f"❌ FAIL: {e}"
        print(f"❌ Error: {e}")

    try:
        results["generate_digest"] = await test_generate_digest()
    except Exception as e:
        results["generate_digest"] = f"❌ FAIL: {e}"
        print(f"❌ Error: {e}")

    try:
        results["confluence_updates"] = await test_confluence_updates()
    except Exception as e:
        results["confluence_updates"] = f"❌ FAIL: {e}"
        print(f"❌ Error: {e}")

    try:
        results["search_service"] = await test_search_service()
    except Exception as e:
        results["search_service"] = f"❌ FAIL: {e}"
        print(f"❌ Error: {e}")

    # Print summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)

    for tool, status in results.items():
        print(f"{status:<15} {tool}")

    # Count passes
    passes = sum(1 for s in results.values() if "✅" in s)
    total = len(results)

    print("\n" + "="*80)
    print(f"RESULTS: {passes}/{total} tests passed")
    print("="*80 + "\n")

    if passes == total:
        print("🎉 All tools working correctly!")
        return 0
    else:
        print("⚠️ Some tools failed - check output above")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(run_all_tests())
    sys.exit(exit_code)
