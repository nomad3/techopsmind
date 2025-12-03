#!/usr/bin/env python
"""
Generate Master Daily Shift Check Page
Uses RAG to analyze existing Confluence patterns and create a comprehensive daily shift check

This demonstrates:
1. RAG-based pattern extraction
2. Intelligent synthesis of company knowledge
3. Ready-to-publish Confluence page
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from datetime import datetime

# Load environment
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

console = Console()


def analyze_company_patterns(kb):
    """
    Step 1: Analyze existing documentation to extract patterns
    """
    console.print("\n[bold blue]Step 1: Analyzing Company Patterns[/bold blue]\n")

    queries = [
        "shift start procedures daily checks",
        "system health monitoring checklist",
        "alert handling procedures",
        "database monitoring best practices",
        "service restart procedures",
        "incident response checklist",
        "on-call responsibilities",
        "weekly restart procedures",
        "nagios monitoring configuration",
        "critical services to monitor"
    ]

    all_patterns = []

    for query in queries:
        console.print(f"[cyan]Analyzing:[/cyan] {query}")
        results = kb.search(query, n_results=3)

        if results:
            all_patterns.append({
                'query': query,
                'results': results
            })
            console.print(f"  ✓ Found {len(results)} relevant documents")

    return all_patterns


def extract_critical_components(patterns):
    """
    Step 2: Extract critical components from patterns
    """
    console.print("\n[bold blue]Step 2: Extracting Critical Components[/bold blue]\n")

    critical_components = {
        'datacenters': set(),
        'services': set(),
        'databases': set(),
        'monitoring_tools': set(),
        'alert_codes': set(),
        'procedures': []
    }

    # Extract from all patterns
    for pattern in patterns:
        for result in pattern['results']:
            content = result['content'].lower()

            # Extract datacenters
            for dc in ['singapore', 'sg', 'new york', 'ny', 'london', 'ldn', 'tokyo', 'tyo']:
                if dc in content:
                    critical_components['datacenters'].add(dc.upper())

            # Extract services
            for service in ['rabbitmq', 'nagios', 'smtp', 'postgres', 'redis', 'nginx']:
                if service in content:
                    critical_components['services'].add(service)

            # Extract databases
            for db in ['postgresql', 'postgres', 'mysql', 'redis', 'mongodb']:
                if db in content:
                    critical_components['databases'].add(db)

            # Extract monitoring tools
            for tool in ['nagios', 'grafana', 'prometheus', 'pagerduty', 'cloudwatch']:
                if tool in content:
                    critical_components['monitoring_tools'].add(tool)

            # Extract alert codes
            import re
            alert_codes = re.findall(r'[A-Z]{2,3}-[A-Z]{2}-\d{3}', content)
            critical_components['alert_codes'].update(alert_codes)

    # Display findings
    console.print("[green]Critical Components Found:[/green]\n")
    console.print(f"  Datacenters: {', '.join(sorted(critical_components['datacenters']))}")
    console.print(f"  Services: {', '.join(sorted(critical_components['services']))}")
    console.print(f"  Databases: {', '.join(sorted(critical_components['databases']))}")
    console.print(f"  Monitoring Tools: {', '.join(sorted(critical_components['monitoring_tools']))}")
    console.print(f"  Alert Codes: {', '.join(sorted(list(critical_components['alert_codes'])[:5]))}...")

    return critical_components


def generate_shift_check_page(patterns, components):
    """
    Step 3: Generate comprehensive shift check page
    """
    console.print("\n[bold blue]Step 3: Generating Master Shift Check Page[/bold blue]\n")

    # Get current date for the page
    today = datetime.now().strftime("%Y-%m-%d")

    # Build the page content
    page_content = f"""# Master Daily Shift Check - SRE Operations

**Generated:** {today}
**Purpose:** Comprehensive daily shift checklist based on company patterns and critical systems
**Frequency:** Start of every shift
**Estimated Time:** 30 minutes

---

## 🎯 Quick Overview

This checklist ensures all critical systems are healthy at shift start. Complete each section and document any issues.

**Status Colors:**
- 🟢 **GREEN:** All systems normal
- 🟡 **YELLOW:** Warning/degraded performance
- 🔴 **RED:** Critical issue requiring immediate action

---

## 1️⃣ Pre-Check Preparation (5 minutes)

