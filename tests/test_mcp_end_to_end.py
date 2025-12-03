"""
End-to-End MCP Server Test
Tests the full MCP server with all 12 tools using actual MCP protocol communication
"""
import asyncio
import json
import subprocess
import sys
from typing import Dict, Any
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()


class MCPClient:
    """Simple MCP client for testing"""

    def __init__(self):
        self.process = None
        self.request_id = 0

    async def start_server(self):
        """Start the MCP server process"""
        console.print("🚀 Starting MCP server...")

        self.process = await asyncio.create_subprocess_exec(
            "/Users/nomade/.local/bin/poetry",
            "run",
            "integral-sre-server",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        console.print("✅ MCP server started")

    async def send_request(self, method: str, params: Any = None) -> Dict:
        """Send a JSON-RPC request to the MCP server"""
        self.request_id += 1

        request = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": method,
            "params": params or {}
        }

        # Send request
        request_json = json.dumps(request) + "\n"
        self.process.stdin.write(request_json.encode())
        await self.process.stdin.drain()

        # Read response
        response_line = await self.process.stdout.readline()
        response = json.loads(response_line.decode())

        return response

    async def stop_server(self):
        """Stop the MCP server"""
        if self.process:
            self.process.terminate()
            await self.process.wait()
            console.print("🛑 MCP server stopped")


async def test_initialize():
    """Test server initialization"""
    console.print("\n" + "="*80)
    console.print("TEST 1: Server Initialization")
    console.print("="*80)

    client = MCPClient()

    try:
        await client.start_server()

        # Send initialize request
        response = await client.send_request(
            "initialize",
            {
                "protocolVersion": "0.1.0",
                "capabilities": {},
                "clientInfo": {
                    "name": "test-client",
                    "version": "1.0.0"
                }
            }
        )

        if "result" in response:
            console.print("✅ Server initialized successfully")
            console.print(f"   Protocol version: {response['result'].get('protocolVersion')}")
            console.print(f"   Server name: {response['result'].get('serverInfo', {}).get('name')}")
            return client, True
        else:
            console.print(f"❌ Initialization failed: {response.get('error')}")
            await client.stop_server()
            return None, False

    except Exception as e:
        console.print(f"❌ Error: {e}")
        if client.process:
            await client.stop_server()
        return None, False


async def test_list_tools(client: MCPClient):
    """Test listing available tools"""
    console.print("\n" + "="*80)
    console.print("TEST 2: List Tools")
    console.print("="*80)

    try:
        response = await client.send_request("tools/list")

        if "result" in response:
            tools = response['result'].get('tools', [])
            console.print(f"✅ Found {len(tools)} tools")

            table = Table(title="Available Tools")
            table.add_column("Tool", style="cyan")
            table.add_column("Description", style="green")

            for tool in tools:
                name = tool.get('name', 'Unknown')
                desc = tool.get('description', '').split('\n')[0][:60] + "..."
                table.add_row(name, desc)

            console.print(table)
            return tools, True
        else:
            console.print(f"❌ Failed to list tools: {response.get('error')}")
            return [], False

    except Exception as e:
        console.print(f"❌ Error: {e}")
        return [], False


async def test_tool(client: MCPClient, tool_name: str, arguments: Dict):
    """Test calling a specific tool"""
    console.print(f"\n🔧 Testing: {tool_name}")

    try:
        response = await client.send_request(
            "tools/call",
            {
                "name": tool_name,
                "arguments": arguments
            }
        )

        if "result" in response:
            content = response['result'].get('content', [])
            if content:
                text = content[0].get('text', '')
                preview = text[:200].replace('\n', ' ')
                console.print(f"✅ Success - Response: {preview}...")
                return True, text
            else:
                console.print("✅ Success - Empty response")
                return True, ""
        else:
            error = response.get('error', {})
            console.print(f"❌ Failed: {error.get('message', 'Unknown error')}")
            return False, None

    except Exception as e:
        console.print(f"❌ Error: {e}")
        return False, None


