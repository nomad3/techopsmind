"""
OpsMind - MCP Server
Exposes SRE tools to Gemini CLI via Model Context Protocol
"""
import asyncio
import pandas as pd
import json
import time
from typing import Any
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource
from pydantic import Field
import os

from .utils import load_config, get_data_path, load_prompt_template, logger, send_to_slack
from .alerts import analyze_alerts_with_gemini, generate_basic_summary
from .triage import triage_service_with_gemini, generate_basic_triage
from .runbooks import search_runbook
from .digest import generate_digest_content
from .confluence_digest import get_confluence_updates
from .historical_data import HistoricalDataStore
from .infrastructure_monitoring import InfrastructureMonitoring, ServerType
from .jboss_monitoring import JBossMonitoring
from .database_monitoring import DatabaseMonitoring
from .haproxy_monitoring import HAProxyMonitoring
from .messaging_monitoring import MessagingMonitoring
from .ssh_helper import get_ssh_helper, SSHJumpHost
from .monitoring_urls import get_monitoring_urls
from .knowledge_base import KnowledgeBase
from .resource_monitor import get_resource_monitor

# Initialize plugin system
logger.info("Initializing OpsMind plugin system...")
try:
    # Load configuration (optional - falls back to env-based if config file not found)
    try:
        from core.config.models import ConfigLoader
        config_loader = ConfigLoader()
        config = config_loader.load()
        enabled_plugins = config.plugins.enabled
        logger.info(f"Loaded config from {config_loader.config_path}")
    except FileNotFoundError:
        # Fallback: Use environment variable or default
        enabled_plugins_str = os.getenv("ENABLED_PLUGINS", "integral")
        enabled_plugins = [p.strip() for p in enabled_plugins_str.split(",")]
        logger.info(f"No config file found, using env: ENABLED_PLUGINS={enabled_plugins}")

    # Load plugins
    from core.plugins.loader import PluginLoader

    # Use absolute path to plugins directory
    import sys
    from pathlib import Path
    project_root = Path(__file__).parent.parent
    plugins_dir = project_root / "plugins"

    logger.info(f"Loading plugins from: {plugins_dir}")
    plugin_loader = PluginLoader(str(plugins_dir))
    loaded_plugins = plugin_loader.load_all_plugins(enabled_plugins)

    logger.info(f"✅ Plugin system initialized with {len(loaded_plugins)} plugins")

except Exception as e:
    logger.error(f"Failed to initialize plugin system: {e}")
    logger.warning("Falling back to direct tool loading (no plugins)")
    import traceback
    traceback.print_exc()
    plugin_loader = None
    loaded_plugins = {}

# Initialize MCP server
server = Server("opsmind-server")

# Initialize historical data tracking
historical_store = HistoricalDataStore()

# Initialize knowledge base (for OpsGenie and other vector store operations)
knowledge_base = KnowledgeBase()

# Initialize monitoring modules
# Get Prometheus URL from environment or use default
prometheus_url = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
use_ssh = os.getenv("USE_SSH_MONITORING", "false").lower() == "true"

infra_monitor = InfrastructureMonitoring(prometheus_url, use_ssh=use_ssh)
jboss_monitor = JBossMonitoring(prometheus_url)
db_monitor = DatabaseMonitoring(prometheus_url)
haproxy_monitor = HAProxyMonitoring(prometheus_url)
messaging_monitor = MessagingMonitoring(prometheus_url)

# Initialize SSH helper (required for production access)
ssh_helper = get_ssh_helper()

# Initialize resource monitor (2GB threshold)
resource_monitor = get_resource_monitor(memory_threshold_mb=2000)


@server.list_tools()
async def list_tools() -> list[Tool]:
    """
    List all available SRE tools

    Uses plugin system to load tools from enabled plugins.
    Falls back to hardcoded tools if plugin system not available.
    """
    # Try to use plugin system first
    if plugin_loader and loaded_plugins:
        try:
            plugin_tools = plugin_loader.get_all_tools()
            logger.info(f"Loaded {len(plugin_tools)} tools from {len(loaded_plugins)} plugins")
            return plugin_tools
        except Exception as e:
            logger.error(f"Error loading tools from plugins: {e}")
            logger.warning("Falling back to hardcoded tools")

    # Fallback: Return hardcoded tools (for backward compatibility during migration)
    logger.info("Using hardcoded tools (plugin system not available)")
    from .legacy_tools import get_legacy_tools
    return get_legacy_tools()


@server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """
    Handle tool calls from Gemini CLI with automatic interaction logging
    """
    start_time = time.time()
    success = True
    error_message = None
    result = None

    try:
        # Try to execute via plugins first
        if plugin_loader and loaded_plugins:
            for plugin in loaded_plugins.values():
                if hasattr(plugin, "execute_tool"):
                    try:
                        plugin_result = await plugin.execute_tool(name, arguments)
                        if plugin_result is not None:
                            return plugin_result
                    except Exception as e:
                        logger.error(f"Plugin {plugin.metadata.get('name')} failed to execute {name}: {e}")
                        # Continue to other plugins or fallback

        if name == "analyze_alerts":
            result = await handle_analyze_alerts(arguments)
        elif name == "triage_service":
            result = await handle_triage_service(arguments)
        elif name == "get_runbook":
            result = await handle_get_runbook(arguments)
        elif name == "ingest_slack_alerts":
            result = await handle_ingest_slack_alerts(arguments)
        elif name == "search_knowledge":
            result = await handle_search_knowledge(arguments)
        elif name == "shift_check":
            result = await handle_shift_check(arguments)
        elif name == "get_incident_history":
            result = await handle_get_incident_history(arguments)
        elif name == "query_alert_context":
            result = await handle_query_alert_context(arguments)
        elif name == "lookup_server_info":
            result = await handle_lookup_server_info(arguments)
        elif name == "find_operations_scripts":
            result = await handle_find_operations_scripts(arguments)
        elif name == "get_affected_servers":
            result = await handle_get_affected_servers(arguments)
        elif name == "check_server_health":
            result = await handle_check_server_health(arguments)
        elif name == "check_jboss_health":
            result = await handle_check_jboss_health(arguments)
        elif name == "check_database_health":
            result = await handle_check_database_health(arguments)
        elif name == "check_haproxy_health":
            result = await handle_check_haproxy_health(arguments)
        elif name == "check_messaging_health":
            result = await handle_check_messaging_health(arguments)
        elif name == "test_ssh_connection":
            result = await handle_test_ssh_connection(arguments)
        elif name == "execute_remote_command":
            result = await handle_execute_remote_command(arguments)
        elif name == "tail_remote_log":
            result = await handle_tail_remote_log(arguments)
        elif name == "get_monitoring_urls":
            result = await handle_get_monitoring_urls(arguments)
        elif name == "ingest_opsgenie_data":
            result = await handle_ingest_opsgenie_data(arguments)
        elif name == "search_opsgenie":
            result = await handle_search_opsgenie(arguments)
        elif name == "ingest_monitoring_urls":
            result = await handle_ingest_monitoring_urls(arguments)
        elif name == "search_monitoring_urls_kb":
            result = await handle_search_monitoring_urls_kb(arguments)
        elif name == "execute_on_inventory":
            result = await handle_execute_on_inventory(arguments)
        elif name == "sync_operations_scripts":
            result = await handle_sync_operations_scripts(arguments)
        elif name == "search_scripts":
            result = await handle_search_scripts(arguments)
        elif name == "search_ops_messages":
            result = await handle_search_ops_messages(arguments)
        elif name == "get_ops_insights":
            result = await handle_get_ops_insights(arguments)
        elif name == "run_hourly_ingestion":
            result = await handle_run_hourly_ingestion(arguments)
        elif name == "get_live_service_metrics":
            result = await handle_get_live_service_metrics(arguments)
        elif name == "query_prometheus":
            result = await handle_query_prometheus(arguments)
        elif name == "ingest_data_server":
            result = await handle_ingest_data_server(arguments)
        else:
            result = [TextContent(type="text", text=f"Unknown tool: {name}")]
            success = False
            error_message = f"Unknown tool: {name}"

        return result

    except Exception as e:
        success = False
        error_message = str(e)
        logger.exception(f"Error executing tool {name}")
        result = [TextContent(type="text", text=f"Error: {str(e)}")]
        return result

    finally:
        # Log interaction to historical database
        execution_time_ms = int((time.time() - start_time) * 1000)

        try:
            # Get user info from environment or default to unknown
            user_id = os.getenv("USER_EMAIL", os.getenv("USER", "unknown"))
            shift_id = os.getenv("CURRENT_SHIFT_ID", None)

            # Create response summary (first 200 chars of response)
            response_summary = None
            if result and len(result) > 0 and hasattr(result[0], 'text'):
                response_summary = result[0].text[:200] if len(result[0].text) > 200 else result[0].text

            historical_store.log_interaction(
                tool_name=name,
                tool_arguments=arguments,
                success=success,
                execution_time_ms=execution_time_ms,
                user_id=user_id,
                shift_id=shift_id,
                response_summary=response_summary,
                error_message=error_message
            )

            logger.debug(f"Logged interaction: {name} ({execution_time_ms}ms, success={success})")

        except Exception as log_error:
            # Don't fail the tool call if logging fails
            logger.warning(f"Failed to log interaction: {log_error}")


async def handle_analyze_alerts(args: dict) -> list[TextContent]:
    """Handle analyze_alerts tool call"""
    try:
        from .alerts import should_refresh_from_slack, auto_ingest_alerts

        # Auto-refresh from Slack if configured and data is stale
        ingestion_note = ""
        if should_refresh_from_slack():
            logger.info("Auto-refreshing alerts from Slack")
            result = auto_ingest_alerts()
            if result.get("status") == "success":
                ingestion_note = (
                    f"\n\n📥 **Data Refreshed**: Fetched {result['alerts_parsed']} "
                    f"alerts from Slack #{result.get('channel', 'unknown')}\n"
                )

        alerts_path = get_data_path("alerts.csv")
        df = pd.read_csv(alerts_path)
        df['timestamp'] = pd.to_datetime(df['timestamp'])

        # Filter by region if specified
        region = args.get("region", "ALL")
        if region != "ALL":
            df = df[df['region'] == region]

        # Get recent alerts
        limit = args.get("limit", 30)
        recent_alerts = df.tail(limit)

        if recent_alerts.empty:
            return [TextContent(
                type="text",
                text=f"No alerts found{' for region ' + region if region != 'ALL' else ''}."
            )]

        # Analyze with AI
        analysis = analyze_alerts_with_gemini(recent_alerts)

        # Add historical context from Slack vector store
        historical_context = ""
        try:
            # Search Slack history for similar alerts
            slack_collection = knowledge_base.client.get_collection("slack_messages")
            slack_count = slack_collection.count()

            if slack_count > 0:
                # Build search query from recent alert patterns
                top_services = recent_alerts['service'].value_counts().head(3).index.tolist()
                search_query = f"alerts {' '.join(top_services)} production critical severity"

                query_embedding = knowledge_base.embedding_model.encode([search_query])[0]
                slack_results = slack_collection.query(
                    query_embeddings=[query_embedding.tolist()],
                    n_results=5
                )

                if slack_results['documents'] and slack_results['documents'][0]:
                    historical_context = f"""

---

## 📜 Historical Context

**From 6 months of Slack alerts** ({slack_count} messages indexed):

**Similar historical alerts:**
"""
                    for i, doc in enumerate(slack_results['documents'][0][:3], 1):
                        # Extract content from document
                        if 'Content:' in doc:
                            content = doc.split('Content:')[1].strip()
                            preview = content[:120] if len(content) > 120 else content
                            historical_context += f"\n{i}. {preview}..."

                    historical_context += f"\n\n**Total similar alerts in history**: {len(slack_results['documents'][0])}"
        except Exception as e:
            logger.debug(f"Could not fetch Slack historical context: {e}")

        return [TextContent(type="text", text=ingestion_note + analysis + historical_context)]

    except Exception as e:
        logger.exception("Error in analyze_alerts")
        return [TextContent(type="text", text=f"Error analyzing alerts: {str(e)}")]


