#!/usr/bin/env python3
"""
End-to-End Test of All New MCP Tools
Tests: Prometheus integration + Data Server ingestion
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from opsmind.mcp_server import (
    handle_get_live_service_metrics,
    handle_query_prometheus,
    handle_ingest_data_server,
)


async def test_prometheus_tools():
    """Test Prometheus MCP tools"""
    print("=" * 80)
    print("TEST 1: get_live_service_metrics (Singapore)")
    print("=" * 80)

    result = await handle_get_live_service_metrics({"region": "SG"})
    print(result[0].text)
    print("\n")

    print("=" * 80)
    print("TEST 2: query_prometheus (Custom query)")
    print("=" * 80)

    result = await handle_query_prometheus({
        "region": "NY",
        "query": "haproxy_backend_current_sessions{proxy=~'UA-GRP.*'}"
    })
    print(result[0].text)
    print("\n")


async def test_data_server_tool():
    """Test Data Server ingestion tool"""
    print("=" * 80)
    print("TEST 3: ingest_data_server (NY region preview)")
    print("=" * 80)

    result = await handle_ingest_data_server({"region": "NY"})
    print(result[0].text)
    print("\n")


async def test_full_integration():
    """Test the complete integration chain"""
    print("=" * 80)
    print("TEST 4: FULL INTEGRATION - Prometheus IP → Data Server → Hostname")
    print("=" * 80)

    from opsmind.prometheus_live_metrics import PrometheusLiveMetrics
    from opsmind.data_server_ingestion import DataServerIngestion
    from opsmind.knowledge_base import KnowledgeBase

    # Step 1: Get Prometheus metrics for NY
    print("\nStep 1: Query Prometheus for NY services...")
    prom = PrometheusLiveMetrics()
    prom_services = prom.get_service_metrics('NY')
    print(f"  Found {len(prom_services)} services with metrics")

    # Pick first service with IP
    test_service = None
    for svc in prom_services:
        if svc.get('ip') and svc['ip'] != '':
            test_service = svc
            break

    if not test_service:
        print("  ❌ No service with IP found")
        return

    print(f"  Test service: {test_service['service_name']}")
    print(f"  IP: {test_service['ip']}")
    print(f"  CPU: {test_service.get('cpu_percent', 0):.1f}%")

    # Step 2: Lookup hostname by IP in Data Server collection
    print(f"\nStep 2: Lookup hostname for IP {test_service['ip']}...")
    kb_path = os.path.join(os.getcwd(), 'integral_sre/data/knowledge_base')
    kb = KnowledgeBase(persist_directory=kb_path)

    collection = kb.client.get_collection('data_server_servers')
    results = collection.get(
        where={'main_ip': test_service['ip']},
        limit=1,
        include=['metadatas']
    )

    if results and results.get('metadatas') and len(results['metadatas']) > 0:
        server = results['metadatas'][0]
        print(f"  ✅ Found hostname: {server.get('hostname')}")
        print(f"  Hardware:")
        print(f"    - vCPUs: {server.get('vcpus')}")
        print(f"    - RAM: {server.get('ram_gib')} GiB")
        print(f"    - OS: {server.get('os')}")

        # Step 3: Get ops history for this hostname
        print(f"\nStep 3: Get ops history for {server.get('hostname')}...")
        from opsmind.slack_ops_ingestion import SlackOpsIngestion

        ops = SlackOpsIngestion(persist_directory=kb_path)
        ops_results = ops.search_ops_messages(f"{server.get('hostname')} restart", n_results=50)
        restart_count = sum(1 for msg in ops_results if 'restart' in msg.get('content', '').lower())

        print(f"  Restart history: {restart_count} restarts in 6 months")

        # Summary
        print("\n" + "=" * 80)
        print("COMPLETE DATA CHAIN - SUCCESS!")
        print("=" * 80)
        print(f"Service: {test_service['service_name']}")
        print(f"IP: {test_service['ip']}")
        print(f"Hostname: {server.get('hostname')}")
        print(f"Live CPU: {test_service.get('cpu_percent', 0):.1f}% (Prometheus)")
        print(f"Hardware: {server.get('vcpus')} vCPUs, {server.get('ram_gib')} GB RAM")
        print(f"Ops History: {restart_count} restarts")
        print(f"Risk: {'🔴 CRITICAL' if restart_count > 20 else '🟡 HIGH' if restart_count > 10 else '🟢 LOW'}")

    else:
        print(f"  ❌ No hostname found for IP {test_service['ip']}")


async def main():
    """Run all tests"""
    print("\n")
    print("=" * 80)
    print("MCP TOOLS END-TO-END TEST SUITE")
    print("Testing: Prometheus + Data Server Integration")
    print("=" * 80)
    print("\n")

    # Test Prometheus tools
    await test_prometheus_tools()

    # Test Data Server tool
    await test_data_server_tool()

    # Test full integration
    await test_full_integration()

    print("\n" + "=" * 80)
    print("ALL TESTS COMPLETE!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