### 1.1 Review Handoff Notes
- [ ] Read previous shift handoff in `#sre-handoff` Slack channel
- [ ] Note any ongoing incidents or investigations
- [ ] Check for any scheduled maintenance windows
- [ ] Review action items assigned to current shift

### 1.2 Access Verification
- [ ] Confirm VPN connection (if remote)
- [ ] Verify access to monitoring dashboards
- [ ] Check PagerDuty on-call schedule
- [ ] Test Slack notifications

---

## 2️⃣ Global Infrastructure Check (10 minutes)

### 2.1 Multi-Datacenter Status
Check each datacenter's health:

"""

    # Add datacenter checks if found
    datacenters = sorted(components['datacenters'])
    if datacenters:
        for dc in datacenters:
            page_content += f"""
#### {dc} Datacenter
- [ ] All hosts responding to ping
- [ ] No critical Nagios alerts
- [ ] Network latency within normal range (<50ms intra-DC)
- [ ] Load balancers operational
- [ ] VPN tunnels UP
"""

    page_content += """
### 2.2 Cross-Datacenter Connectivity
- [ ] Inter-datacenter latency acceptable (<200ms)
- [ ] Replication lag within limits (<1 minute)
- [ ] DNS resolution working across all DCs
- [ ] Firewall rules allowing traffic

---

## 3️⃣ Critical Services Health (10 minutes)

### 3.1 Core Services
"""

    # Add service checks
    services = sorted(components['services'])
    service_checks = {
        'rabbitmq': ['Queue depth < 1000', 'No dead letters', 'All nodes in cluster', 'Memory usage < 80%'],
        'nagios': ['Monitoring service UP', 'No stale checks (>5 min)', 'Alert notifications working'],
        'smtp': ['Port 25/587 responding', 'Mail queue empty', 'No connection errors'],
        'postgres': ['Connection pool < 80%', 'Replication lag < 1s', 'No long-running queries', 'Disk space > 20%'],
        'redis': ['Memory usage < 80%', 'All masters responding', 'Persistence enabled', 'No evicted keys'],
        'nginx': ['All upstream servers healthy', 'Response time < 200ms', 'Error rate < 1%']
    }

    for service in services:
        if service in service_checks:
            page_content += f"""
#### {service.upper()}
"""
            for check in service_checks[service]:
                page_content += f"- [ ] {check}\n"

    page_content += """
### 3.2 Database Health
"""

    # Add database checks
    databases = sorted(components['databases'])
    db_checks = {
        'postgresql': [
            'All primary databases UP',
            'Read replicas synchronized',
            'Connection pool utilization < 80%',
            'No blocked queries',
            'Disk space > 20% free',
            'Backup completion verified'
        ],
        'redis': [
            'All Redis nodes responding',
            'Memory usage < 80%',
            'Persistence/AOF enabled',
            'No network issues'
        ],
        'mysql': [
            'Master/slave replication healthy',
            'No replication lag',
            'InnoDB buffer pool optimized',
            'Slow query log reviewed'
        ]
    }

    for db in databases:
        db_key = db.lower()
        if db_key in db_checks:
            page_content += f"""
#### {db.upper()}
"""
            for check in db_checks[db_key]:
                page_content += f"- [ ] {check}\n"

    page_content += """
---

## 4️⃣ Monitoring & Alerting (5 minutes)

### 4.1 Alert Review
"""

    # Add monitoring tools
    monitoring_tools = sorted(components['monitoring_tools'])
    for tool in monitoring_tools:
        page_content += f"""
#### {tool.capitalize()}
- [ ] Dashboard accessible and loading
- [ ] No stale metrics (last update < 5 minutes)
- [ ] Alert routing configured correctly
- [ ] No silenced alerts from previous shift
"""

    page_content += """
### 4.2 Recent Alerts
- [ ] Review last 24 hours of alerts in Slack `#fxcloudwatch-alert`
- [ ] Check for alert patterns or trends
- [ ] Verify all alerts were acknowledged and resolved
- [ ] Document any recurring issues

### 4.3 Common Alert Codes
Check status of frequently occurring alerts:

"""

    # Add alert codes
    alert_codes = sorted(list(components['alert_codes'])[:5])
    for code in alert_codes:
        page_content += f"- [ ] **{code}**: No active alerts\n"

    page_content += """
---

## 5️⃣ Capacity & Performance (3 minutes)