async def handle_triage_service(args: dict) -> list[TextContent]:
    """Handle triage_service tool call with inventory and documentation integration"""
    try:
        service = args.get("service")
        if not service:
            return [TextContent(type="text", text="Error: service parameter is required")]

        incidents_path = get_data_path("incidents.csv")
        alerts_path = get_data_path("alerts.csv")

        incidents_df = pd.read_csv(incidents_path)
        alerts_df = pd.read_csv(alerts_path)

        # Convert timestamps
        incidents_df['timestamp'] = pd.to_datetime(incidents_df['timestamp'])
        alerts_df['timestamp'] = pd.to_datetime(alerts_df['timestamp'])

        # Get actual server information from inventory
        inventory_servers = knowledge_base.search_inventory(service, n_results=20)

        # Get related documentation from Confluence
        related_docs = knowledge_base.search(f"{service} troubleshooting monitoring alerts health", n_results=3)

        # Get monitoring URLs for relevant regions
        monitoring_links = ""
        if inventory_servers:
            regions = list(set([s['region'] for s in inventory_servers[:5]]))
            monitoring_links = "\n## Relevant Monitoring Dashboards\n\n"
            for region in regions:
                region_code = region if region in ['UAT', 'DR'] else region + '4'
                urls = knowledge_base.search_monitoring_urls(f"monitoring {region_code}", region=region_code, n_results=2)
                if urls:
                    monitoring_links += f"**{region_code}**:\n"
                    for url in urls[:2]:
                        monitoring_links += f"- {url['service_display']}: {url['url']}\n"

        # Build context for AI triage
        inventory_context = ""
        if inventory_servers:
            inventory_context = f"\n## Affected Servers (from inventory):\n\n"
            for srv in inventory_servers[:10]:
                inventory_context += f"- **{srv['hostname']}** [{srv['region']}] - {srv['service'][:50]} ({srv['status']})\n"
            if len(inventory_servers) > 10:
                inventory_context += f"- ... and {len(inventory_servers) - 10} more servers\n"

        # Build documentation context
        doc_context = ""
        if related_docs:
            doc_context = "\n## Related Documentation:\n\n"
            for doc in related_docs:
                doc_context += f"- [{doc['title']}]({doc['url']}) - {doc['space_name']}\n"

        # Search ops messages for historical incidents
        ops_context = ""
        try:
            from .slack_ops_ingestion import SlackOpsIngestion
            ops_ing = SlackOpsIngestion()
            ops_results = ops_ing.search_ops_messages(f"{service} incident error problem restart", n_results=10, message_type="incident")

            if ops_results:
                ops_context = f"\n## Historical Incidents from Ops Channel ({len(ops_results)} found):\n\n"
                for i, msg in enumerate(ops_results[:5], 1):
                    metadata = msg.get("metadata", {})
                    content = msg.get("content", "")
                    # Clean message
                    clean = content.split("] ", 1)[-1] if "]" in content else content
                    ops_context += f"{i}. [{metadata.get('timestamp', 'N/A')[:10]}] by {metadata.get('user_name', 'Unknown')}\n"
                    ops_context += f"   {clean[:150]}...\n\n"

                # Add restart summary
                restart_msgs = [m for m in ops_results if 'restart' in m.get('content', '').lower()]
                if restart_msgs:
                    ops_context += f"**Note**: {len(restart_msgs)} of these incidents involved restarts\n"
        except Exception as e:
            logger.debug(f"Could not fetch ops messages: {e}")

        # Analyze with AI
        analysis = triage_service_with_gemini(service, incidents_df, alerts_df)

        # Append real infrastructure context
        enhanced_analysis = f"""{analysis}

---

{inventory_context}

{ops_context}

{monitoring_links}

{doc_context}

---

**💡 Next Steps:**
- Review affected servers above
- Check {len(ops_results) if ops_results else 0} historical incidents for patterns
- Check monitoring dashboards for current metrics
- Consult documentation for known issues
- Use `search_ops_messages` for more historical context
"""

        return [TextContent(type="text", text=enhanced_analysis)]

    except Exception as e:
        logger.exception("Error in triage_service")
        return [TextContent(type="text", text=f"Error triaging service: {str(e)}")]


async def handle_get_runbook(args: dict) -> list[TextContent]:
    """Handle get_runbook tool call"""
    try:
        service = args.get("service")
        if not service:
            return [TextContent(type="text", text="Error: service parameter is required")]

        runbook_content = search_runbook(service)

        return [TextContent(type="text", text=runbook_content)]

    except Exception as e:
        logger.exception("Error in get_runbook")
        return [TextContent(type="text", text=f"Error retrieving runbook: {str(e)}")]


async def handle_generate_digest(args: dict) -> list[TextContent]:
    """Handle generate_digest tool call"""
    try:
        digest_content = generate_digest_content()

        # Send to Slack if requested
        send_to_slack_flag = args.get("send_to_slack", False)
        if send_to_slack_flag:
            success = send_to_slack(digest_content, title="Daily SRE Digest")
            if success:
                digest_content += "\n\n✅ Digest sent to Slack successfully."
            else:
                digest_content += "\n\n⚠️ Failed to send digest to Slack (check webhook configuration)."

        return [TextContent(type="text", text=digest_content)]

    except Exception as e:
        logger.exception("Error in generate_digest")
        return [TextContent(type="text", text=f"Error generating digest: {str(e)}")]


async def handle_confluence_updates(args: dict) -> list[TextContent]:
    """Handle get_confluence_updates tool call"""
    try:
        hours = args.get("hours", 24)
        updates = get_confluence_updates(hours=hours)

        return [TextContent(type="text", text=updates)]

    except Exception as e:
        logger.exception("Error in get_confluence_updates")
        return [TextContent(type="text", text=f"Error retrieving Confluence updates: {str(e)}")]


async def handle_search_service(args: dict) -> list[TextContent]:
    """Handle search_service tool call"""
    try:
        pattern = args.get("pattern", "")
        region = args.get("region")

        # Load all services from data
        alerts_df = pd.read_csv(get_data_path("alerts.csv"))
        incidents_df = pd.read_csv(get_data_path("incidents.csv"))

        # Combine services from both sources
        all_services = pd.concat([
            alerts_df[['service', 'region']],
            incidents_df[['service', 'region']]
        ]).drop_duplicates()

        # Filter by pattern
        if pattern:
            all_services = all_services[
                all_services['service'].str.contains(pattern, case=False, na=False)
            ]

        # Filter by region
        if region:
            all_services = all_services[all_services['region'] == region]

        if all_services.empty:
            return [TextContent(
                type="text",
                text=f"No services found matching pattern '{pattern}'{' in region ' + region if region else ''}."
            )]

        # Format results
        result = f"### Found {len(all_services)} services\n\n"
        for _, row in all_services.iterrows():
            result += f"- **{row['service']}** ({row['region']})\n"

        return [TextContent(type="text", text=result)]

    except Exception as e:
        logger.exception("Error in search_service")
        return [TextContent(type="text", text=f"Error searching services: {str(e)}")]


async def handle_ingest_slack_alerts(args: dict) -> list[TextContent]:
    """Handle ingest_slack_alerts tool call"""
    try:
        from .slack_ingestion import SlackAlertIngestion

        hours = args.get("hours", 24)

        ingestion = SlackAlertIngestion()

        if not ingestion.is_configured():
            return [TextContent(
                type="text",
                text="""
❌ **Slack Not Configured**

To enable Slack alert ingestion, configure the following in your `.env` file:

```
SLACK_BOT_TOKEN=xoxb-your-bot-token-here
SLACK_ALERT_CHANNEL_ID=C1234567890
```

See `SLACK_BOT_SETUP.md` for detailed setup instructions.
                """
            )]

        logger.info(f"Manual ingestion requested for {hours} hours")

        # Perform ingestion
        result = ingestion.ingest_alerts(hours=hours)

        if result["status"] == "success":
            response = f"""
✅ **Alert Ingestion Complete**

**Summary:**
- Messages fetched: {result['messages_fetched']}
- Alerts parsed: {result['alerts_parsed']}
- Channel: #{result.get('channel', 'unknown')}
- Time window: {hours} hours
- Saved to: `{result['csv_path']}`

The analyze_alerts tool will now use this refreshed data.
            """
        else:
            response = f"""
❌ **Ingestion Failed**

Error: {result.get('error', 'Unknown error')}
Message: {result.get('message', '')}

Please check:
1. Slack bot token is valid
2. Bot has access to the channel
3. Network connectivity

See logs for more details: `tail -f opsmind.log`
            """

        return [TextContent(type="text", text=response)]

    except Exception as e:
        logger.exception("Error in ingest_slack_alerts")
        return [TextContent(
            type="text",
            text=f"Error ingesting Slack alerts: {str(e)}\n\nCheck logs for details."
        )]


async def handle_search_knowledge(args: dict) -> list[TextContent]:
    """Handle search_knowledge tool call - Semantic search across documentation"""
    try:
        from .knowledge_base import KnowledgeBase

        query = args.get("query")
        if not query:
            return [TextContent(type="text", text="Error: query parameter is required")]

        n_results = args.get("n_results", 5)

        kb = KnowledgeBase()

        # Check if knowledge base is populated
        stats = kb.get_stats()
        if stats["total_documents"] == 0:
            return [TextContent(
                type="text",
                text="""
⚠️ **Knowledge Base Not Initialized**

The documentation knowledge base is empty.

To populate it:
```bash
poetry run python -m opsmind.knowledge_base sync
```

This will sync all Confluence documentation into the vector store for semantic search.
                """
            )]

        # Search
        results = kb.search(query, n_results=n_results)

        if not results:
            return [TextContent(
                type="text",
                text=f"No relevant documentation found for: {query}"
            )]

        # Format response
        response_parts = [f"# Search Results: {query}\n"]
        response_parts.append(f"Found {len(results)} relevant documents:\n")

        for i, result in enumerate(results, 1):
            response_parts.append(f"\n## {i}. {result['title']}")
            response_parts.append(f"**Source:** {result['space_name']} Space")
            response_parts.append(f"**Relevance:** {result['relevance_score']:.1%}")
            response_parts.append(f"\n{result['content'][:400]}...")
            response_parts.append(f"\n[View Full Document]({result['url']})\n")
            response_parts.append("---\n")

        return [TextContent(type="text", text="\n".join(response_parts))]

    except Exception as e:
        logger.exception("Error in search_knowledge")
        return [TextContent(type="text", text=f"Error searching knowledge base: {str(e)}")]


async def handle_get_team_analytics(args: dict) -> list[TextContent]:
    """Handle get_team_analytics tool call - Team performance and usage analytics"""
    try:
        days = args.get("days", 30)

        logger.info(f"Generating team analytics for last {days} days")

        analytics = historical_store.get_team_analytics(days=days)

        # Format response
        response_parts = [f"# Team Analytics - Last {days} Days\n"]
        response_parts.append(f"**Report Generated:** {analytics['timestamp']}\n")

        # Interaction Statistics
        interaction_stats = analytics['interaction_stats']
        response_parts.append("\n## 📊 Tool Usage Statistics\n")
        response_parts.append(f"**Total Interactions:** {interaction_stats['total_interactions']}")
        response_parts.append(f"**Success Rate:** {interaction_stats['success_rate']:.1f}%")
        response_parts.append(f"**Average Execution Time:** {interaction_stats['avg_execution_time_ms']:.0f}ms\n")

        if interaction_stats['most_used_tools']:
            response_parts.append("\n### Most Used Tools\n")
            for i, tool in enumerate(interaction_stats['most_used_tools'][:5], 1):
                response_parts.append(
                    f"{i}. **{tool['tool']}**: {tool['count']} uses, "
                    f"{tool['avg_time_ms']:.0f}ms avg"
                )

        if interaction_stats['most_active_users']:
            response_parts.append("\n### Most Active Engineers\n")
            for i, user in enumerate(interaction_stats['most_active_users'][:5], 1):
                response_parts.append(f"{i}. **{user['user']}**: {user['interactions']} interactions")

        # Alert Statistics
        alert_stats = analytics['alert_stats']
        response_parts.append(f"\n## 🚨 Alert Statistics\n")
        response_parts.append(f"**Total Alerts:** {alert_stats['total_alerts']}")
        response_parts.append(f"**Affected Services:** {alert_stats['affected_services']}")
        response_parts.append(f"**Average Severity:** {alert_stats['avg_severity']:.1f}\n")

        # Shift Coverage
        shift_coverage = analytics['shift_coverage']
        response_parts.append(f"\n## 👥 Shift Coverage\n")
        response_parts.append(f"**Total Shifts:** {shift_coverage['total_shifts']}")
        response_parts.append(f"**Completed Shifts:** {shift_coverage['completed_shifts']}")
        response_parts.append(f"**Active Engineers:** {shift_coverage['unique_engineers']}\n")

        # Common Issues
        if analytics['common_issues']:
            response_parts.append("\n## 🔧 Most Common Issues\n")
            for i, issue in enumerate(analytics['common_issues'][:10], 1):
                response_parts.append(
                    f"{i}. **{issue['code']}** on {issue['service']}: {issue['count']} occurrences"
                )

        response_parts.append("\n---")
        response_parts.append("\n💡 **Tip:** Use this data for sprint retrospectives and continuous improvement.")

        return [TextContent(type="text", text="\n".join(response_parts))]

    except Exception as e:
        logger.exception("Error in get_team_analytics")
        return [TextContent(type="text", text=f"Error generating team analytics: {str(e)}")]


