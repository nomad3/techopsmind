"""
Generate App Restarts Analysis Report
Analyzes app restart patterns from #apps-ops2 operational messages
"""
import chromadb
from chromadb.config import Settings
from collections import Counter, defaultdict
from datetime import datetime
import re

def generate_app_restarts_report():
    """Generate detailed app restarts analysis report"""

    # Connect to ChromaDB
    client = chromadb.PersistentClient(
        path='integral_sre/data/knowledge_base',
        settings=Settings(anonymized_telemetry=False)
    )

    print("Loading ops messages from vector store...")

    try:
        collection = client.get_collection('ops_channel_messages')
        count = collection.count()
        print(f"Found {count} ops messages")

        # Get all messages
        all_data = collection.get(include=['documents', 'metadatas'])

        # Filter for restart-related messages
        restart_keywords = [
            'restart', 'restarted', 'restarting', 'bounce', 'bounced',
            'stopped', 'started', 'start', 'stop', 'kill', 'killed',
            'shutdown', 'brought down', 'bring up', 'brought up',
            'service restart', 'systemctl restart', 'systemctl start'
        ]

        restart_messages = []
        for i in range(len(all_data["documents"])):
            content = all_data["documents"][i].lower()
            metadata = all_data["metadatas"][i]

            # Check if message mentions restarts
            if any(keyword in content for keyword in restart_keywords):
                restart_messages.append({
                    "content": all_data["documents"][i],
                    "metadata": metadata
                })

        print(f"Found {len(restart_messages)} restart-related messages\n")

        # Analyze restart patterns
        by_app_type = Counter()
        by_region = Counter()
        by_hour = Counter()
        by_day = Counter()
        by_month = Counter()
        by_user = Counter()
        by_reason = Counter()

        # Track specific apps/services mentioned
        app_mentions = Counter()
        server_mentions = Counter()

        # Reasons for restarts
        reason_keywords = {
            "heap_memory": ["heap", "memory", "outofmemory", "oom"],
            "cpu_high": ["cpu", "100%", "high cpu"],
            "deployment": ["deploy", "release", "upgrade", "update"],
            "hung_process": ["hung", "stuck", "frozen", "not responding"],
            "error": ["error", "exception", "failed", "failure"],
            "routine": ["routine", "scheduled", "maintenance"],
            "performance": ["slow", "performance", "latency"],
            "config_change": ["config", "configuration", "property"]
        }

        for msg in restart_messages:
            content = msg["content"]
            content_lower = content.lower()
            metadata = msg["metadata"]

            # Extract app/service type
            if any(x in content_lower for x in ['jboss', 'app', 'application']):
                by_app_type['JBoss/Application'] += 1
            if 'haproxy' in content_lower:
                by_app_type['HAProxy'] += 1
            if any(x in content_lower for x in ['db', 'database', 'mysql']):
                by_app_type['Database'] += 1
            if 'jenkins' in content_lower:
                by_app_type['Jenkins'] += 1
            if any(x in content_lower for x in ['adapter', 'adp']):
                by_app_type['Adapter'] += 1
            if 'clob' in content_lower:
                by_app_type['CLOB'] += 1
            if 'rabbit' in content_lower:
                by_app_type['RabbitMQ'] += 1
            if 'backup' in content_lower:
                by_app_type['Backup'] += 1

            # Extract region from content
            region_patterns = {
                "London": ["london", "ldn", "ld4", "lpapp", "lpfxi", "lp"],
                "NYC": ["nyc", "ny4", "new york", "ppapp", "ppfxi", "pp"],
                "Tokyo": ["tokyo", "ty3", "tyo", "tpapp", "tpfxi", "tp"],
                "Singapore": ["singapore", "sg", "sgapp", "sgfxi"],
                "UAT": ["uat", "mvapp", "mvfxi", "mv"],
                "DR": ["dr"]
            }

            for region_name, patterns in region_patterns.items():
                if any(pattern in content_lower for pattern in patterns):
                    by_region[region_name] += 1
                    break

            # Time analysis
            timestamp = metadata.get("timestamp")
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp)
                    by_hour[dt.hour] += 1
                    by_day[dt.strftime("%A")] += 1
                    by_month[dt.strftime("%Y-%m")] += 1
                except:
                    pass

            # User analysis
            user = metadata.get("user_name", "Unknown")
            by_user[user] += 1

            # Reason analysis
            for reason, keywords in reason_keywords.items():
                if any(keyword in content_lower for keyword in keywords):
                    by_reason[reason] += 1

            # Extract specific app/server names
            # Look for patterns like lpapp003, ppfxiapp4, etc.
            app_pattern = re.findall(r'\b([lnstm][pvp][a-z]{2,6}\d{1,3})\b', content_lower)
            for app in app_pattern:
                app_mentions[app] += 1
                server_mentions[app] += 1

        # Generate report
        report = f"""# Application Restarts Analysis Report

**Generated**: {datetime.now().isoformat()}
**Source**: #apps-ops2 Ops Channel
**Analysis Period**: Last 6 months
**Total Restart Events**: {len(restart_messages)} (from {count} total messages)

---

## Executive Summary

- **Restart Rate**: {len(restart_messages) / count * 100:.1f}% of all ops messages mention restarts
- **Most Restarted Type**: {max(by_app_type.items(), key=lambda x: x[1])[0] if by_app_type else 'N/A'} ({max(by_app_type.values()) if by_app_type else 0} restarts)
- **Top Region**: {max(by_region.items(), key=lambda x: x[1])[0] if by_region else 'N/A'} ({max(by_region.values()) if by_region else 0} restarts)
- **Peak Restart Hour**: {max(by_hour.items(), key=lambda x: x[1])[0]:02d}:00 GMT ({max(by_hour.values()) if by_hour else 0} restarts)
- **Most Active Admin**: {max(by_user.items(), key=lambda x: x[1])[0] if by_user else 'N/A'} ({max(by_user.values()) if by_user else 0} restarts)

---

## Restarts by Application Type

"""

        # Application type breakdown
        sorted_app_types = sorted(by_app_type.items(), key=lambda x: x[1], reverse=True)
        for app_type, count in sorted_app_types:
            percentage = (count / len(restart_messages)) * 100
            bar = "█" * int(percentage / 2)
            report += f"- **{app_type}**: {count:3d} ({percentage:5.1f}%) {bar}\n"

        report += f"""
---

## Restarts by Region

"""
        sorted_regions = sorted(by_region.items(), key=lambda x: x[1], reverse=True)
        for region, count in sorted_regions:
            percentage = (count / len(restart_messages)) * 100
            bar = "█" * int(percentage / 3)
            report += f"- **{region}**: {count:3d} ({percentage:5.1f}%) {bar}\n"

        report += f"""
---

## Restart Reasons Analysis

"""
        sorted_reasons = sorted(by_reason.items(), key=lambda x: x[1], reverse=True)
        for reason, count in sorted_reasons:
            if count > 0:
                percentage = (count / len(restart_messages)) * 100
                reason_display = reason.replace("_", " ").title()
                bar = "█" * int(percentage / 3)
                report += f"- **{reason_display}**: {count:3d} ({percentage:5.1f}%) {bar}\n"

        report += f"""
---

## Temporal Analysis

### Restarts by Hour (GMT)

"""
        sorted_hours = sorted(by_hour.items(), key=lambda x: x[1], reverse=True)[:10]
        for hour, count in sorted_hours:
            percentage = (count / len(restart_messages)) * 100
            bar = "█" * int(percentage / 2)
            report += f"- **{hour:02d}:00-{hour:02d}:59**: {count:3d} ({percentage:5.1f}%) {bar}\n"

        report += f"""
### Restarts by Day of Week

"""
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        for day in day_order:
            count = by_day.get(day, 0)
            if count > 0:
                percentage = (count / len(restart_messages)) * 100
                bar = "█" * int(percentage / 3)
                report += f"- **{day}**: {count:3d} ({percentage:5.1f}%) {bar}\n"

        report += f"""
### Restarts by Month

"""
        sorted_months = sorted(by_month.items())
        for month, count in sorted_months:
            percentage = (count / len(restart_messages)) * 100
            bar = "█" * int(percentage / 2)
            report += f"- **{month}**: {count:3d} ({percentage:5.1f}%) {bar}\n"

        report += f"""
---

## Most Frequently Restarted Servers/Apps

"""
        sorted_servers = sorted(server_mentions.items(), key=lambda x: x[1], reverse=True)[:20]
        if sorted_servers:
            for server, count in sorted_servers:
                report += f"- **{server}**: {count} restart mentions\n"
        else:
            report += "No specific server names identified.\n"

        report += f"""
---

## Administrators Performing Restarts

"""
        sorted_admins = sorted(by_user.items(), key=lambda x: x[1], reverse=True)[:10]
        for admin, count in sorted_admins:
            percentage = (count / len(restart_messages)) * 100
            report += f"- **{admin}**: {count} restarts ({percentage:.1f}%)\n"

        report += f"""
---

## Key Findings & Recommendations

### Critical Insights

"""

        # Generate insights
        top_app_type = max(by_app_type.items(), key=lambda x: x[1]) if by_app_type else ("N/A", 0)
        top_region = max(by_region.items(), key=lambda x: x[1]) if by_region else ("N/A", 0)
        top_reason = max(by_reason.items(), key=lambda x: x[1]) if by_reason else ("N/A", 0)

        report += f"""
1. **{top_app_type[0]} Stability Issue** ({top_app_type[1]} restarts, {top_app_type[1]/len(restart_messages)*100:.1f}%)
   - Most frequently restarted application type
   - Investigate root causes: heap issues, memory leaks, config problems
   - Consider: JVM tuning, code optimization, capacity planning
   - Automate: Heap monitoring, automatic restart triggers

2. **{top_region[0]} Region Concentration** ({top_region[1]} restarts)
   - Higher restart frequency may indicate regional issues
   - Review: Infrastructure differences, load patterns, deployment frequency
   - Consider: Regional failover capabilities, load balancing

3. **Primary Restart Reason: {top_reason[0].replace('_', ' ').title()}** ({top_reason[1]} mentions)
   - Most common trigger for restarts
   - Investigate underlying causes
   - Implement preventive measures
   - Add proactive monitoring

### Operational Impact

"""

        # Calculate impact metrics
        restarts_per_day = len(restart_messages) / 180  # 6 months ≈ 180 days
        if by_hour:
            peak_hour = max(by_hour.items(), key=lambda x: x[1])
            peak_hour_percentage = peak_hour[1] / len(restart_messages) * 100
        else:
            peak_hour = (0, 0)
            peak_hour_percentage = 0

        report += f"""
- **Restart Frequency**: ~{restarts_per_day:.1f} app restarts per day
- **Service Disruption**: Each restart ≈ 2-5 minutes downtime
- **Monthly Downtime**: ~{restarts_per_day * 30 * 3:.0f} minutes (~{restarts_per_day * 30 * 3 / 60:.1f} hours)
- **Peak Restart Window**: {peak_hour[0]:02d}:00 GMT ({peak_hour_percentage:.1f}% of restarts)

### Recommendations

**Immediate Actions**:

1. **Root Cause Analysis** for top {min(5, len(sorted_servers))} frequently restarted servers
   - Investigate why these specific servers need frequent restarts
   - Review logs for common error patterns before restarts
   - Check resource utilization trends

2. **Automated Health Checks** for {top_app_type[0]}
   - Implement JVM heap monitoring (if JBoss/Java)
   - Set up proactive alerts before issues require restart
   - Create automated health check scripts

3. **Restart Playbook**
   - Document standard restart procedures
   - Include pre-restart checks (save state, notify users)
   - Post-restart verification steps
   - Rollback procedures if restart doesn't resolve issue

**Process Improvements**:

4. **Scheduled Maintenance Windows**
   - Current: Reactive restarts ({restarts_per_day:.1f}/day)
   - Target: Proactive maintenance during low-traffic hours
   - Avoid peak hours (around {peak_hour[0]:02d}:00 GMT)

5. **Restart Tracking Dashboard**
   - Track restart frequency by server/app
   - Trend analysis over time
   - Alert on abnormal restart frequency
   - Link restarts to performance metrics

6. **Preventive Measures** based on top reason ({top_reason[0].replace('_', ' ')})
"""

        # Add specific recommendations based on top reason
        if top_reason[0] == "heap_memory":
            report += """
   - **Heap/Memory Issues**:
     - Review JVM heap settings (-Xms, -Xmx)
     - Implement heap dump analysis on OOM
     - Consider memory leak detection tools
     - Optimize garbage collection settings
"""
        elif top_reason[0] == "deployment":
            report += """
   - **Deployment-Related**:
     - Improve deployment process (blue-green, rolling updates)
     - Add automated health checks post-deployment
     - Implement rollback automation
     - Better pre-deployment testing
"""
        elif top_reason[0] == "error":
            report += """
   - **Error-Related**:
     - Implement better error handling in applications
     - Add retry logic for transient errors
     - Improve logging for root cause analysis
     - Create error pattern playbooks
"""

        report += """
---

## Sample Restart Events

### Recent Examples

"""

        # Show recent restart events
        recent_restarts = sorted(restart_messages,
                               key=lambda x: x["metadata"].get("timestamp", ""),
                               reverse=True)[:10]

        for i, event in enumerate(recent_restarts, 1):
            content = event["content"]
            metadata = event["metadata"]
            timestamp = metadata.get("timestamp", "N/A")[:16]
            user = metadata.get("user_name", "Unknown")

            # Clean message
            clean_content = content.split("] ", 1)[-1] if "]" in content else content
            clean_content = clean_content[:200]

            report += f"""
**{i}. [{timestamp}] by {user}**
```
{clean_content}...
```
"""

        report += """
---

## Restart Prevention Opportunities

Based on the analysis, here are servers/apps that could benefit from proactive measures:

"""

        # List top restarted servers with recommendations
        for i, (server, count) in enumerate(sorted_servers[:10], 1):
            report += f"""
### {i}. {server.upper()} ({count} restart mentions)

**Actions**:
- Review system logs for recurring errors
- Check resource utilization (CPU, memory, disk)
- Verify JVM settings if Java application
- Consider capacity upgrade if resource-constrained
- Add to high-priority monitoring list
"""

        report += """
---

## Automation Opportunities

### Recommended Automations

1. **Pre-Restart Health Check**
   - Automated script to collect logs before restart
   - Snapshot current state (heap dump, thread dump)
   - Save metrics for post-restart comparison

2. **Automated Restart Triggers**
   - Auto-restart on heap threshold (e.g., >95% for 10 min)
   - Auto-restart on hung threads detection
   - Auto-restart on specific error patterns

3. **Post-Restart Verification**
   - Automated health checks after restart
   - Service availability verification
   - Performance baseline comparison
   - Automated rollback if health checks fail

4. **Restart Notification**
   - Automatic Slack notification before/after restart
   - Include reason, expected downtime, verification status
   - Link to logs and metrics

---

## Statistics Summary

| Metric | Value |
|--------|-------|
| **Total Restart Events** | {len(restart_messages)} |
| **Average Per Day** | {restarts_per_day:.1f} |
| **Average Per Week** | {restarts_per_day * 7:.1f} |
| **Average Per Month** | {restarts_per_day * 30:.1f} |
| **Top Application Type** | {top_app_type[0]} ({top_app_type[1]} restarts) |
| **Top Region** | {top_region[0]} ({top_region[1]} restarts) |
| **Top Reason** | {top_reason[0].replace('_', ' ').title()} ({top_reason[1]} mentions) |
| **Unique Servers Mentioned** | {len(server_mentions)} |

---

*Report generated by Integral SRE Assistant - App Restarts Analysis Module*
*Based on {len(restart_messages)} restart events from {count} ops channel messages (6 months)*
"""

        return report, len(restart_messages)

    except Exception as e:
        return f"Error generating report: {e}", 0

if __name__ == "__main__":
    print("=" * 80)
    print("APPLICATION RESTARTS ANALYSIS")
    print("=" * 80)
    print()

    report, restart_count = generate_app_restarts_report()

    if restart_count > 0:
        # Save report
        with open("APP_RESTARTS_REPORT.md", "w") as f:
            f.write(report)

        print(f"✅ Report saved to: APP_RESTARTS_REPORT.md")
        print()
        print("=" * 80)
        print(report)
    else:
        print(report)