### 5.1 Resource Utilization
Check across all critical servers:

- [ ] **CPU Usage:** < 80% average
- [ ] **Memory Usage:** < 85% with swap < 10%
- [ ] **Disk Space:** > 20% free on all critical volumes
- [ ] **Network Bandwidth:** < 70% utilization

### 5.2 Performance Metrics
- [ ] API response times within SLA (<500ms)
- [ ] Database query performance normal
- [ ] Cache hit ratio > 90%
- [ ] No connection pool exhaustion

---

## 6️⃣ Scheduled Tasks & Maintenance (2 minutes)

### 6.1 Verify Scheduled Jobs
- [ ] Backup jobs completed successfully (check logs)
- [ ] ETL/data pipeline jobs running on schedule
- [ ] Certificate expiration > 30 days for all services
- [ ] License renewals current

### 6.2 Upcoming Maintenance
- [ ] Check calendar for today's deployments
- [ ] Verify maintenance windows for the week
- [ ] Confirm no conflicting change requests
- [ ] Review Sunday restart runbook if applicable

---

## 7️⃣ Security & Compliance (2 minutes)

### 7.1 Security Checks
- [ ] No unauthorized access attempts in logs
- [ ] VPN users count matches expected
- [ ] No expired or expiring certificates (< 30 days)
- [ ] Firewall rules unchanged (no unauthorized modifications)

### 7.2 Audit Trail
- [ ] Review recent user access logs
- [ ] Check for any privilege escalations
- [ ] Verify backup encryption enabled
- [ ] Confirm compliance monitoring active

---

## 8️⃣ Documentation & Communication (3 minutes)

### 8.1 Update Status
- [ ] Post shift start confirmation in `#sre-ops`
- [ ] Update on-call status in PagerDuty
- [ ] Document any issues found in shift log
- [ ] Update team dashboard with shift status

### 8.2 Handoff Preparation
Start documenting for end-of-shift handoff:
- [ ] Note any abnormal events during checks
- [ ] Document temporary fixes or workarounds
- [ ] List items requiring follow-up
- [ ] Prepare action items for next shift

---

## 🚨 Escalation Procedures

### When to Escalate
Escalate immediately if:
- ❌ Any datacenter completely unreachable
- ❌ Critical database DOWN
- ❌ Multiple services failing simultaneously
- ❌ Customer-impacting outage
- ❌ Security breach suspected

### Escalation Path
1. **L1 - Primary On-Call SRE** (You)
2. **L2 - Senior SRE / Team Lead** (via PagerDuty)
3. **L3 - Engineering Manager** (for P1 incidents)
4. **L4 - VP Engineering** (for major outages)

### Incident Creation
```
1. Create incident channel: #incident-YYYY-MM-DD
2. Page on-call lead via PagerDuty
3. Post status page update (for customer impact)
4. Log all actions in incident timeline
```

---

## 📊 Shift Check Summary

**Completion Time:** ________ minutes

**Overall Status:**
- [ ] 🟢 GREEN - All systems healthy, no issues
- [ ] 🟡 YELLOW - Minor issues, documented and monitored
- [ ] 🔴 RED - Critical issues, escalated

**Issues Found:**
```
[Document any issues, warnings, or abnormalities here]
```

**Actions Taken:**
```
[Document any fixes, restarts, or interventions performed]
```

**Handoff Notes for Next Shift:**
```
[Important information for the next engineer]
```

---

## 📚 Reference Links

### Dashboards
"""

    # Add tool-specific dashboard links
    for tool in monitoring_tools:
        if tool == 'grafana':
            page_content += "- [Grafana Multi-DC Dashboard](https://grafana.integral.com/multi-dc)\n"
        elif tool == 'nagios':
            page_content += "- [Nagios Status](https://nagios.integral.com/)\n"
        elif tool == 'prometheus':
            page_content += "- [Prometheus Alerts](https://prometheus.integral.com/)\n"

    page_content += """