async def handle_get_shift_history(args: dict) -> list[TextContent]:
    """Handle get_shift_history tool call - Shift and handoff history"""
    try:
        engineer = args.get("engineer")
        days = args.get("days", 14)

        logger.info(f"Getting shift history for last {days} days")

        # Get shift history
        from datetime import datetime, timedelta
        start_date = datetime.now() - timedelta(days=days)

        shifts_df = historical_store.get_shift_history(
            engineer_name=engineer,
            start_date=start_date
        )

        # Get handoffs
        handoffs_df = historical_store.get_handoff_history(days=days)

        response_parts = [f"# Shift History - Last {days} Days\n"]

        if engineer:
            response_parts.append(f"**Engineer:** {engineer}\n")

        # Shift Summary
        response_parts.append(f"\n## 📅 Shifts ({len(shifts_df)} total)\n")

        if not shifts_df.empty:
            for _, shift in shifts_df.iterrows():
                status_emoji = "✅" if shift['status'] == 'completed' else "🔄"
                response_parts.append(
                    f"{status_emoji} **{shift['shift_id']}** - {shift['engineer_name']}\n"
                    f"   {shift['shift_start']} → {shift['shift_end']} ({shift['shift_type']})\n"
                    f"   Status: {shift['status']}"
                )
                if shift.get('handoff_notes'):
                    response_parts.append(f"   Notes: {shift['handoff_notes'][:100]}...")
                response_parts.append("")
        else:
            response_parts.append("No shifts found for this period.")

        # Handoff Summary
        response_parts.append(f"\n## 🔄 Shift Handoffs ({len(handoffs_df)} total)\n")

        if not handoffs_df.empty:
            for _, handoff in handoffs_df.iterrows():
                ai_badge = " 🤖" if handoff.get('ai_generated') else ""
                response_parts.append(
                    f"**{handoff['handoff_id']}**{ai_badge}\n"
                    f"   {handoff['from_engineer']} → {handoff['to_engineer']}\n"
                    f"   {handoff['handoff_time']}\n"
                    f"   Summary: {handoff['summary'][:150]}..."
                )
                if handoff.get('open_incidents'):
                    response_parts.append(f"   Open Incidents: {handoff['open_incidents']}")
                response_parts.append("")
        else:
            response_parts.append("No handoffs recorded for this period.")

        response_parts.append("\n---")
        response_parts.append("\n💡 **Tip:** Review past handoffs to learn best practices and avoid common issues.")

        return [TextContent(type="text", text="\n".join(response_parts))]

    except Exception as e:
        logger.exception("Error in get_shift_history")
        return [TextContent(type="text", text=f"Error retrieving shift history: {str(e)}")]


async def handle_get_incident_history(args: dict) -> list[TextContent]:
    """Handle get_incident_history tool call - Incident timeline and analysis"""
    try:
        incident_id = args.get("incident_id")
        days = args.get("days", 30)

        if incident_id:
            logger.info(f"Getting timeline for incident {incident_id}")

            timeline = historical_store.get_incident_timeline(incident_id)

            response_parts = [f"# Incident Timeline: {incident_id}\n"]

            if not timeline:
                return [TextContent(
                    type="text",
                    text=f"No timeline found for incident {incident_id}.\n\n"
                         f"💡 Tip: Incidents are logged when using tools during incident response."
                )]

            for event in timeline:
                event_emoji = {
                    'created': '🆕',
                    'escalated': '⬆️',
                    'resolved': '✅',
                    'update': '📝'
                }.get(event['event_type'], '•')

                response_parts.append(
                    f"\n{event_emoji} **{event['timestamp']}** - {event['event_type'].upper()}"
                )
                if event.get('engineer_name'):
                    response_parts.append(f"   Engineer: {event['engineer_name']}")
                response_parts.append(f"   {event['description']}")
                if event.get('tool_used'):
                    response_parts.append(f"   Tool used: `{event['tool_used']}`")
                if event.get('knowledge_base_refs'):
                    response_parts.append(f"   Docs consulted: {event['knowledge_base_refs']}")
                response_parts.append("")

        else:
            logger.info(f"Getting recent incidents for last {days} days")

            incidents = historical_store.get_recent_incidents(days=days)

            response_parts = [f"# Recent Incidents - Last {days} Days\n"]
            response_parts.append(f"**Total Incidents:** {len(incidents)}\n")

            if incidents:
                for incident_id, events in incidents.items():
                    first_event = events[0]
                    last_event = events[-1]

                    status = "✅ Resolved" if any(e['event_type'] == 'resolved' for e in events) else "🔄 Ongoing"

                    response_parts.append(f"\n### {incident_id} - {status}")
                    response_parts.append(f"   Created: {first_event['timestamp']}")
                    response_parts.append(f"   Description: {first_event['description'][:150]}...")
                    response_parts.append(f"   Events: {len(events)}")
                    if last_event['event_type'] == 'resolved':
                        response_parts.append(f"   Resolved: {last_event['timestamp']}")
                    response_parts.append("")
            else:
                response_parts.append("No incidents recorded for this period.")

        response_parts.append("\n---")
        response_parts.append("\n💡 **Tip:** Use incident history for post-mortems and knowledge base updates.")

        return [TextContent(type="text", text="\n".join(response_parts))]

    except Exception as e:
        logger.exception("Error in get_incident_history")
        return [TextContent(type="text", text=f"Error retrieving incident history: {str(e)}")]


async def handle_query_alert_context(args: dict) -> list[TextContent]:
    """Handle query_alert_context tool call - Query alert pattern intelligence"""
    try:
        from .alert_context import AlertContextManager

        query_type = args.get("query_type")
        if not query_type:
            return [TextContent(type="text", text="Error: query_type parameter is required")]

        acm = AlertContextManager()

        # Check if context is loaded
        stats = acm.get_summary_stats()
        if not stats.get('loaded'):
            return [TextContent(
                type="text",
                text="""
⚠️ **Alert Context Not Loaded**

The alert pattern intelligence database is not available.
This feature requires the alerts_context.yaml file.

**File Location:** opsmind/data/alerts_context.yaml

If you have alert pattern data, place it in the above location.
                """
            )]

        response_parts = []

        if query_type == "stats":
            # Show statistics
            response_parts.append("# Alert Context Statistics\n")
            response_parts.append(f"**Loaded:** {'Yes ✅' if stats['loaded'] else 'No ❌'}")
            response_parts.append(f"**Error Families:** {stats['error_families']}")
            response_parts.append(f"**High-Chatter Services:** {stats['high_chatter_services']}")
            response_parts.append(f"**Regions Covered:** {stats['regions_covered']}")
            response_parts.append(f"**Runbook Pointers:** {stats['runbook_pointers']}")

        elif query_type == "error_code":
            error_code = args.get("error_code")
            if not error_code:
                return [TextContent(type="text", text="Error: error_code parameter is required for error_code query")]

            info = acm.get_error_family(error_code)

            if info:
                response_parts.append(f"# Error Code: {error_code}\n")
                response_parts.append(f"**Description:** {info.get('description', 'N/A')}\n")
                response_parts.append(f"**Behavior:** {info.get('behavior', 'N/A')}\n")
                response_parts.append(f"**Risk Assessment:** {info.get('risk', 'N/A')}\n")
                response_parts.append("\n## Recommended Actions\n")
                actions = info.get('action', [])
                if actions:
                    for i, action in enumerate(actions, 1):
                        response_parts.append(f"{i}. {action}")
                else:
                    response_parts.append("No specific actions documented.")
            else:
                response_parts.append(f"❌ No information found for error code: {error_code}")
                response_parts.append(f"\nThis error code is not in the known pattern database.")

        elif query_type == "service":
            service = args.get("service")
            if not service:
                return [TextContent(type="text", text="Error: service parameter is required for service query")]

            info = acm.get_high_chatter_service(service_name=service)

            if info:
                response_parts.append(f"# High-Chatter Service: {service}\n")
                response_parts.append(f"**Host:** {info.get('host', 'N/A')}")
                response_parts.append(f"**Region:** {info.get('region', 'N/A')}")
                response_parts.append(f"**Alert Code:** {info.get('alert_code', 'N/A')}\n")
                response_parts.append(f"**Known Baseline:** {info.get('baseline', 'N/A')}")
                response_parts.append(f"**Action Threshold:** {info.get('action_threshold', 'N/A')}\n")
                response_parts.append("\n⚠️ **This service is known to generate high alert volumes.**")
                response_parts.append("Alert counts within baseline are expected noise.")
            else:
                response_parts.append(f"ℹ️ Service '{service}' is not in the high-chatter database.")
                response_parts.append(f"\nThis means it's not a known noisy service.")

        elif query_type == "region":
            region = args.get("region")
            if not region:
                return [TextContent(type="text", text="Error: region parameter is required for region query")]

            info = acm.get_region_insights(region)

            if info:
                response_parts.append(f"# Region Insights: {region}\n")

                response_parts.append("\n## Dominant Alert Patterns")
                dominant = info.get('dominant_alerts', [])
                if dominant:
                    for alert in dominant[:5]:
                        response_parts.append(f"- {alert}")
                else:
                    response_parts.append("No dominant patterns documented.")

                response_parts.append("\n## Observed Patterns")
                patterns = info.get('pattern', [])
                if patterns:
                    for pattern in patterns[:5]:
                        response_parts.append(f"- {pattern}")

                response_parts.append("\n## Tuning Recommendations")
                tuning = info.get('tuning_ideas', [])
                if tuning:
                    for idea in tuning[:5]:
                        response_parts.append(f"- {idea}")
            else:
                response_parts.append(f"❌ No insights found for region: {region}")
                response_parts.append(f"\nTry one of: PROD-LDN, PROD-NYC, PROD-SG, PROD-TOK")

        elif query_type == "triage":
            error_code = args.get("error_code")
            service = args.get("service")
            count = args.get("count", 1)
            region = args.get("region")
            consecutive_windows = args.get("consecutive_windows", 1)

            if not error_code or not service:
                return [TextContent(
                    type="text",
                    text="Error: error_code and service parameters are required for triage query"
                )]

            recommendation = acm.get_triage_recommendation(
                error_code=error_code,
                service=service,
                count=count,
                region=region,
                consecutive_windows=consecutive_windows
            )

            # Format triage output
            alert_summary = f"**Code:** {error_code} | **Service:** {service} | **Count:** {count} | **Region:** {region or 'N/A'}"
            if consecutive_windows > 1:
                alert_summary += f" | **Consecutive Windows:** {consecutive_windows}"

            formatted = acm.format_triage_output(recommendation, alert_summary)
            response_parts.append(formatted)

        else:
            return [TextContent(type="text", text=f"Unknown query_type: {query_type}")]

        return [TextContent(type="text", text="\n".join(response_parts))]

    except Exception as e:
        logger.exception("Error in query_alert_context")
        return [TextContent(type="text", text=f"Error querying alert context: {str(e)}")]