async def test_all_tools(client: MCPClient):
    """Test all 12 MCP tools"""
    console.print("\n" + "="*80)
    console.print("TEST 3: Tool Functionality")
    console.print("="*80)

    tests = [
        {
            "name": "analyze_alerts",
            "args": {"region": "ALL", "limit": 30},
            "description": "Analyze recent alerts"
        },
        {
            "name": "triage_service",
            "args": {"service": "test-service"},
            "description": "Triage a service"
        },
        {
            "name": "get_runbook",
            "args": {"service": "monitoring"},
            "description": "Get runbook for monitoring"
        },
        {
            "name": "generate_digest",
            "args": {},
            "description": "Generate daily digest"
        },
        {
            "name": "get_confluence_updates",
            "args": {"hours": 24},
            "description": "Get Confluence updates"
        },
        {
            "name": "search_service",
            "args": {"pattern": "test"},
            "description": "Search for services"
        },
        {
            "name": "ingest_slack_alerts",
            "args": {"hours": 24},
            "description": "Ingest Slack alerts (will show not configured)"
        },
        {
            "name": "search_knowledge",
            "args": {"query": "database connection issues", "n_results": 3},
            "description": "Search knowledge base (semantic search)"
        },
        {
            "name": "shift_check",
            "args": {"shift_type": "start"},
            "description": "Shift start procedures"
        },
        {
            "name": "get_team_analytics",
            "args": {"days": 30},
            "description": "Get team analytics and usage statistics"
        },
        {
            "name": "get_shift_history",
            "args": {"days": 14},
            "description": "Get shift history and handoffs"
        },
        {
            "name": "get_incident_history",
            "args": {"days": 30},
            "description": "Get recent incident history"
        },
    ]

    results = []

    for test in tests:
        success, response = await test_tool(client, test["name"], test["args"])
        results.append({
            "name": test["name"],
            "description": test["description"],
            "success": success,
            "response": response
        })
        await asyncio.sleep(0.5)  # Small delay between tests

    return results


async def test_real_data_integration(client: MCPClient):
    """Test real data integration (Confluence)"""
    console.print("\n" + "="*80)
    console.print("TEST 4: Real Data Integration")
    console.print("="*80)

    # Test Confluence updates
    console.print("\n📝 Testing Confluence integration...")
    success, response = await test_tool(
        client,
        "get_confluence_updates",
        {"hours": 168}  # Last 7 days
    )

    if success and response:
        if "No recent documentation updates" in response:
            console.print("⚠️  No Confluence updates (spaces might be empty)")
        elif "Error" in response:
            console.print("❌ Confluence error")
        else:
            console.print("✅ Confluence integration working")

    # Test runbook retrieval
    console.print("\n📖 Testing runbook retrieval...")
    success, response = await test_tool(
        client,
        "get_runbook",
        {"service": "platform"}
    )

    if success and response:
        if "Platform Features" in response or "Sunday Restart" in response:
            console.print("✅ Real runbooks accessible!")
        elif "No Runbook Found" in response:
            console.print("⚠️  No runbook found (expected for test service)")
        else:
            console.print("✅ Runbook retrieval working")

    return True


def generate_summary(results: list):
    """Generate test summary"""
    console.print("\n" + "="*80)
    console.print("TEST SUMMARY")
    console.print("="*80)

    table = Table(title="Test Results")
    table.add_column("Tool", style="cyan")
    table.add_column("Description", style="white")
    table.add_column("Result", style="green")

    passed = 0
    total = len(results)

    for result in results:
        status = "✅ PASS" if result["success"] else "❌ FAIL"
        if result["success"]:
            passed += 1
        table.add_row(result["name"], result["description"], status)

    console.print(table)

    console.print(f"\n📊 Score: {passed}/{total} tools passed ({int(passed/total*100)}%)")

    if passed == total:
        console.print("\n[green]🎉 All tests passed! MCP server is fully operational.[/green]")
        return 0
    else:
        console.print(f"\n[yellow]⚠️  {total - passed} test(s) failed[/yellow]")
        return 1


async def main():
    """Run all tests"""
    console.print("\n" + "🧪"*40)
    console.print("END-TO-END MCP SERVER TEST")
    console.print("🧪"*40)

    client = None

    try:
        # Test 1: Initialize
        client, init_success = await test_initialize()
        if not init_success:
            console.print("\n❌ Initialization failed - stopping tests")
            return 1

        # Test 2: List tools
        tools, list_success = await test_list_tools(client)
        if not list_success or len(tools) != 9:
            console.print(f"\n❌ Expected 9 tools, found {len(tools)}")
            return 1

        # Test 3: Test all tools
        results = await test_all_tools(client)

        # Test 4: Real data integration
        await test_real_data_integration(client)

        # Generate summary
        exit_code = generate_summary(results)

        # Additional info
        console.print("\n📋 Next Steps:")
        if exit_code == 0:
            console.print("1. ✅ MCP server working perfectly")
            console.print("2. 🔌 Configure with Gemini CLI: cp mcp_config.json ~/.gemini/mcp.json")
            console.print("3. 🚀 Start using: gemini")
            console.print("4. 💬 Try: 'Analyze recent alerts'")
        else:
            console.print("1. Check error messages above")
            console.print("2. Review logs: tail -f integral_sre.log")
            console.print("3. Ensure all dependencies installed: poetry install")

        return exit_code

    except KeyboardInterrupt:
        console.print("\n⚠️  Test interrupted by user")
        return 130

    except Exception as e:
        console.print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1

    finally:
        if client:
            await client.stop_server()


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except Exception as e:
        console.print(f"❌ Fatal error: {e}")
        sys.exit(1)