### Runbooks
- [Sunday Restart Runbook](https://integraldev.atlassian.net/wiki/spaces/SA/pages/58818566)
- [Host Down Alert Handling](https://integraldev.atlassian.net/wiki/spaces/SA/pages/15826962)
- [Incident Escalation Procedures](https://integraldev.atlassian.net/wiki/spaces/SRE/pages/demo-003)

### Communication Channels
- **Slack:** `#sre-ops` (general), `#sre-handoff` (shift handoff), `#fxcloudwatch-alert` (alerts)
- **PagerDuty:** On-call schedule and escalations
- **Confluence:** SRE Apps space for procedures

---

## 🔄 Continuous Improvement

This checklist is a living document. If you find:
- Missing critical checks
- Outdated procedures
- New services to monitor

Please update this page or notify the SRE team in `#sre-ops`.

**Last Updated:** {today}
**Maintained By:** SRE Team
**Review Frequency:** Monthly
"""

    return page_content


def save_confluence_page(content):
    """
    Step 4: Save as ready-to-publish Confluence page
    """
    console.print("\n[bold blue]Step 4: Saving Confluence Page[/bold blue]\n")

    # Save as markdown
    output_file = "Master_Daily_Shift_Check.md"
    with open(output_file, 'w') as f:
        f.write(content)

    console.print(f"[green]✅ Saved to:[/green] {output_file}")

    # Also save as HTML for Confluence
    html_file = "Master_Daily_Shift_Check.html"

    # Convert markdown to basic HTML (Confluence compatible)
    html_body = content.replace('# ', '<h1>').replace('\n## ', '</h1>\n<h2>').replace('\n### ', '</h2>\n<h3>')
    html_content = f"""<html>
<head><title>Master Daily Shift Check - SRE Operations</title></head>
<body>
{html_body}
</body>
</html>"""

    with open(html_file, 'w') as f:
        f.write(html_content)

    console.print(f"[green]✅ Saved HTML:[/green] {html_file}")

    return output_file


def display_preview(content):
    """
    Step 5: Display preview of generated page
    """
    console.print("\n[bold blue]Step 5: Preview of Generated Page[/bold blue]\n")

    # Show first 2000 characters
    preview = content[:2000] + "\n\n... [truncated, see full file for complete content] ..."

    console.print(Panel(
        Markdown(preview),
        title="Master Daily Shift Check Preview",
        border_style="green"
    ))


def main():
    """
    Main execution
    """
    console.print("\n")
    console.print(Panel.fit(
        "[bold blue]Master Daily Shift Check Generator[/bold blue]\n"
        "Analyzing your Confluence data to create company-specific procedures",
        border_style="blue"
    ))

    try:
        # Initialize knowledge base
        from integral_sre.knowledge_base import KnowledgeBase

        console.print("\n[cyan]Loading knowledge base...[/cyan]")
        kb = KnowledgeBase()

        console.print(f"[green]✓ Loaded {kb.get_stats()['total_documents']} documents[/green]")

        # Step 1: Analyze patterns
        patterns = analyze_company_patterns(kb)

        # Step 2: Extract critical components
        components = extract_critical_components(patterns)

        # Step 3: Generate page
        page_content = generate_shift_check_page(patterns, components)

        # Step 4: Save page
        output_file = save_confluence_page(page_content)

        # Step 5: Display preview
        display_preview(page_content)

        # Summary
        console.print("\n" + "="*80)
        console.print("[bold green]✅ Generation Complete![/bold green]")
        console.print("="*80 + "\n")

        console.print("[cyan]Generated Files:[/cyan]")
        console.print(f"  • {output_file} (Markdown)")
        console.print(f"  • Master_Daily_Shift_Check.html (HTML)")

        console.print("\n[cyan]Next Steps:[/cyan]")
        console.print("  1. Review the generated checklist")
        console.print("  2. Customize as needed for your team")
        console.print("  3. Upload to Confluence (SA or SRE space)")
        console.print("  4. Share with SRE team in #sre-ops")

        console.print("\n[cyan]Key Features:[/cyan]")
        console.print(f"  ✓ Based on analysis of {len(patterns)} document categories")
        console.print(f"  ✓ Includes {len(components['datacenters'])} datacenters")
        console.print(f"  ✓ Monitors {len(components['services'])} critical services")
        console.print(f"  ✓ Tracks {len(components['databases'])} database systems")
        console.print(f"  ✓ Integrates {len(components['monitoring_tools'])} monitoring tools")
        console.print("  ✓ ~30 minute completion time")
        console.print("  ✓ Company-specific patterns and procedures")

        return 0

    except Exception as e:
        console.print(f"\n[red]❌ Error: {e}[/red]")
        import traceback
        console.print(traceback.format_exc())
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