async def handle_shift_check(args: dict) -> list[TextContent]:
    """Handle shift_check tool call - Guided shift check procedure"""
    try:
        from .knowledge_base import KnowledgeBase

        shift_type = args.get("shift_type", "start")

        kb = KnowledgeBase()

        # Get relevant documentation for shift procedures
        relevant_docs = kb.get_relevant_context(
            f"shift {shift_type} procedure checklist handoff multi-dc data center troubleshooting",
            n_results=2
        )

        # Get actual monitoring URLs from vector store
        ny_urls = kb.search_monitoring_urls("monitoring", region="NY4", n_results=5)
        ld_urls = kb.search_monitoring_urls("monitoring", region="LD4", n_results=5)

        # Get server counts from inventory
        ny_servers = kb.search_inventory("servers", region="NY", n_results=100)
        ld_servers = kb.search_inventory("servers", region="LD4", n_results=100)

        # Build shift check procedure
        if shift_type == "start":
            procedure = f"""
# 🌅 Shift Start Checklist

{relevant_docs}

## Quick Access - Monitoring Dashboards

### New York (NY4) - ~{len(ny_servers)} servers
"""
            for url in ny_urls[:4]:
                procedure += f"- **{url['service_display']}**: {url['url']}\n"

            procedure += f"""
### London (LD4) - ~{len(ld_servers)} servers
"""
            for url in ld_urls[:4]:
                procedure += f"- **{url['service_display']}**: {url['url']}\n"

            procedure += """
## Standard Checks

### 1. ✅ Review Current Status
- [ ] Check #sre-alerts for active incidents
- [ ] Review overnight alert summary
- [ ] Check OpsGenie for open tickets

**MCP Commands:**
```
"Analyze alerts from the last 12 hours"
"Search OpsGenie for P1 incidents"
```

### 2. ✅ Verify System Health
- [ ] All production services responding
- [ ] No critical capacity issues
- [ ] Database replication healthy

**MCP Commands:**
```
"Check health of London infrastructure"
"Find MySQL databases in New York"
"Get Prometheus URL for London"
```

### 3. ✅ Check Key Infrastructure
"""

            # Add real server examples from inventory
            db_servers = kb.search_inventory("MySQL database", region="NY", n_results=3)
            if db_servers:
                procedure += "**NY Database Servers**:\n"
                for srv in db_servers[:3]:
                    procedure += f"- {srv['hostname']} - {srv['service']} ({srv['status']})\n"

            app_servers = kb.search_inventory("application server", region="LD4", n_results=3)
            if app_servers:
                procedure += "\n**LD4 Application Servers**:\n"
                for srv in app_servers[:3]:
                    procedure += f"- {srv['hostname']} - {srv['service'][:40]} ({srv['status']})\n"

            # Add time-based patterns from ops analysis
            procedure += """
### 4. ⏰ Current Time Risk Assessment
"""
            try:
                from .slack_ops_ingestion import SlackOpsIngestion
                current_hour = datetime.now().hour
                current_day = datetime.now().strftime("%A")

                # Peak incident data from our analysis
                peak_hours = {21: 89, 13: 49, 22: 47, 12: 44, 14: 39}
                peak_days = {"Friday": 162, "Thursday": 107, "Monday": 102}

                incidents_this_hour = peak_hours.get(current_hour, 0)
                incidents_this_day = peak_days.get(current_day, 50)

                risk_level = "NORMAL"
                if incidents_this_hour > 60:
                    risk_level = "HIGH"
                elif incidents_this_hour > 40:
                    risk_level = "ELEVATED"

                procedure += f"""
**Current Time**: {datetime.now().strftime('%H:%M %A')}
**Risk Level**: {risk_level}

- **Historical incidents at {current_hour:02d}:00 GMT**: {incidents_this_hour} (from pattern analysis)
- **{current_day} incident average**: {incidents_this_day} (from 6 months data)

"""
                if risk_level == "HIGH":
                    procedure += f"⚠️  **HIGH RISK WINDOW** - {current_hour:02d}:00 GMT is a peak incident time. Extra vigilance recommended.\n\n"
                elif risk_level == "ELEVATED":
                    procedure += f"⚠️  **ELEVATED RISK** - Above average incident frequency at this time.\n\n"

                if current_day == "Friday":
                    procedure += f"⚠️  **FRIDAY WARNING** - 28% of weekly incidents occur on Fridays. Monitor closely.\n\n"

                # Get recent shift updates
                ops_ing = SlackOpsIngestion()
                recent_shifts = ops_ing.search_ops_messages("Shift Update", n_results=3, message_type="handoff")

                if recent_shifts:
                    procedure += f"**Recent Shift Handoffs** (last 3):\n"
                    for shift in recent_shifts[:3]:
                        metadata = shift.get('metadata', {})
                        content = shift.get('content', '').split('] ', 1)[-1] if ']' in shift.get('content', '') else shift.get('content', '')
                        procedure += f"- [{metadata.get('timestamp', '')[:10]}] {content[:80]}...\n"
                    procedure += "\n"

            except Exception as e:
                logger.debug(f"Could not fetch time patterns: {e}")

            procedure += """
### 5. ✅ Communication
- [ ] Acknowledge shift start in Slack
- [ ] Review handoff notes from previous shift
- [ ] Confirm escalation contacts available

### 6. ✅ Prepare Tools
- [ ] VPN connected (required for monitoring dashboards)
- [ ] Access to Prometheus/Grafana confirmed
- [ ] MCP server operational

---

**💡 Tip:** Use vector store for instant lookups:
- "Find all backup servers"
- "Get Grafana dashboard for Singapore"
- "Search Confluence for database replication"

**Need Help?** Ask: "Show me the runbook for [service/issue]"
"""

        elif shift_type == "end":
            procedure = f"""
# 🌙 Shift End Checklist

{relevant_docs}

## Handoff Preparation

### 1. ✅ Document Your Shift
- [ ] List all incidents handled
- [ ] Note any ongoing investigations
- [ ] Document temporary fixes/workarounds

**Command:**
```
generate_digest
```

### 2. ✅ Status Summary
- [ ] All critical issues resolved or escalated?
- [ ] Any services in degraded state?
- [ ] Pending changes or deployments?

### 3. ✅ Create Handoff Notes
- [ ] What happened during shift
- [ ] What needs immediate attention
- [ ] What to monitor closely
- [ ] Any blockers or dependencies

### 4. ✅ Update Documentation
- [ ] Update runbooks if needed
- [ ] Document new issues/resolutions
- [ ] Add to incident knowledge base

### 5. ✅ Communication
- [ ] Post handoff summary in #sre-handoff
- [ ] Update Opsgenie notes
- [ ] Brief next shift engineer

---

**📝 Handoff Template:**
```
Shift: [Date/Time]
Region: [Your Region]
Status: [Green/Yellow/Red]

Key Events:
- [Event 1]
- [Event 2]

Action Items for Next Shift:
- [Item 1]
- [Item 2]

Ongoing Investigations:
- [Investigation 1]
```
"""

        else:  # handoff
            procedure = f"""
# 🔄 Shift Handoff Procedure

{relevant_docs}

## Handoff Checklist

### For Outgoing Engineer

1. **Prepare Summary:**
   - Generate digest: `generate_digest`
   - Review all alerts: `analyze_alerts`
   - Check documentation changes: `get_confluence_updates`

2. **Document Status:**
   - Active incidents
   - In-progress investigations
   - Pending tasks
   - Known issues

3. **Brief Incoming Engineer:**
   - Walk through current status
   - Highlight critical items
   - Share context on ongoing issues

### For Incoming Engineer

1. **Receive Handoff:**
   - Review handoff notes
   - Ask clarifying questions
   - Note critical items

2. **Verify Access:**
   - Systems accessible
   - Tools working
   - Communication channels active

3. **Begin Shift Start Checklist:**
   Run: `shift_check shift_type=start`

---

**🎯 Handoff Goals:**
- Complete knowledge transfer
- No information loss
- Clear action items
- Smooth transition
"""

        return [TextContent(type="text", text=procedure)]

    except Exception as e:
        logger.exception("Error in shift_check")
        return [TextContent(type="text", text=f"Error generating shift check: {str(e)}")]


@server.list_resources()
async def list_resources() -> list[str]:
    """
    List available data resources
    """
    return [
        "integral-sre://alerts",
        "integral-sre://incidents",
        "integral-sre://capacity",
        "integral-sre://config",
    ]


@server.read_resource()
async def read_resource(uri: str) -> str:
    """
    Read resource data
    """
    try:
        if uri == "integral-sre://alerts":
            alerts_df = pd.read_csv(get_data_path("alerts.csv"))
            return alerts_df.to_json(orient="records", indent=2)

        elif uri == "integral-sre://incidents":
            incidents_df = pd.read_csv(get_data_path("incidents.csv"))
            return incidents_df.to_json(orient="records", indent=2)

        elif uri == "integral-sre://capacity":
            capacity_df = pd.read_csv(get_data_path("capacity.csv"))
            return capacity_df.to_json(orient="records", indent=2)

        elif uri == "integral-sre://config":
            config = load_config()
            return json.dumps(config, indent=2)

        else:
            return f"Unknown resource: {uri}"

    except Exception as e:
        logger.exception(f"Error reading resource {uri}")
        return f"Error: {str(e)}"


@server.list_prompts()
async def list_prompts() -> list[dict]:
    """
    List available SRE prompt templates
    """
    return [
        {
            "name": "sre_agent",
            "description": "SRE Agent system prompt with operational guidelines",
        },
        {
            "name": "alert_analysis",
            "description": "Focused prompt for alert analysis and pattern detection",
        },
        {
            "name": "incident_triage",
            "description": "Structured prompt for incident triage and root cause analysis",
        },
    ]


@server.get_prompt()
async def get_prompt(name: str) -> str:
    """
    Get prompt template by name
    """
    if name == "sre_agent":
        return load_prompt_template()
    elif name == "alert_analysis":
        return """
You are analyzing operational alerts for the Integral Forex platform.
Focus on:
1. Identifying recurring patterns
2. Detecting anomalies
3. Correlating related alerts
4. Providing actionable recommendations

Be concise and prioritize business impact.
"""
    elif name == "incident_triage":
        return """
You are triaging incidents for SRE operations.
Analyze:
1. Incident severity and impact
2. Root cause patterns
3. Related alerts and services
4. Resolution progress

Provide clear next steps and escalation guidance if needed.
"""
    else:
        return f"Unknown prompt: {name}"


# ============================================================================
# Infrastructure-Aware Tool Handlers (SVN Integration)
# ============================================================================

async def handle_lookup_server_info(args: dict) -> list[TextContent]:
    """Handle lookup_server_info tool call - Parse hostname and query actual inventory"""
    from .infrastructure import HostnameParser, InfrastructureContext

    hostname = args.get("hostname", "")

    if not hostname:
        return [TextContent(
            type="text",
            text="Error: hostname is required"
        )]

    try:
        # Parse hostname using infrastructure knowledge
        server_info = HostnameParser.parse(hostname)
        env_info = InfrastructureContext.get_environment_info(hostname)

        # Query actual inventory for this server
        inventory_results = knowledge_base.search_inventory(hostname, n_results=10)

        # Find exact match
        inventory_data = None
        for result in inventory_results:
            if result['hostname'].lower() == hostname.lower():
                inventory_data = result
                break

        output = f"""
# Server Information: {hostname}

## Basic Info (from hostname pattern)
- **Description:** {server_info.full_description}
- **Environment:** {server_info.environment.value}
- **Location:** {server_info.location.value}
- **System Type:** {server_info.system_type}
- **Server Number:** {server_info.server_number or 'N/A'}
"""

        # Add inventory data if found
        if inventory_data:
            output += f"""
## Actual Inventory Data (from vector store)
- **Region:** {inventory_data['region']}
- **Service/Application:** {inventory_data['service']}
- **Status:** {inventory_data['status']}
- **Server Type:** {inventory_data['server_type']}
- **Service Category:** {inventory_data['service_category']}
- **Environment:** {inventory_data['environment']}
"""
        else:
            output += f"""
## Inventory Data
⚠️ Server not found in inventory database (may be new or decommissioned)
"""

        # Get monitoring URLs for this region
        region_code = server_info.location.value[:2].upper() + '4' if server_info.location.value != 'UAT' else 'UAT'
        monitoring_urls = knowledge_base.search_monitoring_urls(f'dashboards {region_code}', region=region_code, n_results=5)

        if monitoring_urls:
            output += f"""
## Monitoring Dashboards ({region_code})
"""
            for url_info in monitoring_urls[:4]:
                output += f"- **{url_info['service_display']}**: {url_info['url']}\n"

        output += f"""
## Operational Details
- **Production:** {'Yes ⚠️' if server_info.is_prod else 'No'}
- **Backup Server:** {'Yes' if server_info.is_backup else 'No'}
- **Alert Recipients:** {env_info['alert_recipients']}

## Standard Paths
- **Logs:** {env_info['standard_paths']['logs']}
- **Temp:** {env_info['standard_paths']['tmp']}
- **Scripts:** {env_info['standard_paths']['scripts']}
- **Config:** {env_info['standard_paths']['config']}

## Related Documentation
"""

        # Search Confluence for relevant docs
        doc_query = f"{server_info.system_type} {server_info.location.value} monitoring troubleshooting"
        conf_results = knowledge_base.search(doc_query, n_results=3)

        if conf_results:
            for doc in conf_results[:3]:
                output += f"- [{doc['title']}]({doc['url']}) - {doc['space_name']}\n"
        else:
            output += "- No specific documentation found (search Confluence for details)\n"

        # Add operational statistics from ops messages
        try:
            from .slack_ops_ingestion import SlackOpsIngestion
            ops_ing = SlackOpsIngestion()

            # Search for all mentions of this server
            ops_results = ops_ing.search_ops_messages(hostname, n_results=50)

            if ops_results:
                # Analyze the mentions
                restart_count = sum(1 for msg in ops_results if 'restart' in msg.get('content', '').lower())
                incident_count = sum(1 for msg in ops_results if msg.get('metadata', {}).get('message_type') == 'incident')
                deployment_count = sum(1 for msg in ops_results if msg.get('metadata', {}).get('message_type') == 'deployment')

                # Get most recent mention
                recent = ops_results[0] if ops_results else None
                last_mentioned = recent.get('metadata', {}).get('timestamp', '') if recent else ''

                # Calculate risk level
                risk_level = "LOW"
                if restart_count > 20:
                    risk_level = "CRITICAL"
                elif restart_count > 10:
                    risk_level = "HIGH"
                elif restart_count > 5:
                    risk_level = "MEDIUM"

                output += f"""
## 📊 Operational Statistics (Last 6 Months)

- **Total Mentions**: {len(ops_results)}
- **Restart Events**: {restart_count}
- **Incident Mentions**: {incident_count}
- **Deployment Related**: {deployment_count}
- **Last Discussed**: {last_mentioned[:10] if last_mentioned else 'Unknown'}
- **Risk Level**: {risk_level}

"""
                if risk_level in ["HIGH", "CRITICAL"]:
                    output += f"⚠️  **{risk_level} RISK**: This server has {restart_count} restart events - stability review recommended\n\n"

                # Show recent activity
                if recent:
                    clean_content = recent.get('content', '').split('] ', 1)[-1] if ']' in recent.get('content', '') else recent.get('content', '')
                    output += f"**Most Recent Activity** [{last_mentioned[:16]}]:\n{clean_content[:150]}...\n"

        except Exception as e:
            logger.debug(f"Could not fetch ops statistics: {e}")

        output += """
---

**Note:** Production servers require change management procedures before any modifications.

**💡 Use `search_ops_messages` to see complete operational history for this server**
"""

        return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error looking up server {hostname}: {e}")
        return [TextContent(
            type="text",
            text=f"Error looking up server: {str(e)}"
        )]


