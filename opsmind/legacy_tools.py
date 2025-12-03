from mcp.types import Tool

def get_legacy_tools() -> list[Tool]:
    """
    Returns the list of legacy/hardcoded tools.
    Moved here to avoid circular imports and recursion with the plugin system.
    """
    return [
        Tool(
            name="analyze_alerts",
            description="""
            Analyze recent alerts from the Integral Forex platform.
            Provides AI-powered insights on alert patterns, hotspots, and recommendations.
            Use this when users ask about alerts, incidents, or system health.

            Examples:
            - "What alerts happened today?"
            - "Show me Singapore alerts"
            - "Analyze recent error patterns"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "region": {
                        "type": "string",
                        "description": "Filter by region: SG, NY, LN, TK (optional)",
                        "enum": ["SG", "NY", "LN", "TK", "ALL"],
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Number of recent alerts to analyze (default: 30)",
                        "default": 30,
                    },
                },
            },
        ),
        Tool(
            name="triage_service",
            description="""
            Perform incident triage for a specific service.
            Correlates recent incidents with alerts and provides actionable recommendations.
            Use this when users ask about a specific service's health or incidents.

            Examples:
            - "Triage sgfxiadp14"
            - "What's wrong with ppfxiadp75?"
            - "Analyze incidents for the NY trading service"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "service": {
                        "type": "string",
                        "description": "Service name to triage (e.g., sgfxiadp14, ppfxiadp75)",
                    },
                },
                "required": ["service"],
            },
        ),
        Tool(
            name="get_runbook",
            description="""
            Retrieve runbook documentation from Confluence for a service.
            Provides troubleshooting steps, common issues, and escalation procedures.
            Use this when users need operational documentation or troubleshooting guidance.

            Examples:
            - "Show me the runbook for sgfxiadp14"
            - "How do I troubleshoot ppfxiadp75?"
            - "What's the escalation procedure for LN services?"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "service": {
                        "type": "string",
                        "description": "Service name to get runbook for",
                    },
                },
                "required": ["service"],
            },
        ),
        Tool(
            name="ingest_slack_alerts",
            description="""
            Manually fetch and ingest alerts from Slack #fxcloudwatch-alert channel.
            Updates the local alert database with recent Slack messages.
            Use this to refresh alert data from Slack before analysis.

            Examples:
            - "Refresh alerts from Slack"
            - "Fetch latest alerts"
            - "Update alert data from Slack"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "hours": {
                        "type": "integer",
                        "description": "Number of hours to fetch backwards (default: 24)",
                        "default": 24,
                    },
                },
            },
        ),
        Tool(
            name="search_knowledge",
            description="""
            Semantic search across company documentation (Confluence runbooks, procedures, best practices).
            Finds relevant docs based on MEANING, not just keywords.
            Always check this before making recommendations to follow company patterns.

            Examples:
            - "How do we handle database connection issues?"
            - "What's the process for deploying to production?"
            - "Show me escalation procedures"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Natural language query describing what you need help with",
                    },
                    "n_results": {
                        "type": "integer",
                        "description": "Number of results to return (default: 5)",
                        "default": 5,
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="shift_check",
            description="""
            Interactive shift check procedure for SRE on-call.
            Guides through standardized checks at shift start/end.
            Based on company runbooks and best practices.

            Examples:
            - "Start shift check"
            - "Run shift handoff procedure"
            - "What should I check at beginning of shift?"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "shift_type": {
                        "type": "string",
                        "description": "Type of shift check",
                        "enum": ["start", "end", "handoff"],
                        "default": "start",
                    },
                },
            },
        ),
        Tool(
            name="get_incident_history",
            description="""
            Get detailed incident history with timeline of events.
            Shows which tools were used, what docs were consulted, resolution time.
            Essential for post-mortems and learning from past incidents.

            Examples:
            - "Show me incident INC-2025-009 timeline"
            - "What was the resolution for incident INC-2025-008?"
            - "Incident history for last incident"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "incident_id": {
                        "type": "string",
                        "description": "Incident ID (e.g., INC-2025-009). If not provided, shows recent incidents.",
                    },
                    "days": {
                        "type": "integer",
                        "description": "Number of days back for recent incidents (default: 30)",
                        "default": 30,
                    },
                },
            },
        ),
        Tool(
            name="query_alert_context",
            description="""
            Query alert pattern intelligence from multi-week historical analysis.
            Get information about error codes, high-chatter services, regional patterns, and triage recommendations.
            Based on comprehensive alert pattern analysis across all regions and services.

            Examples:
            - "What is CLB-XX-029?"
            - "Is SUADAP4 a known noisy service?"
            - "Get triage recommendation for FCC-XX-008 on UA-GRP2-S3 with 60 occurrences"
            - "Show me patterns for PROD-LDN region"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "query_type": {
                        "type": "string",
                        "description": "Type of query to perform",
                        "enum": ["error_code", "service", "region", "triage", "stats"],
                    },
                    "error_code": {
                        "type": "string",
                        "description": "Error code to lookup (for error_code or triage queries)",
                    },
                    "service": {
                        "type": "string",
                        "description": "Service name to lookup (for service or triage queries)",
                    },
                    "region": {
                        "type": "string",
                        "description": "Region to lookup (for region or triage queries, e.g., PROD-LDN, PROD-NYC)",
                    },
                    "count": {
                        "type": "integer",
                        "description": "Number of occurrences (for triage query)",
                    },
                    "consecutive_windows": {
                        "type": "integer",
                        "description": "Number of consecutive 10m windows (for triage query, default: 1)",
                        "default": 1,
                    },
                },
                "required": ["query_type"],
            },
        ),
        Tool(
            name="lookup_server_info",
            description="""
            Parse hostname to get infrastructure information (environment, location, system type).
            Integral infrastructure uses hostname conventions to encode environment and location.
            Use this to understand which environment/datacenter a server belongs to and determine alert severity.

            Examples:
            - "What environment is ppfxiadp1 in?"
            - "Parse hostname dmfxidb1"
            - "Get server info for tpfxiapp2"

            Hostname format: [location][system][number]
            - pp/lp/tp/sp = Production (London/Tokyo/Singapore)
            - dm = Demo
            - fxi = FX Integral, adp = Adapter, db = Database, clob = CLOB
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "hostname": {
                        "type": "string",
                        "description": "Server hostname to parse (e.g., ppfxiadp1, dmfxidb1, tpfxiapp2)",
                    },
                },
                "required": ["hostname"],
            },
        ),
        Tool(
            name="find_operations_scripts",
            description="""
            Search SVN operations scripts relevant to an alert or error code.
            Returns scripts from categories like restart, jboss, db, nagios, monitoring.
            Use this to provide actionable remediation steps for alerts.

            Examples:
            - "What scripts can help with CLB-XX-029?"
            - "Find operations scripts for adapter errors"
            - "What monitoring scripts are available?"

            Script categories:
            - restart (81 scripts) - Service restart automation
            - jboss (96 scripts) - JBoss operations
            - db (251 scripts) - Database operations
            - nagios (54 scripts) - Monitoring and alerting
            - deploy (45 scripts) - Deployment automation
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "error_code": {
                        "type": "string",
                        "description": "Error code (e.g., CLB-XX-029, UA-XX-008) - optional",
                    },
                    "system_type": {
                        "type": "string",
                        "description": "System type (clob, adp, db, fxi) - optional",
                    },
                    "search_query": {
                        "type": "string",
                        "description": "Search for script categories matching query - optional",
                    },
                },
            },
        ),
        Tool(
            name="get_affected_servers",
            description="""
            Get list of servers potentially affected by a service or alert.
            Maps service names to likely server hostnames across all regions.
            Use this to understand blast radius and which servers to investigate.

            Examples:
            - "Which servers are affected by LClobVS1?"
            - "Get affected servers for UA-GRP2-S3"
            - "Show me servers for ClbVS service"

            Service patterns:
            - LClobVS → CLOB servers (ppfxiclob, lpfxiclob, tpfxiclob, spfxiclob)
            - UA-GRP → Adapter servers (ppfxiadp, spfxiadp, tpfxiadp)
            - FXI → Application servers (ppfxiapp, lpfxiapp, etc.)
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "service_name": {
                        "type": "string",
                        "description": "Service name (e.g., LClobVS1, UA-GRP2-S3, ClbVS)",
                    },
                },
                "required": ["service_name"],
            },
        ),
        Tool(
            name="check_server_health",
            description="""
            Perform comprehensive infrastructure health check for a server.
            Checks disk usage, disk IOPS, CPU, memory, and swap usage.
            Returns detailed metrics with threshold-based alerts.

            Use this for shift checks or when investigating server performance issues.

            Examples:
            - "Check health of ppfxidb1"
            - "Check infrastructure metrics for npfxiapp2"
            - "Show me disk and CPU usage for spfxiclob5"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "server": {
                        "type": "string",
                        "description": "Server hostname (e.g., ppfxidb1, npfxiapp2, spfxiclob5)",
                    },
                    "server_type": {
                        "type": "string",
                        "description": "Server type: database, application, clob, adapter, haproxy",
                        "enum": ["database", "application", "clob", "adapter", "haproxy"],
                    },
                },
                "required": ["server", "server_type"],
            },
        ),
        Tool(
            name="check_jboss_health",
            description="""
            Check JBoss application server and JVM health.
            Monitors heap usage, GC performance, thread pools, connection pools, and caches.
            Returns detailed JVM metrics with performance alerts.

            Use this when investigating JBoss/application server issues.

            Examples:
            - "Check JBoss health on ppfxiapp1"
            - "Show me JVM metrics for npfxiapp3"
            - "Check heap and GC stats for spfxiapp2"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "server": {
                        "type": "string",
                        "description": "JBoss server hostname (e.g., ppfxiapp1, npfxiapp2)",
                    },
                },
                "required": ["server"],
            },
        ),
        Tool(
            name="check_database_health",
            description="""
            Check MySQL/MariaDB database health.
            Monitors replication lag, query performance, connections, and InnoDB metrics.
            Returns detailed database performance metrics.

            Use this when investigating database issues or performance degradation.

            Examples:
            - "Check database health on ppfxidb1"
            - "Show me replication lag for npfxidb1"
            - "Check database performance for spfxidb1"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "server": {
                        "type": "string",
                        "description": "Database server hostname (e.g., ppfxidb1, npfxidb1)",
                    },
                    "is_master": {
                        "type": "boolean",
                        "description": "Whether this is the master database (default: false for replicas)",
                        "default": False,
                    },
                    "replica_type": {
                        "type": "string",
                        "description": "Replica type: local (LDN replicas) or cross_region (NYC/SG/TYO replicas)",
                        "enum": ["local", "cross_region"],
                        "default": "cross_region",
                    },
                },
                "required": ["server"],
            },
        ),
        Tool(
            name="check_haproxy_health",
            description="""
            Check HAProxy load balancer health for a region.
            Monitors backend status, session utilization, and connection metrics.
            Returns HAProxy health across multiple instances per datacenter.

            Use this when investigating load balancer issues or traffic problems.

            Examples:
            - "Check HAProxy health in LDN"
            - "Show me HAProxy status for NYC"
            - "Check load balancer metrics in SG"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "region": {
                        "type": "string",
                        "description": "Region: LDN, NYC, SG, TYO",
                        "enum": ["LDN", "NYC", "SG", "TYO"],
                    },
                },
                "required": ["region"],
            },
        ),
        Tool(
            name="check_messaging_health",
            description="""
            Check messaging infrastructure health (MQ Series and RabbitMQ).
            Monitors queue depths, DLQ status, and RabbitMQ alarms.
            Returns messaging system health for a region.

            Use this when investigating messaging issues or queue backlogs.

            Examples:
            - "Check messaging health in LDN"
            - "Show me MQ queue depths for NYC"
            - "Check RabbitMQ status in SG"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "region": {
                        "type": "string",
                        "description": "Region: LDN, NYC, SG, TYO",
                        "enum": ["LDN", "NYC", "SG", "TYO"],
                    },
                },
                "required": ["region"],
            },
        ),
        Tool(
            name="test_ssh_connection",
            description="""
            Test SSH connectivity to a target server through jump hosts.
            Validates the complete SSH chain: Gateway → Backup → Target.

            CRITICAL: SSH is required to access all production servers.
            Flow: ssh to gateway (GATEWAY_HOST:2222) → ssh to backup → sudo su → ssh to target

            Use this to verify SSH access before running monitoring checks.

            Examples:
            - "Test SSH connection to ppfxidb1"
            - "Can I SSH to npfxiapp2?"
            - "Verify connectivity to spfxiclob5"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "target_host": {
                        "type": "string",
                        "description": "Target server hostname (e.g., ppfxidb1, npfxiapp2, spfxiclob5)",
                    },
                },
                "required": ["target_host"],
            },
        ),
        Tool(
            name="execute_remote_command",
            description="""
            Execute a shell command on a remote server through jump hosts.
            Runs command as root on target server.

            SECURITY: Commands are executed with root privileges on production servers.
            Use with caution - prefer monitoring tools for standard checks.

            Use cases:
            - Check log files
            - Verify service status
            - Check disk usage
            - Investigate production issues

            Examples:
            - "Run 'systemctl status jboss' on ppfxiapp1"
            - "Check disk space on npfxidb1"
            - "Tail JBoss logs on spfxiapp2"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "target_host": {
                        "type": "string",
                        "description": "Target server hostname (e.g., ppfxidb1, npfxiapp2)",
                    },
                    "command": {
                        "type": "string",
                        "description": "Shell command to execute on target server",
                    },
                    "timeout": {
                        "type": "integer",
                        "description": "Command timeout in seconds (default: 30)",
                        "default": 30,
                    },
                },
                "required": ["target_host", "command"],
            },
        ),
        Tool(
            name="tail_remote_log",
            description="""
            Tail a log file from a remote server through jump hosts.
            Returns the last N lines of the specified log file.

            Common log paths:
            - JBoss: /integral/logs/jboss/server.log
            - Database: /integral/logs/mysql/error.log, /integral/logs/mysql/slow.log
            - CLOB: /integral/logs/clob/clob.log
            - Adapter: /integral/logs/adapters/fix.log

            Examples:
            - "Tail JBoss logs on ppfxiapp1"
            - "Show me last 100 lines of database error log on npfxidb1"
            - "Tail CLOB logs on spfxiclob5"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "target_host": {
                        "type": "string",
                        "description": "Target server hostname (e.g., ppfxiapp1, npfxidb1)",
                    },
                    "log_path": {
                        "type": "string",
                        "description": "Full path to log file (e.g., /integral/logs/jboss/server.log)",
                    },
                    "lines": {
                        "type": "integer",
                        "description": "Number of lines to tail (default: 50)",
                        "default": 50,
                    },
                },
                "required": ["target_host", "log_path"],
            },
        ),
        Tool(
            name="get_monitoring_urls",
            description="""
            Get monitoring dashboard URLs for all regions or specific services.
            Returns Prometheus, Consul, Kong, Grafana, and other monitoring URLs.

            Use this when users ask:
            - "What are the monitoring URLs?"
            - "How do I access Prometheus in Tokyo?"
            - "Show me Grafana links"
            - "What's the Kong admin URL for UAT?"

            Can optionally check URL accessibility (requires VPN).

            Examples:
            - "Get all monitoring URLs"
            - "Show me NY4 monitoring dashboards"
            - "Get Prometheus URL for London"
            - "Check if Singapore Grafana is accessible"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "region": {
                        "type": "string",
                        "description": "Region filter: NY4, UAT, TY3, LD4, SG, DR (optional - omit for all regions)",
                        "enum": ["NY4", "UAT", "TY3", "LD4", "SG", "DR"],
                    },
                    "service": {
                        "type": "string",
                        "description": "Service filter: prometheus, consul, kong_admin, grafana, etc. (optional)",
                    },
                    "check_accessibility": {
                        "type": "boolean",
                        "description": "Check if URLs are accessible (requires VPN, default: false)",
                        "default": False,
                    },
                },
            },
        ),
        Tool(
            name="ingest_opsgenie_data",
            description="""
            Ingest alerts and incidents from OpsGenie into the vector store for semantic search.
            This enables AI-powered search across OpsGenie history.

            Use this when users want to:
            - Import OpsGenie data into the knowledge base
            - Enable semantic search across past incidents
            - Build historical context for incident response

            Examples:
            - "Ingest OpsGenie data from the last 24 hours"
            - "Import P1 alerts from OpsGenie"
            - "Sync last week's OpsGenie incidents"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "hours": {
                        "type": "integer",
                        "description": "Number of hours to look back (default: 24)",
                        "default": 24,
                    },
                    "priority": {
                        "type": "string",
                        "description": "Filter by priority: P1, P2, P3, P4, P5 (optional)",
                        "enum": ["P1", "P2", "P3", "P4", "P5"],
                    },
                    "query": {
                        "type": "string",
                        "description": "OpsGenie query filter (optional, e.g., 'message: database')",
                    },
                },
            },
        ),
        Tool(
            name="search_opsgenie",
            description="""
            Search OpsGenie alerts and incidents using semantic search.
            Find relevant historical incidents based on meaning, not just keywords.

            Requires: Run ingest_opsgenie_data first to populate the vector store.

            Use this when users ask:
            - "Find similar OpsGenie incidents"
            - "Search for database-related alerts in OpsGenie"
            - "What P1 incidents have we had?"

            Examples:
            - "Search OpsGenie for database connection errors"
            - "Find incidents related to payment processing"
            - "Show me high priority alerts from last week"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Natural language search query",
                    },
                    "n_results": {
                        "type": "integer",
                        "description": "Number of results to return (default: 10)",
                        "default": 10,
                    },
                    "priority": {
                        "type": "string",
                        "description": "Filter by priority: P1, P2, P3, P4, P5 (optional)",
                        "enum": ["P1", "P2", "P3", "P4", "P5"],
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="ingest_monitoring_urls",
            description="""
            Ingest monitoring dashboard URLs into the vector store for semantic search.
            Indexes all regional monitoring dashboards (Prometheus, Grafana, Kong, etc.)
            and operations tools into the knowledge base.

            Use this when users want to:
            - Build a searchable index of monitoring URLs
            - Enable AI-powered URL discovery
            - Populate the monitoring URLs knowledge base

            Examples:
            - "Ingest monitoring URLs into the knowledge base"
            - "Index all dashboard URLs"
            - "Build monitoring URLs vector store"
            """,
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
        Tool(
            name="search_monitoring_urls_kb",
            description="""
            Search monitoring dashboard URLs using semantic search from the vector store.
            Find relevant dashboards based on natural language queries.

            Requires: Run ingest_monitoring_urls first to populate the vector store.

            Use this when users ask:
            - "How do I access Prometheus?"
            - "What's the Grafana URL for Tokyo?"
            - "Find Kong admin dashboard"
            - "Show me monitoring tools for New York"

            Examples:
            - "Find Prometheus dashboard for London"
            - "Search for Grafana in production regions"
            - "Get Jenkins URLs"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Natural language search query (e.g., 'Prometheus in NYC', 'Grafana dashboards')",
                    },
                    "region": {
                        "type": "string",
                        "description": "Filter by region: NY4, UAT, TY3, LD4, SG, DR (optional)",
                        "enum": ["NY4", "UAT", "TY3", "LD4", "SG", "DR"],
                    },
                    "n_results": {
                        "type": "integer",
                        "description": "Number of results to return (default: 5)",
                        "default": 5,
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="execute_on_inventory",
            description="""
            Search server inventory and execute commands on matching servers.
            Combines semantic search with SSH execution for bulk operations.

            POWERFUL: Can execute commands on multiple servers matching a query.
            SECURITY: Commands run as root - use with caution.

            Use cases:
            - "Check disk space on all MySQL databases in New York"
            - "Get uptime from application servers in London"
            - "Tail logs on backup infrastructure"

            Examples:
            - Execute "df -h" on MySQL databases in NY
            - Run "systemctl status jboss" on London app servers
            - Check "uptime" on all backup servers
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Natural language server search query (e.g., 'MySQL databases in NY', 'backup servers')",
                    },
                    "command": {
                        "type": "string",
                        "description": "Shell command to execute on matching servers",
                    },
                    "region": {
                        "type": "string",
                        "description": "Filter by region: NY, LD4, TY3, SG, UAT, DR (optional)",
                        "enum": ["NY", "LD4", "TY3", "SG", "UAT", "DR"],
                    },
                    "max_servers": {
                        "type": "integer",
                        "description": "Maximum number of servers to execute on (default: 5, safety limit)",
                        "default": 5,
                    },
                    "timeout": {
                        "type": "integer",
                        "description": "Command timeout per server in seconds (default: 30)",
                        "default": 30,
                    },
                },
                "required": ["query", "command"],
            },
        ),
        Tool(
            name="sync_operations_scripts",
            description="""
            Scan and index operations scripts from /integral/ops/scripts into vector store.
            Makes SVN/Git scripts searchable via semantic search.

            Use this to:
            - Index operations scripts from SVN working copy
            - Build searchable script knowledge base
            - Enable script discovery via natural language

            Examples:
            - "Sync operations scripts from /integral/ops/scripts"
            - "Index all deployment scripts"
            - "Scan and index SVN scripts"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "script_path": {
                        "type": "string",
                        "description": "Path to scripts directory (default: /integral/ops/scripts)",
                        "default": "/integral/ops/scripts",
                    },
                    "fallback_path": {
                        "type": "string",
                        "description": "Fallback path if primary not accessible (optional)",
                    },
                },
            },
        ),
        Tool(
            name="search_scripts",
            description="""
            Search operations scripts using semantic search.
            Find relevant scripts based on purpose, not just filename.

            Requires: Run sync_operations_scripts first to populate the vector store.

            Use this when users ask:
            - "Find database backup scripts"
            - "How do I restart JBoss?"
            - "Show me deployment scripts"
            - "Find scripts for HAProxy configuration"

            Examples:
            - "Search for database backup scripts"
            - "Find JBoss restart procedures"
            - "Show deployment automation scripts"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Natural language search query",
                    },
                    "category": {
                        "type": "string",
                        "description": "Filter by category (deploy, backup, jboss, db, etc.) - optional",
                    },
                    "language": {
                        "type": "string",
                        "description": "Filter by language (bash, python, perl) - optional",
                        "enum": ["bash", "python", "perl", "ruby", "javascript"],
                    },
                    "n_results": {
                        "type": "integer",
                        "description": "Number of results to return (default: 10)",
                        "default": 10,
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="search_ops_messages",
            description="""
            Search operational messages from #apps-ops2 channel semantically.
            Find past incidents, shift handoffs, deployment notes, and operational discussions.
            Use this to learn from past incidents, find similar issues, or understand operational patterns.

            Examples:
            - "Find past incidents about database replication lag"
            - "Search for deployment failures in London"
            - "Find shift handoff notes about network issues"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query (natural language)",
                    },
                    "n_results": {
                        "type": "integer",
                        "description": "Number of results to return (default: 10)",
                        "default": 10,
                    },
                    "days": {
                        "type": "integer",
                        "description": "Number of days back to search (default: 90)",
                        "default": 90,
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="get_ops_insights",
            description="""
            Get AI-powered insights from operational history.
            Analyzes patterns in ops messages and alerts to answer high-level questions.
            Use this for "what happened" or "how do we usually fix X" questions.

            Examples:
            - "What are the most common issues in London?"
            - "How do we usually resolve replication lag?"
            - "Summarize last week's operational issues"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Question or topic to analyze",
                    },
                    "lookback_days": {
                        "type": "integer",
                        "description": "Number of days to analyze (default: 30)",
                        "default": 30,
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="run_hourly_ingestion",
            description="""
            Manually trigger the hourly data ingestion process.
            Fetches recent Slack alerts, ops messages, and Confluence updates.
            Updates the vector store with latest data.

            Use this to force an immediate update of the knowledge base.

            Examples:
            - "Run hourly ingestion now"
            - "Update all data sources"
            - "Trigger ingestion"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "force": {
                        "type": "boolean",
                        "description": "Force ingestion even if recently run",
                        "default": True,
                    },
                },
            },
        ),
        Tool(
            name="get_live_service_metrics",
            description="""
            Get live metrics for a specific service from Prometheus.
            Returns CPU, memory, and other relevant metrics for the service.
            Use this to check current resource usage.

            Examples:
            - "Get metrics for ppfxiadp1"
            - "Show me CPU usage for spfxiclob5"
            - "Check memory for npfxidb1"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "service": {
                        "type": "string",
                        "description": "Service name or hostname",
                    },
                },
                "required": ["service"],
            },
        ),
        Tool(
            name="query_prometheus",
            description="""
            Execute a raw PromQL query against Prometheus.
            Use this for custom queries not covered by other tools.

            Examples:
            - "Query rate(node_cpu_seconds_total[5m])"
            - "Get up{job='node_exporter'}"
            - "Run custom PromQL query"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "PromQL query string",
                    },
                    "region": {
                        "type": "string",
                        "description": "Region to query (default: NY)",
                        "enum": ["NY", "LDN", "TYO", "SG", "UAT"],
                        "default": "NY",
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="ingest_data_server",
            description="""
            Ingest data from the Data Server (Prometheus/Grafana) into the vector store.
            Indexes metric metadata, dashboard configurations, and alert rules.

            Use this to make monitoring configuration searchable.

            Examples:
            - "Ingest data server metadata"
            - "Index Prometheus rules"
            - "Sync Grafana dashboards"
            """,
            inputSchema={
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": "Target to ingest: all, metrics, dashboards, alerts",
                        "enum": ["all", "metrics", "dashboards", "alerts"],
                        "default": "all",
                    },
                },
            },
        ),
    ]