async def handle_find_operations_scripts(args: dict) -> list[TextContent]:
    """Handle find_operations_scripts tool call - Search SVN operations scripts"""
    from .infrastructure import ScriptCategory, InfrastructureContext

    error_code = args.get("error_code", "")
    system_type = args.get("system_type", "")
    search_query = args.get("search_query", "")

    try:
        output = []

        # If search query provided, search categories
        if search_query:
            results = ScriptCategory.search_categories(search_query)
            output.append(f"# Script Categories matching '{search_query}':\n")

            if results:
                for name, info in results:
                    output.append(f"## {name}")
                    output.append(f"- **Description:** {info['description']}")
                    output.append(f"- **Scripts:** {info['script_count']}")
                    output.append(f"- **Examples:** {', '.join(info['examples'][:3])}")
                    output.append("")
            else:
                output.append("No categories found matching your query.")

        # If error code/system type provided, get relevant scripts
        elif error_code or system_type:
            scripts = InfrastructureContext.get_relevant_scripts(error_code, system_type)
            output.append(f"# Relevant Operations Scripts\n")
            output.append(f"**Error Code:** {error_code or 'N/A'}")
            output.append(f"**System Type:** {system_type or 'N/A'}\n")

            output.append("## Recommended Scripts:\n")
            for script in scripts:
                output.append(f"### [{script['category']}] {script['script']}")
                output.append(f"{script['description']}")
                output.append(f"**Path:** `/integral/ops/scripts/{script['category']}/{script['script']}`")
                output.append("")

            output.append("---")
            output.append("\n**Usage:** Scripts are located in SVN at `/integral/ops/scripts/`")
            output.append("**Note:** Always check environment before running scripts (PROD/DEMO/UAT)")

        else:
            # List all categories
            output.append("# All Script Categories\n")
            output.append("*Use search_query to find specific categories*\n")

            categories = ScriptCategory.list_categories()
            for cat in categories[:15]:  # Limit for token efficiency
                info = ScriptCategory.get_category_info(cat)
                output.append(f"- **{cat}** ({info['script_count']} scripts): {info['description']}")

            if len(categories) > 15:
                output.append(f"\n... and {len(categories) - 15} more categories")

        return [TextContent(type="text", text='\n'.join(output))]

    except Exception as e:
        logger.error(f"Error finding operations scripts: {e}")
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


async def handle_get_affected_servers(args: dict) -> list[TextContent]:
    """Handle get_affected_servers tool call - Get servers affected by service using actual inventory"""
    from .infrastructure import InfrastructureContext, HostnameParser

    service_name = args.get("service_name", "")

    if not service_name:
        return [TextContent(
            type="text",
            text="Error: service_name is required"
        )]

    try:
        # First try to get from infrastructure context (SVN-based knowledge)
        affected_servers_svn = InfrastructureContext.get_affected_servers(service_name)

        # Also query actual inventory for this service
        inventory_matches = knowledge_base.search_inventory(service_name, n_results=100)

        output = [f"# Affected Servers for {service_name}\n"]
        output.append(f"**Service:** {service_name}")
        output.append(f"**Data Sources:** SVN infrastructure knowledge + Real inventory\n")

        # Combine and deduplicate servers
        all_servers = {}

        # Add SVN-based servers
        for server in affected_servers_svn:
            info = HostnameParser.parse(server)
            all_servers[server] = {
                'hostname': server,
                'source': 'SVN',
                'environment': info.environment.value,
                'location': info.location.value,
                'system_type': info.system_type,
                'is_prod': info.is_prod,
                'status': 'Unknown',
                'service': service_name
            }

        # Add/update with inventory data
        for inv in inventory_matches:
            hostname = inv['hostname']
            if hostname in all_servers:
                # Update with real inventory data
                all_servers[hostname].update({
                    'source': 'SVN + Inventory',
                    'status': inv['status'],
                    'service': inv['service'],
                    'region': inv['region']
                })
            else:
                # Add new server found in inventory
                all_servers[hostname] = {
                    'hostname': hostname,
                    'source': 'Inventory',
                    'region': inv['region'],
                    'environment': inv['environment'],
                    'status': inv['status'],
                    'service': inv['service'],
                    'server_type': inv['server_type'],
                    'is_prod': 'pp' in hostname.lower() or 'lp' in hostname.lower()
                }

        # Group by environment
        prod_servers = [s for s in all_servers.values() if s.get('is_prod', False)]
        non_prod_servers = [s for s in all_servers.values() if not s.get('is_prod', False)]

        # Production servers
        if prod_servers:
            output.append("## ⚠️ Production Servers\n")
            for srv in sorted(prod_servers, key=lambda x: x['hostname'])[:15]:
                region = srv.get('region', srv.get('location', 'Unknown'))
                status = srv.get('status', 'Unknown')
                status_emoji = '✅' if status == 'RUNNING' else '⚠️'
                output.append(f"- **{srv['hostname']}** [{region}] - {srv.get('service', 'N/A')[:40]} {status_emoji} {status}")

            if len(prod_servers) > 15:
                output.append(f"- ... and {len(prod_servers) - 15} more production servers")
            output.append("")

        # Non-production servers
        if non_prod_servers:
            output.append("## Non-Production Servers\n")
            for srv in sorted(non_prod_servers, key=lambda x: x['hostname'])[:10]:
                region = srv.get('region', srv.get('environment', 'Unknown'))
                status = srv.get('status', 'Unknown')
                output.append(f"- **{srv['hostname']}** [{region}] - {srv.get('service', 'N/A')[:40]} ({status})")

            if len(non_prod_servers) > 10:
                output.append(f"- ... and {len(non_prod_servers) - 10} more non-production servers")

        # Summary
        output.append("\n---")
        output.append(f"\n**Summary:**")
        output.append(f"- Total Servers: {len(all_servers)}")
        output.append(f"- Production: {len(prod_servers)} ⚠️")
        output.append(f"- Non-Production: {len(non_prod_servers)}")
        output.append(f"- Data Sources: SVN ({len(affected_servers_svn)}) + Inventory ({len(inventory_matches)})")

        # Get relevant monitoring URLs
        if prod_servers:
            sample_server = prod_servers[0]
            region_code = sample_server.get('region', 'NY4')
            if region_code in ['NY', 'LD4', 'TY3', 'SG']:
                region_code = region_code + '4' if region_code != 'LD4' else region_code

            mon_urls = knowledge_base.search_monitoring_urls(f'monitoring {region_code}', region=region_code, n_results=3)
            if mon_urls:
                output.append(f"\n**Monitoring Dashboards ({region_code}):**")
                for url_info in mon_urls[:3]:
                    output.append(f"- {url_info['service_display']}: {url_info['url']}")

        # Related documentation
        doc_results = knowledge_base.search(f"{service_name} troubleshooting alerts", n_results=2)
        if doc_results:
            output.append(f"\n**Related Documentation:**")
            for doc in doc_results:
                output.append(f"- [{doc['title'][:60]}...]({doc['url']})")

        output.append("\n---")
        output.append("\n**⚠️ Impact Analysis:** Changes to this service affect **all servers above**. Follow change management procedures.")

        return [TextContent(type="text", text='\n'.join(output))]

    except Exception as e:
        logger.error(f"Error getting affected servers for {service_name}: {e}")
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


# ============================================================================
# Infrastructure Monitoring Tool Handlers
# ============================================================================

async def handle_check_server_health(args: dict) -> list[TextContent]:
    """Handle check_server_health tool call - Comprehensive infrastructure monitoring"""
    server = args.get("server", "")
    server_type_str = args.get("server_type", "")

    if not server or not server_type_str:
        return [TextContent(
            type="text",
            text="Error: server and server_type are required"
        )]

    try:
        # Map string to enum
        server_type = ServerType(server_type_str)

        # Perform comprehensive check
        results = infra_monitor.comprehensive_server_check(server, server_type)

        # Format output
        output = f"""
# Infrastructure Health Check: {server}

**Server Type:** {results['server_type']}
**Overall Status:** {results['overall_status']}
**Critical Alerts:** {results['critical_count']}
**Warnings:** {results['warning_count']}

---

## Disk Usage

"""
        for check in results['checks']['disk_usage']:
            output += f"- {check['message']}\n"

        output += "\n## Disk I/O Performance\n\n"
        for check in results['checks']['disk_iops']:
            output += f"- {check['message']}\n"

        if results['checks']['cpu']:
            output += f"\n## CPU\n\n- {results['checks']['cpu']['message']}\n"

        if results['checks']['memory']:
            output += f"\n## Memory\n\n- {results['checks']['memory']['message']}\n"

        if results['checks']['swap']:
            output += f"\n## Swap\n\n- {results['checks']['swap']['message']}\n"

        output += "\n---\n\n**Metrics Source:** Prometheus\n"

        # Add historical context from ops messages
        try:
            from .slack_ops_ingestion import SlackOpsIngestion
            ops_ing = SlackOpsIngestion()

            # Search for mentions of this server
            ops_results = ops_ing.search_ops_messages(f"{server} restart incident error", n_results=20)

            if ops_results:
                # Count restarts and incidents
                restart_count = sum(1 for msg in ops_results if 'restart' in msg.get('content', '').lower())
                incident_count = sum(1 for msg in ops_results if msg.get('metadata', {}).get('message_type') == 'incident')

                output += f"\n## 📜 Historical Context (from Ops Channel)\n\n"
                output += f"- **Total mentions**: {len(ops_results)} in last 6 months\n"
                output += f"- **Restart events**: {restart_count}\n"
                output += f"- **Incident mentions**: {incident_count}\n"

                if restart_count > 10:
                    output += f"\n⚠️  **HIGH restart frequency** - {restart_count} restarts suggests stability issues\n"

                # Show most recent mention
                if ops_results:
                    recent = ops_results[0]
                    metadata = recent.get('metadata', {})
                    content = recent.get('content', '')
                    clean_content = content.split('] ', 1)[-1] if ']' in content else content

                    output += f"\n**Most recent mention** [{metadata.get('timestamp', 'N/A')[:10]}]:\n"
                    output += f"{clean_content[:150]}...\n"
        except Exception as e:
            logger.debug(f"Could not fetch ops context: {e}")

        output += "\n---\n\n**💡 Use `search_ops_messages` for complete server history**\n"

        return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error checking server health for {server}: {e}")
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


async def handle_check_jboss_health(args: dict) -> list[TextContent]:
    """Handle check_jboss_health tool call - JBoss/JVM monitoring"""
    server = args.get("server", "")

    if not server:
        return [TextContent(
            type="text",
            text="Error: server is required"
        )]

    try:
        # Perform JBoss health check
        results = jboss_monitor.comprehensive_jboss_check(server)

        # Format output
        output = f"""
# JBoss/JVM Health Check: {server}

**Overall Status:** {results['overall_status']}
**Critical Alerts:** {results['critical_count']}
**Warnings:** {results['warning_count']}

---

## Heap Memory

"""
        for check in results['checks']['heap']:
            output += f"- {check['message']}\n"

        output += "\n## Garbage Collection\n\n"
        for check in results['checks']['gc']:
            output += f"- {check['message']}\n"

        output += "\n## Thread Pools\n\n"
        for check in results['checks']['thread_pools']:
            output += f"- {check['message']}\n"

        output += "\n## Connection Pools\n\n"
        for check in results['checks']['connection_pools']:
            output += f"- {check['message']}\n"

        output += "\n## Cache Performance\n\n"
        for check in results['checks']['caches']:
            output += f"- {check['message']}\n"

        if results['checks']['deadlocks']:
            output += f"\n## Thread Deadlocks\n\n- {results['checks']['deadlocks']['message']}\n"

        output += "\n---\n\n**Metrics Source:** Prometheus JVM Exporter\n"

        return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error checking JBoss health for {server}: {e}")
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


async def handle_check_database_health(args: dict) -> list[TextContent]:
    """Handle check_database_health tool call - Database monitoring"""
    server = args.get("server", "")
    is_master = args.get("is_master", False)
    replica_type = args.get("replica_type", "cross_region")

    if not server:
        return [TextContent(
            type="text",
            text="Error: server is required"
        )]

    try:
        # Perform database health check
        results = db_monitor.comprehensive_database_check(server, is_master, replica_type)

        # Format output
        output = f"""
# Database Health Check: {server}

**Database Role:** {'Master' if results['is_master'] else 'Replica'}
**Overall Status:** {results['overall_status']}
**Critical Alerts:** {results['critical_count']}
**Warnings:** {results['warning_count']}

---

"""
        if not is_master and results['checks']['replication']:
            output += f"## Replication\n\n- {results['checks']['replication']['message']}\n\n"

        output += "## Query Performance\n\n"
        for check in results['checks']['query_performance']:
            output += f"- {check['message']}\n"

        output += "\n## Connections\n\n"
        for check in results['checks']['connections']:
            output += f"- {check['message']}\n"

        output += "\n## InnoDB Performance\n\n"
        for check in results['checks']['innodb']:
            output += f"- {check['message']}\n"

        output += "\n---\n\n**Metrics Source:** Prometheus mysqld_exporter\n"

        return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error checking database health for {server}: {e}")
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


async def handle_check_haproxy_health(args: dict) -> list[TextContent]:
    """Handle check_haproxy_health tool call - HAProxy monitoring"""
    region = args.get("region", "")

    if not region:
        return [TextContent(
            type="text",
            text="Error: region is required"
        )]

    try:
        # Perform HAProxy health check
        results = haproxy_monitor.comprehensive_haproxy_check(region)

        # Format output
        output = f"""
# HAProxy Health Check: {region}

**Overall Status:** {results['overall_status']}
**Critical Alerts:** {results['critical_count']}
**Warnings:** {results['warning_count']}

---

## Backend Status

"""
        for check in results['checks']['backend_status']:
            output += f"- {check['message']}\n"

        if results['checks']['session_utilization']:
            output += f"\n## Session Utilization\n\n- {results['checks']['session_utilization']['message']}\n"

        output += "\n---\n\n**Metrics Source:** Prometheus HAProxy Exporter\n"
        output += f"\n**Multiple HAProxy Instances:**"
        output += f"\n- {region}-haproxy-1 (Primary FXI frontend)"
        output += f"\n- {region}-haproxy-2 (CLOB frontend)"
        output += f"\n- {region}-haproxy-db (Database connection pool)"

        return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error checking HAProxy health for {region}: {e}")
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


async def handle_check_messaging_health(args: dict) -> list[TextContent]:
    """Handle check_messaging_health tool call - Messaging infrastructure monitoring"""
    region = args.get("region", "")

    if not region:
        return [TextContent(
            type="text",
            text="Error: region is required"
        )]

    try:
        # Perform messaging health check
        results = messaging_monitor.comprehensive_messaging_check(region)

        # Format output
        output = f"""
# Messaging Infrastructure Health: {region}

**Overall Status:** {results['overall_status']}
**Critical Alerts:** {results['critical_count']}
**Warnings:** {results['warning_count']}

---

## IBM MQ Series

"""
        if results['checks']['mq_dlq']:
            output += f"### Dead Letter Queue\n\n- {results['checks']['mq_dlq']['message']}\n\n"

        output += "### Queue Depths\n\n"
        for check in results['checks']['mq_queues']:
            output += f"- **{check['queue']}:** {check['message']}\n"

        output += "\n## RabbitMQ\n\n### Alarms\n\n"
        for check in results['checks']['rabbitmq_alarms']:
            output += f"- {check['message']}\n"

        output += "\n---\n\n**Metrics Source:** Prometheus (MQ Series + RabbitMQ Exporters)\n"
        output += f"\n**Queue Managers:** QMGR.{region}.FXI.01, QMGR.{region}.FXI.02, QMGR.{region}.CLOB.01"
        output += f"\n**RabbitMQ Cluster:** rabbit@rmq-{region.lower()}-01/02"

        return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error checking messaging health for {region}: {e}")
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


# ============================================================================
# SSH Remote Access Tool Handlers
# ============================================================================

async def handle_test_ssh_connection(args: dict) -> list[TextContent]:
    """Handle test_ssh_connection tool call - Test SSH connectivity"""
    target_host = args.get("target_host", "")

    if not target_host:
        return [TextContent(
            type="text",
            text="Error: target_host is required"
        )]

    try:
        logger.info(f"Testing SSH connection to {target_host}")

        # Test SSH connectivity
        success = ssh_helper.test_connection(target_host)

        if success:
            # Get additional info
            load_avg = ssh_helper.get_load_average(target_host)
            mem_info = ssh_helper.get_memory_info(target_host)

            output = f"""
# SSH Connection Test: {target_host}

**Status:** ✅ SUCCESS

SSH connection successful through jump hosts:
- Gateway: {os.getenv('SSH_GATEWAY_HOST', 'GATEWAY_HOST')}:{os.getenv('SSH_GATEWAY_PORT', '2222')}
- Backup: {os.getenv('SSH_BACKUP_HOST', 'backup')}
- Target: {target_host}

## Server Quick Check

"""
            if load_avg:
                output += f"**Load Average:** {load_avg['load_1min']}, {load_avg['load_5min']}, {load_avg['load_15min']}\n"

            if mem_info:
                output += f"**Memory Usage:** {mem_info['used_percent']}% ({mem_info['used_mb']}MB / {mem_info['total_mb']}MB)\n"

            output += "\n---\n\n**Note:** You can now use remote monitoring and command execution tools for this server."

            return [TextContent(type="text", text=output.strip())]
        else:
            output = f"""
# SSH Connection Test: {target_host}

**Status:** 🔴 FAILED

Unable to establish SSH connection to {target_host}.

## Troubleshooting Steps:

1. **Verify VPN Connection:**
   - Ensure you are connected to the corporate VPN

2. **Check Gateway Access:**
   - Test: ssh -p 2222 {os.getenv('SSH_GATEWAY_USER', 'aguileras')}@{os.getenv('SSH_GATEWAY_HOST', 'GATEWAY_HOST')}

3. **Verify Server Name:**
   - Ensure hostname is correct (e.g., ppfxidb1, npfxiapp2, spfxiclob5)

4. **Check sshpass Installation:**
   - Required for automated password authentication
   - Install: sudo apt-get install sshpass (Ubuntu/Debian) or brew install sshpass (macOS)

5. **Verify Environment Variables:**
   - SSH_GATEWAY_HOST, SSH_GATEWAY_PASSWORD, SSH_BACKUP_HOST must be set in .env
"""

            return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error testing SSH connection to {target_host}: {e}")
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


async def handle_execute_remote_command(args: dict) -> list[TextContent]:
    """Handle execute_remote_command tool call - Execute commands on remote servers"""
    target_host = args.get("target_host", "")
    command = args.get("command", "")
    timeout = args.get("timeout", 30)

    if not target_host or not command:
        return [TextContent(
            type="text",
            text="Error: target_host and command are required"
        )]

    try:
        logger.info(f"Executing command on {target_host}: {command}")

        # Execute command through SSH
        result = ssh_helper.execute_command(target_host, command, timeout=timeout)

        output = f"""
# Remote Command Execution: {target_host}

**Command:** `{command}`
**Exit Code:** {result['exit_code']}
**Status:** {'✅ SUCCESS' if result['success'] else '🔴 FAILED'}

---

## Output

"""

        if result['stdout']:
            output += f"```\n{result['stdout']}\n```\n"
        else:
            output += "*No output*\n"

        if result['stderr']:
            output += f"\n## Errors\n\n```\n{result['stderr']}\n```\n"

        output += f"\n---\n\n**Executed through:** Gateway → Backup → {target_host} (as root)"

        return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error executing command on {target_host}: {e}")
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


async def handle_tail_remote_log(args: dict) -> list[TextContent]:
    """Handle tail_remote_log tool call - Tail log files from remote servers"""
    target_host = args.get("target_host", "")
    log_path = args.get("log_path", "")
    lines = args.get("lines", 50)

    if not target_host or not log_path:
        return [TextContent(
            type="text",
            text="Error: target_host and log_path are required"
        )]

    try:
        logger.info(f"Tailing log on {target_host}: {log_path} (last {lines} lines)")

        # Tail log file
        log_content = ssh_helper.tail_log(target_host, log_path, lines=lines)

        if log_content:
            output = f"""
# Remote Log Tail: {target_host}

**Log File:** `{log_path}`
**Lines:** Last {lines} lines

---

```
{log_content}
```

---

**Note:** Use `grep` patterns in execute_remote_command for filtered log searches.
**Example:** `tail -1000 {log_path} | grep ERROR`
"""

            return [TextContent(type="text", text=output.strip())]
        else:
            output = f"""
# Remote Log Tail: {target_host}

**Log File:** `{log_path}`
**Status:** 🔴 FAILED

Could not read log file. Possible reasons:
- File does not exist
- Insufficient permissions
- SSH connection failed

Try using execute_remote_command to check:
```
ls -la {log_path}
```
"""

            return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error tailing log on {target_host}: {e}")
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


async def handle_get_monitoring_urls(args: dict) -> list[TextContent]:
    """Handle get_monitoring_urls tool call - Get monitoring dashboard URLs"""
    region = args.get("region")
    service = args.get("service")
    check_accessibility = args.get("check_accessibility", False)

    try:
        logger.info(f"Fetching monitoring URLs - region: {region}, service: {service}, check: {check_accessibility}")

        # Get URLs using the monitoring_urls module
        result = get_monitoring_urls(
            region=region,
            service=service,
            check_accessibility=check_accessibility
        )

        return [TextContent(type="text", text=result)]

    except Exception as e:
        logger.error(f"Error fetching monitoring URLs: {e}")
        return [TextContent(
            type="text",
            text=f"Error fetching monitoring URLs: {str(e)}"
        )]


async def handle_ingest_opsgenie_data(args: dict) -> list[TextContent]:
    """Handle ingest_opsgenie_data tool call - Sync OpsGenie data to vector store"""
    hours = args.get("hours", 24)
    priority = args.get("priority")
    query = args.get("query")

    try:
        logger.info(f"Ingesting OpsGenie data - hours: {hours}, priority: {priority}, query: {query}")

        # Sync from OpsGenie
        result = knowledge_base.sync_from_opsgenie(
            hours=hours,
            query=query,
            priority=priority
        )

        if result["status"] == "error":
            output = f"""
# OpsGenie Data Ingestion Failed

**Error:** {result.get('error', 'Unknown error')}

**Note:** Ensure OPSGENIE_API_KEY environment variable is set.
"""
            return [TextContent(type="text", text=output.strip())]

        output = f"""
# OpsGenie Data Ingestion Complete

**Status:** ✅ Success
**Total Items Synced:** {result['synced_count']}
**Alerts:** {result.get('alerts_count', 0)}
**Incidents:** {result.get('incidents_count', 0)}
**Timestamp:** {result['timestamp']}

**Time Range:** Last {hours} hours
{f'**Priority Filter:** {priority}' if priority else ''}
{f'**Query Filter:** {query}' if query else ''}

Data has been indexed in the vector store and is now searchable using `search_opsgenie`.

**Next Steps:**
- Use `search_opsgenie` to find relevant incidents
- Example: "Search OpsGenie for database errors"
"""

        return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error ingesting OpsGenie data: {e}")
        return [TextContent(
            type="text",
            text=f"Error ingesting OpsGenie data: {str(e)}"
        )]


async def handle_search_opsgenie(args: dict) -> list[TextContent]:
    """Handle search_opsgenie tool call - Search OpsGenie vector store"""
    query = args.get("query", "")
    n_results = args.get("n_results", 10)
    priority = args.get("priority")

    if not query:
        return [TextContent(
            type="text",
            text="Error: query parameter is required"
        )]

    try:
        logger.info(f"Searching OpsGenie data - query: {query}, n_results: {n_results}")

        # Build filters
        filters = {}
        if priority:
            filters["priority"] = priority

        # Search vector store
        results = knowledge_base.search_opsgenie(
            query=query,
            n_results=n_results,
            filters=filters if filters else None
        )

        if not results:
            output = f"""
# OpsGenie Search Results

**Query:** {query}
**Results:** No matches found

**Possible reasons:**
- No OpsGenie data has been ingested yet (run `ingest_opsgenie_data` first)
- Query doesn't match any historical incidents
- Try broadening your search terms

**Tip:** Run `ingest_opsgenie_data` to populate the vector store.
"""
            return [TextContent(type="text", text=output.strip())]

        # Format results
        output = [f"# OpsGenie Search Results\n"]
        output.append(f"**Query:** {query}")
        output.append(f"**Results:** {len(results)}\n")
        output.append("---\n")

        for i, result in enumerate(results, 1):
            priority_emoji = {
                "P1": "🔴",
                "P2": "🟠",
                "P3": "🟡",
                "P4": "🟢",
                "P5": "⚪"
            }.get(result.get("priority", "P3"), "⚪")

            status_emoji = {
                "open": "🔓",
                "closed": "🔒",
                "resolved": "✅"
            }.get(result.get("status", "unknown").lower(), "❓")

            output.append(f"## {i}. {priority_emoji} {result.get('message', 'No message')[:100]}")
            output.append(f"**Type:** {result.get('type', 'unknown').title()} | **Priority:** {result.get('priority', 'P3')} | **Status:** {status_emoji} {result.get('status', 'unknown')}")
            output.append(f"**ID:** {result.get('id', 'N/A')}")
            output.append(f"**Created:** {result.get('created_at', 'N/A')}")

            if result.get('source'):
                output.append(f"**Source:** {result['source']}")

            if result.get('tags'):
                output.append(f"**Tags:** {result['tags']}")

            relevance = result.get('relevance_score', 0)
            output.append(f"**Relevance:** {relevance:.2%}" if relevance else "")

            output.append(f"\n**Content Preview:**\n```\n{result.get('content', '')[:300]}...\n```\n")
            output.append("---\n")

        return [TextContent(type="text", text="\n".join(output))]

    except Exception as e:
        logger.error(f"Error searching OpsGenie data: {e}")
        return [TextContent(
            type="text",
            text=f"Error searching OpsGenie data: {str(e)}"
        )]


async def handle_ingest_monitoring_urls(args: dict) -> list[TextContent]:
    """Handle ingest_monitoring_urls tool call - Sync monitoring URLs to vector store"""
    try:
        logger.info("Ingesting monitoring URLs to vector store")

        # Sync monitoring URLs
        result = knowledge_base.sync_monitoring_urls()

        if result["status"] == "error":
            output = f"""
# Monitoring URLs Ingestion Failed

**Error:** {result.get('error', 'Unknown error')}
"""
            return [TextContent(type="text", text=output.strip())]

        output = f"""
# Monitoring URLs Ingestion Complete

**Status:** ✅ Success
**Total Entries:** {result['synced_count']}
**Regions:** {result['regions']}
**Operations Tools:** {result['operations_tools']}
**Timestamp:** {result['timestamp']}

**Indexed Services:**
- Regional monitoring dashboards (Prometheus, Grafana, Kong, Consul, etc.)
- Operations tools (Data Server, Jenkins, Nagios, Wazuh, etc.)

All monitoring URLs have been indexed in the vector store and are now searchable using `search_monitoring_urls_kb`.

**Example Searches:**
- "Find Prometheus in London"
- "Grafana dashboards for production"
- "Jenkins CI/CD URLs"
"""

        return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error ingesting monitoring URLs: {e}")
        return [TextContent(
            type="text",
            text=f"Error ingesting monitoring URLs: {str(e)}"
        )]


async def handle_search_monitoring_urls_kb(args: dict) -> list[TextContent]:
    """Handle search_monitoring_urls_kb tool call - Search monitoring URLs vector store"""
    query = args.get("query", "")
    region = args.get("region")
    n_results = args.get("n_results", 5)

    if not query:
        return [TextContent(
            type="text",
            text="Error: query parameter is required"
        )]

    try:
        logger.info(f"Searching monitoring URLs - query: {query}, region: {region}")

        # Search vector store
        results = knowledge_base.search_monitoring_urls(
            query=query,
            n_results=n_results,
            region=region
        )

        if not results:
            output = f"""
# Monitoring URLs Search Results

**Query:** {query}
{f'**Region Filter:** {region}' if region else ''}
**Results:** No matches found

**Possible reasons:**
- No monitoring URLs have been ingested yet (run `ingest_monitoring_urls` first)
- Query doesn't match any monitoring services
- Try broadening your search terms

**Tip:** Run `ingest_monitoring_urls` to populate the vector store.
"""
            return [TextContent(type="text", text=output.strip())]

        # Format results
        output = [f"# Monitoring URLs Search Results\n"]
        output.append(f"**Query:** {query}")
        if region:
            output.append(f"**Region Filter:** {region}")
        output.append(f"**Results:** {len(results)}\n")
        output.append("---\n")

        for i, result in enumerate(results, 1):
            region_display = result.get("region_name") or result.get("region", "Global")
            category = result.get("category", "unknown")

            category_emoji = {
                "regional_monitoring": "🌐",
                "operations_tools": "🔧"
            }.get(category, "📊")

            output.append(f"## {i}. {category_emoji} {result.get('service_display', 'Unknown Service')}")
            output.append(f"**Region:** {region_display} | **Category:** {category.replace('_', ' ').title()}")
            output.append(f"**URL:** `{result.get('url', 'N/A')}`")

            relevance = result.get('relevance_score', 0)
            if relevance:
                output.append(f"**Relevance:** {relevance:.2%}")

            # Add content preview
            content = result.get('content', '')
            if content:
                # Extract purpose from content
                lines = content.split('\n')
                purpose_line = [line for line in lines if line.startswith('Purpose:')]
                if purpose_line:
                    output.append(f"{purpose_line[0]}")

            output.append("")
            output.append("---\n")

        return [TextContent(type="text", text="\n".join(output))]

    except Exception as e:
        logger.error(f"Error searching monitoring URLs: {e}")
        return [TextContent(
            type="text",
            text=f"Error searching monitoring URLs: {str(e)}"
        )]


async def handle_execute_on_inventory(args: dict) -> list[TextContent]:
    """Handle execute_on_inventory tool call - Search inventory and execute commands on matching servers"""
    query = args.get("query", "")
    command = args.get("command", "")
    region = args.get("region")
    max_servers = args.get("max_servers", 5)
    timeout = args.get("timeout", 30)

    if not query or not command:
        return [TextContent(
            type="text",
            text="Error: query and command parameters are required"
        )]

    try:
        logger.info(f"Executing on inventory - query: {query}, command: {command}, max: {max_servers}")

        # Search inventory
        results = knowledge_base.search_inventory(
            query=query,
            n_results=max_servers,
            region=region
        )

        if not results:
            output = f"""
# Execute on Inventory - No Servers Found

**Query:** {query}
{f'**Region Filter:** {region}' if region else ''}
**Results:** No matching servers found

**Suggestions:**
- Try broadening your search query
- Check if the region filter is correct
- Verify servers exist in the inventory

**Tip:** Use `search_monitoring_urls_kb` or check the runbook for server lists.
"""
            return [TextContent(type="text", text=output.strip())]

        # Check SSH availability
        if not ssh_helper.config.gateway_password:
            output = f"""
# Execute on Inventory - SSH Not Configured

**Query:** {query}
**Matching Servers:** {len(results)} found
**Command:** `{command}`

**SSH Configuration Required:**
SSH Gateway password is not set. Configure `SSH_GATEWAY_PASSWORD` in your `.env` file.

**Matched Servers (would execute on):**
"""
            for i, result in enumerate(results[:max_servers], 1):
                output += f"\n{i}. **{result['hostname']}** ({result['service']}) [{result['region']}] - {result['status']}"

            output += f"""

**To enable SSH execution:**
1. Add to `.env`: `SSH_GATEWAY_PASSWORD=your_password`
2. Restart the MCP server
3. Re-run this command
"""
            return [TextContent(type="text", text=output.strip())]

        # Execute commands on servers
        output = [f"# Execute on Inventory Results\n"]
        output.append(f"**Query:** {query}")
        if region:
            output.append(f"**Region Filter:** {region}")
        output.append(f"**Command:** `{command}`")
        output.append(f"**Servers:** {len(results)} matched, executing on {min(len(results), max_servers)}\n")
        output.append("---\n")

        success_count = 0
        fail_count = 0

        for i, result in enumerate(results[:max_servers], 1):
            hostname = result['hostname']
            service = result['service']
            srv_region = result['region']

            output.append(f"## {i}. {hostname} ({service}) [{srv_region}]")

            try:
                # Execute command via SSH
                ssh_result = ssh_helper.execute_command(hostname, command, timeout=timeout)

                if ssh_result['success']:
                    success_count += 1
                    output.append(f"**Status:** ✅ Success (exit code: {ssh_result['exit_code']})")

                    if ssh_result['stdout']:
                        output.append(f"\n**Output:**\n```\n{ssh_result['stdout'][:500]}\n```")
                    else:
                        output.append("**Output:** (empty)")
                else:
                    fail_count += 1
                    output.append(f"**Status:** ❌ Failed (exit code: {ssh_result['exit_code']})")

                    if ssh_result['stderr']:
                        output.append(f"\n**Error:**\n```\n{ssh_result['stderr'][:300]}\n```")

            except Exception as e:
                fail_count += 1
                output.append(f"**Status:** ❌ Exception")
                output.append(f"**Error:** {str(e)}")

            output.append("\n---\n")

        # Summary
        output.append(f"\n## Summary")
        output.append(f"**Total Servers:** {len(results)} matched")
        output.append(f"**Executed On:** {min(len(results), max_servers)}")
        output.append(f"**Successful:** {success_count}")
        output.append(f"**Failed:** {fail_count}")

        if len(results) > max_servers:
            remaining = len(results) - max_servers
            output.append(f"\n**Note:** {remaining} additional servers matched but were not executed (safety limit: {max_servers})")
            output.append(f"Increase `max_servers` parameter to execute on more servers.")

        return [TextContent(type="text", text="\n".join(output))]

    except Exception as e:
        logger.error(f"Error executing on inventory: {e}")
        return [TextContent(
            type="text",
            text=f"Error executing on inventory: {str(e)}"
        )]


async def handle_sync_operations_scripts(args: dict) -> list[TextContent]:
    """Handle sync_operations_scripts tool call - Scan and index operations scripts"""
    script_path = args.get("script_path", "/integral/ops/scripts")
    fallback_path = args.get("fallback_path")

    try:
        logger.info(f"Syncing operations scripts from {script_path}")

        # Sync scripts
        result = knowledge_base.sync_operations_scripts(
            script_path=script_path,
            fallback_path=fallback_path
        )

        if result["status"] == "error":
            output = f"""
# Operations Scripts Sync Failed

**Error:** {result.get('error', 'Unknown error')}

**Attempted Path:** {script_path}
{f'**Fallback Path:** {fallback_path}' if fallback_path else ''}

**Note:** Scripts directory may not be accessible from this location.
For production servers, scripts are typically at: `/integral/ops/scripts`
"""
            return [TextContent(type="text", text=output.strip())]

        if result["status"] == "warning":
            output = f"""
# Operations Scripts Sync - No Scripts Found

**Message:** {result.get('message')}
**Scanned Path:** {result.get('scanned_path')}

Scripts directory exists but contains no script files (.sh, .py, .pl, .rb, .js).
"""
            return [TextContent(type="text", text=output.strip())]

        output = f"""
# Operations Scripts Sync Complete

**Status:** ✅ Success
**Total Scripts:** {result['synced_count']}
**Categories:** {result['categories']}
**Scan Path:** {result['scan_path']}
**Timestamp:** {result['timestamp']}

## Scripts by Category:
"""

        for category, count in sorted(result.get('category_breakdown', {}).items()):
            output += f"- **{category}**: {count} scripts\n"

        output += """
All scripts have been indexed in the vector store and are now searchable using `search_scripts`.

**Example Searches:**
- "Find database backup scripts"
- "JBoss restart procedures"
- "Deployment automation scripts"
"""

        return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error syncing scripts: {e}")
        return [TextContent(
            type="text",
            text=f"Error syncing operations scripts: {str(e)}"
        )]


async def handle_search_scripts(args: dict) -> list[TextContent]:
    """Handle search_scripts tool call - Search operations scripts vector store"""
    query = args.get("query", "")
    category = args.get("category")
    language = args.get("language")
    n_results = args.get("n_results", 10)

    if not query:
        return [TextContent(
            type="text",
            text="Error: query parameter is required"
        )]

    try:
        logger.info(f"Searching operations scripts - query: {query}")

        # Search vector store
        results = knowledge_base.search_operations_scripts(
            query=query,
            n_results=n_results,
            category=category,
            language=language
        )

        if not results:
            output = f"""
# Operations Scripts Search Results

**Query:** {query}
{f'**Category Filter:** {category}' if category else ''}
{f'**Language Filter:** {language}' if language else ''}
**Results:** No matches found

**Possible reasons:**
- No operations scripts have been synced yet (run `sync_operations_scripts` first)
- Query doesn't match any scripts
- Try broadening your search terms

**Tip:** Run `sync_operations_scripts` to index scripts from /integral/ops/scripts
"""
            return [TextContent(type="text", text=output.strip())]

        # Format results
        output = [f"# Operations Scripts Search Results\n"]
        output.append(f"**Query:** {query}")
        if category:
            output.append(f"**Category Filter:** {category}")
        if language:
            output.append(f"**Language Filter:** {language}")
        output.append(f"**Results:** {len(results)}\n")
        output.append("---\n")

        for i, result in enumerate(results, 1):
            lang_icon = {
                "bash": "🐚",
                "python": "🐍",
                "perl": "🐪",
                "ruby": "💎",
                "javascript": "📜"
            }.get(result.get("language", ""), "📄")

            output.append(f"## {i}. {lang_icon} {result.get('filename', 'Unknown')}")
            output.append(f"**Category:** {result.get('category', 'unknown')} | **Language:** {result.get('language', 'unknown')}")
            output.append(f"**Path:** `{result.get('relative_path', 'N/A')}`")

            if result.get('description'):
                desc = result['description']
                if len(desc) > 100:
                    desc = desc[:97] + "..."
                output.append(f"**Description:** {desc}")

            relevance = result.get('relevance_score', 0)
            if relevance:
                output.append(f"**Relevance:** {relevance:.2%}")

            if result.get('size'):
                output.append(f"**Size:** {result['size']} bytes")

            output.append("")
            output.append("---\n")

        return [TextContent(type="text", text="\n".join(output))]

    except Exception as e:
        logger.error(f"Error searching scripts: {e}")
        return [TextContent(
            type="text",
            text=f"Error searching operations scripts: {str(e)}"
        )]


async def handle_search_ops_messages(args: dict) -> list[TextContent]:
    """Handle search_ops_messages tool call"""
    try:
        from .slack_ops_ingestion import SlackOpsIngestion

        query = args.get("query")
        if not query:
            return [TextContent(type="text", text="Error: query parameter is required")]

        message_type = args.get("message_type")
        n_results = args.get("n_results", 10)

        ingestion = SlackOpsIngestion()

        # Check if data exists
        stats = ingestion.get_stats()
        if stats["status"] != "success":
            return [TextContent(
                type="text",
                text="""
⚠️ **No Ops Messages Available**

The ops channel messages have not been ingested yet.

To ingest messages:
```bash
poetry run python -m opsmind.slack_ops_ingestion ingest 180
```

This will index 6 months of messages from #apps-ops2.

**Note**: Requires `groups:history` Slack scope. See `docs/integrations/SLACK_OPS_CHANNEL_SETUP.md` for setup.
                """
            )]

        # Search
        results = ingestion.search_ops_messages(query, n_results=n_results, message_type=message_type)

        if not results:
            output = f"""
# Ops Messages Search Results

**Query:** {query}
{f'**Type Filter:** {message_type}' if message_type else ''}
**Results:** No matches found

Try:
- Broadening your search terms
- Removing type filter
- Checking if messages exist for this topic
"""
            return [TextContent(type="text", text=output.strip())]

        # Format results
        output = [f"# Ops Messages Search Results\n"]
        output.append(f"**Query:** {query}")
        if message_type:
            output.append(f"**Type Filter:** {message_type}")
        output.append(f"**Results:** {len(results)}\n")
        output.append("---\n")

        for i, result in enumerate(results, 1):
            metadata = result.get("metadata", {})
            content = result.get("content", "")

            # Message type icon
            type_icon = {
                "incident": "🚨",
                "deployment": "🚀",
                "handoff": "🔄",
                "resolution": "✅",
                "question": "❓",
                "general": "💬"
            }.get(metadata.get("message_type", "general"), "💬")

            output.append(f"## {i}. {type_icon} {metadata.get('message_type', 'general').title()} Message")
            output.append(f"**Date:** {metadata.get('timestamp', 'N/A')[:16]}")
            output.append(f"**User:** {metadata.get('user_name', 'Unknown')}")

            if result.get('relevance_score'):
                output.append(f"**Relevance:** {result['relevance_score']:.2%}")

            output.append(f"\n**Message:**")
            # Clean up the message - remove the timestamp prefix added during ingestion
            clean_content = content.split("] ", 1)[-1] if "]" in content else content
            output.append(f"{clean_content}\n")
            output.append("---\n")

        return [TextContent(type="text", text="\n".join(output))]

    except Exception as e:
        logger.error(f"Error searching ops messages: {e}", exc_info=True)
        return [TextContent(
            type="text",
            text=f"Error searching ops messages: {str(e)}\n\nCheck logs for details."
        )]


async def handle_get_ops_insights(args: dict) -> list[TextContent]:
    """Handle get_ops_insights tool call"""
    try:
        from .slack_ops_analysis import OpsPatternAnalyzer

        topic = args.get("topic")
        days = args.get("days", 30)

        analyzer = OpsPatternAnalyzer()

        # Check if data exists
        stats = analyzer.ingestion.get_stats()
        if stats["status"] != "success":
            return [TextContent(
                type="text",
                text="""
⚠️ **No Ops Data Available**

The ops channel messages have not been ingested yet.

To enable insights:
```bash
# Ingest 6 months of data
poetry run python -m opsmind.slack_ops_ingestion ingest 180

# Generate analysis
poetry run python -m opsmind.slack_ops_analysis
```

See `docs/integrations/SLACK_OPS_CHANNEL_SETUP.md` for setup instructions.
                """
            )]

        # Generate report
        logger.info(f"Generating ops insights{f' for topic: {topic}' if topic else ''}...")
        report = analyzer.generate_report()

        if report.get("status") != "success":
            return [TextContent(
                type="text",
                text=f"❌ Error generating insights: {report.get('error', 'Unknown error')}"
            )]

        # Format as markdown
        markdown_report = analyzer.format_report_markdown(report)

        # If topic specified, add context
        if topic:
            markdown_report = f"# Ops Insights: {topic}\n\n{markdown_report}"

        return [TextContent(type="text", text=markdown_report)]

    except Exception as e:
        logger.error(f"Error getting ops insights: {e}", exc_info=True)
        return [TextContent(
            type="text",
            text=f"Error generating ops insights: {str(e)}\n\nCheck logs for details."
        )]


async def handle_run_hourly_ingestion(args: dict) -> list[TextContent]:
    """Handle run_hourly_ingestion tool call"""
    try:
        from .slack_auto_ingestion import AutoIngestionService

        sync_confluence = args.get("sync_confluence", False)

        if sync_confluence:
            logger.info("Running ingestion with Confluence sync...")
        else:
            logger.info("Running hourly Slack ingestion...")

        service = AutoIngestionService()
        result = service.run_hourly_ingestion(sync_confluence=sync_confluence)

        # Format results
        alert_result = result.get("alert_ingestion", {})
        ops_result = result.get("ops_ingestion", {})
        confluence_result = result.get("confluence_sync")

        alert_status = "✅" if alert_result.get("status") == "success" else "❌"
        ops_status = "✅" if ops_result.get("status") == "success" else "❌"

        output = f"""
# Auto-Ingestion Complete

**Timestamp**: {result.get('timestamp', 'N/A')}

## Critical Alerts (#critical-alerts-review)

{alert_status} **Status**: {alert_result.get('status', 'unknown')}
- Messages fetched: {alert_result.get('messages_fetched', 0)}
- Alerts parsed: {alert_result.get('alerts_parsed', 0)}
- Time window: Last 2 hours (overlap to avoid gaps)

## Ops Messages (#apps-ops2)

{ops_status} **Status**: {ops_result.get('status', 'unknown')}
- Messages fetched: {ops_result.get('messages_fetched', 0)}
- Messages stored: {ops_result.get('messages_stored', 0)}
- Time window: Last 2 days (overlap to avoid gaps)
"""

        # Add Confluence results if synced
        if confluence_result:
            confluence_status = "✅" if confluence_result.get("status") == "success" else "❌"
            output += f"""
## Confluence Documentation

{confluence_status} **Status**: {confluence_result.get('status', 'unknown')}
- Pages synced: {confluence_result.get('synced_count', 0)}
- Spaces: {', '.join(confluence_result.get('spaces', []))}
- Errors: {confluence_result.get('error_count', 0)}
"""

        output += """
---

**Automatic Schedule** (when MCP server is running):
- Slack: Every hour
- Confluence: Daily at 2:00 AM

**Manual Trigger**: Use this tool again or run:
```bash
poetry run python -m opsmind.slack_auto_ingestion run-once
```
"""

        return [TextContent(type="text", text=output.strip())]

    except Exception as e:
        logger.error(f"Error in hourly ingestion: {e}", exc_info=True)
        return [TextContent(
            type="text",
            text=f"Error running hourly ingestion: {str(e)}\n\nCheck logs for details."
        )]


async def handle_ingest_data_server(args: dict) -> list[TextContent]:
    """Handle ingest_data_server tool call"""
    from .data_server_ingestion import DataServerIngestion

    region = args.get("region", "all")

    try:
        ing = DataServerIngestion()

        if region == "all":
            # Ingest all regions to vector store
            result = ing.ingest_to_vector_store()

            output = ["# Operations Data Server Ingestion\n"]
            output.append(f"**Status**: {result.get('status')}")

            if result.get('status') == 'success':
                output.append(f"**Applications Ingested**: {result.get('apps_ingested', 0)}")
                output.append(f"**Servers Ingested**: {result.get('servers_ingested', 0)}")
                output.append(f"**Total**: {result.get('total', 0)}")
                output.append(f"**Regions**: {', '.join(result.get('regions', []))}")
                output.append(f"**Timestamp**: {result.get('timestamp', '')}")

                output.append("\n## Applications Data (data_server_apps collection)")
                output.append("- Hostnames with IP addresses")
                output.append("- Application names and ports")
                output.append("- Stunnel configurations")
                output.append("- Release versions")
                output.append("- Current state (RUNNING, etc.)")

                output.append("\n## Server Hardware Data (data_server_servers collection)")
                output.append("- Main IP addresses")
                output.append("- vCPUs, RAM (GiB), Disk size")
                output.append("- OS, Kernel, Architecture")
                output.append("- Virtualization type")
                output.append("- CPU type, Network interfaces")

                output.append("\n✅ Vector store updated with latest inventory!")
                output.append("\n**Usage**: Query by IP to find hostname, then get Prometheus metrics!")
            else:
                output.append(f"\n❌ Error: {result.get('error', 'Unknown error')}")

        else:
            # Single region - just scrape and show summary
            entries = ing.scrape_inventory_page(region)

            output = [f"# {region} Inventory Scrape\n"]
            output.append(f"**Scraped**: {len(entries)} entries")

            # Count entries with IPs
            with_ip = [e for e in entries if e.get('internal_ip')]
            output.append(f"**With Internal IP**: {len(with_ip)}")

            if with_ip:
                output.append("\n## Sample Entries")
                for entry in with_ip[:10]:
                    ip = entry.get('internal_ip', 'N/A')
                    port = entry.get('internal_port', '')
                    output.append(
                        f"- **{entry['hostname']}** | {entry['application'][:30]} | {ip}:{port}"
                    )

        return [TextContent(type="text", text="\n".join(output))]

    except Exception as e:
        logger.error(f"Error ingesting data server: {e}", exc_info=True)
        return [TextContent(
            type="text",
            text=f"Error scraping Operations Data Server: {str(e)}\n\nCheck connectivity to {ing.base_url}"
        )]


async def handle_get_live_service_metrics(args: dict) -> list[TextContent]:
    """Handle get_live_service_metrics tool call"""
    from .prometheus_live_metrics import PrometheusLiveMetrics
    import json

    region = args.get("region")

    try:
        prom = PrometheusLiveMetrics()
        metrics = prom.get_service_metrics(region)

        output = [f"# Live Service Metrics - {region}\n"]
        output.append(f"**Found {len(metrics)} services with live Prometheus metrics**\n")

        if metrics:
            # Sort by CPU descending
            sorted_metrics = sorted(metrics, key=lambda x: x.get('cpu_percent', 0), reverse=True)

            output.append("\n## Top Services by CPU Usage\n")
            for m in sorted_metrics[:15]:
                cpu = m.get('cpu_percent', 0)
                heap = m.get('jvm_heap_percent')
                load = m.get('load_avg')

                line = f"**{m['service_name']}**: CPU {cpu:.1f}%"
                if heap is not None:
                    line += f" | JVM Heap {heap:.1f}%"
                if load is not None:
                    line += f" | Load {load:.1f}"

                line += f" ({m.get('instance', 'N/A')})"
                output.append(line)

            # Stats
            avg_cpu = sum(m.get('cpu_percent', 0) for m in metrics) / len(metrics)
            high_cpu = [m for m in metrics if m.get('cpu_percent', 0) > 80]
            high_heap = [m for m in metrics if m.get('jvm_heap_percent', 0) > 80]

            output.append(f"\n## Summary")
            output.append(f"- Average CPU: {avg_cpu:.1f}%")
            output.append(f"- High CPU (>80%): {len(high_cpu)} services")
            output.append(f"- High JVM Heap (>80%): {len(high_heap)} services")

        else:
            output.append("No metrics found for this region.")
            output.append("Ensure Prometheus is accessible and services are instrumented.")

        return [TextContent(type="text", text="\n".join(output))]

    except Exception as e:
        logger.error(f"Error getting live service metrics: {e}", exc_info=True)
        return [TextContent(
            type="text",
            text=f"Error querying Prometheus: {str(e)}\n\nCheck Prometheus URL and connectivity."
        )]


async def handle_query_prometheus(args: dict) -> list[TextContent]:
    """Handle query_prometheus tool call"""
    from .prometheus_live_metrics import PrometheusLiveMetrics
    import json

    region = args.get("region")
    query = args.get("query")

    try:
        prom = PrometheusLiveMetrics()
        prometheus_url = prom.region_urls.get(region)

        if not prometheus_url:
            return [TextContent(
                type="text",
                text=f"Unknown region: {region}\n\nValid regions: NY, LD4, TYO, SG, UAT"
            )]

        results = prom._query(prometheus_url, query)

        output = [f"# Prometheus Query Results\n"]
        output.append(f"**Region**: {region} ({prometheus_url})")
        output.append(f"**Query**: `{query}`")
        output.append(f"**Results**: {len(results)} time series\n")

        if results:
            for i, r in enumerate(results[:20]):  # Limit to 20 results
                metric = r.get('metric', {})
                value = r.get('value', [None, None])[1]

                # Format metric labels
                labels = ', '.join([f'{k}={v}' for k, v in metric.items() if k != '__name__'])

                output.append(f"\n**Result {i+1}**: {value}")
                if labels:
                    output.append(f"  Labels: {labels}")

            if len(results) > 20:
                output.append(f"\n... and {len(results) - 20} more results")
        else:
            output.append("No results found for this query.")

        return [TextContent(type="text", text="\n".join(output))]

    except Exception as e:
        logger.error(f"Error querying Prometheus: {e}", exc_info=True)
        return [TextContent(
            type="text",
            text=f"Error executing Prometheus query: {str(e)}"
        )]


async def run_background_ingestion():
    """Run hourly Slack ingestion + daily Confluence sync in background"""
    from .slack_auto_ingestion import AutoIngestionService
    import asyncio

    service = AutoIngestionService()
    logger.info("Starting background auto-ingestion service...")
    logger.info("  - Slack: Every hour")
    logger.info("  - Confluence: Daily at 2:00 AM")

    iteration = 0

    while True:
        try:
            # Wait for next hour
            await asyncio.sleep(3600)  # 1 hour

            iteration += 1
            current_hour = datetime.now().hour

            # Sync Confluence daily at 2 AM (iteration doesn't matter, check hour)
            sync_confluence = (current_hour == 2)

            if sync_confluence:
                logger.info(f"Running scheduled daily ingestion (with Confluence sync)...")
            else:
                logger.info(f"Running scheduled hourly ingestion (iteration {iteration})...")

            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, lambda: service.run_hourly_ingestion(sync_confluence=sync_confluence))

        except Exception as e:
            logger.error(f"Error in background ingestion: {e}")
            # Continue running even if one iteration fails


async def async_main():
    """
    Async main entry point for the MCP server
    """
    logger.info("Starting OpsMind MCP Server...")

    # Log initial resource usage
    resource_monitor.log_stats()

    # Check if hourly ingestion should be enabled
    enable_auto_ingestion = os.getenv("ENABLE_HOURLY_INGESTION", "true").lower() == "true"

    if enable_auto_ingestion:
        logger.info("Auto-ingestion enabled:")
        logger.info("  - Slack (alerts + ops): Every hour")
        logger.info("  - Confluence docs: Daily at 2:00 AM")
        # Start background ingestion task
        asyncio.create_task(run_background_ingestion())
    else:
        logger.info("Auto-ingestion disabled (set ENABLE_HOURLY_INGESTION=true to enable)")

    # Run the server using stdio transport
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


def main():
    """
    Synchronous entry point for poetry script
    """
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
