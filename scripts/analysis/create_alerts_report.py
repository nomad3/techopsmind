"""
Generate Critical Alerts Analysis Report
Analyzes 1,000 alerts from #critical-alerts-review channel
"""
import chromadb
from chromadb.config import Settings
from collections import Counter, defaultdict
from datetime import datetime
import json
import re

def parse_alert_message(text):
    """Parse alert message to extract details"""
    # Extract content from wrapper if present
    if "Content:" in text:
        content_match = re.search(r'Content: (.+)', text)
        if content_match:
            text = content_match.group(1)

    # Extract region - match the actual format in alerts
    region = "unknown"
    if "PROD-NYC" in text or "NY4" in text or "PROD-NY" in text:
        region = "NYC"
    elif "PROD-LDN" in text or "LD4" in text or "PROD-LON" in text:
        region = "LDN"
    elif "PROD-SG" in text or "PROD-SIN" in text or "SG" in text:
        region = "SG"
    elif "PROD-TY" in text or "PROD-TOK" in text or "TY3" in text or "PROD-TYO" in text:
        region = "TYO"
    elif "PROD-UAT" in text or "UAT" in text:
        region = "UAT"
    elif "PROD-DR" in text or "DR" in text:
        region = "DR"

    # Extract severity
    severity = "unknown"
    if "Severity 3" in text or "SEV3" in text:
        severity = "SEV3"
    elif "Severity 2" in text or "SEV2" in text:
        severity = "SEV2"
    elif "Severity 1" in text or "SEV1" in text:
        severity = "SEV1"
    elif "CRITICAL" in text.upper():
        severity = "CRITICAL"

    # Extract service/component from hostname in parentheses
    # Format: "error on LUADAP42 (lpapp..."  or "error on TUADAP3 (tpapp..."
    service = "unknown"
    hostname = None

    # Try to extract hostname from parentheses
    hostname_match = re.search(r'\(([a-z]{2,}[a-z0-9]+)', text.lower())
    if hostname_match:
        hostname = hostname_match.group(1)

        # Categorize by hostname prefix
        if any(x in hostname for x in ['db', 'mysql', 'mongo']):
            service = "database"
        elif any(x in hostname for x in ['app', 'jboss']):
            service = "application"
        elif any(x in hostname for x in ['adp', 'adapter']):
            service = "adapter"
        elif 'clob' in hostname:
            service = "clob"
        elif any(x in hostname for x in ['ha', 'proxy', 'lb']):
            service = "haproxy"
        elif 'jenk' in hostname:
            service = "jenkins"
        elif 'backup' in hostname:
            service = "backup"
        elif 'rabbit' in hostname:
            service = "messaging"
        else:
            # Fallback to keyword search
            content_lower = text.lower()
            services_map = {
                "database": ["database", "mysql", "db", "replication"],
                "jboss": ["jboss", "java", "heap"],
                "haproxy": ["haproxy", "loadbalancer", "backend"],
                "clob": ["clob", "lclobvs"],
                "adapter": ["adapter", "adp"],
                "jenkins": ["jenkins", "build"],
                "backup": ["backup"],
                "messaging": ["rabbit", "mq"],
                "network": ["network", "timeout", "connection"]
            }
            for svc, keywords in services_map.items():
                if any(keyword in content_lower for keyword in keywords):
                    service = svc
                    break

    # Extract alert code if present (e.g., CLB-XX-029)
    alert_code = None
    code_match = re.search(r'[A-Z]{2,4}-[A-Z0-9]{2}-\d{3}', text)
    if code_match:
        alert_code = code_match.group(0)

    return {
        "region": region,
        "severity": severity,
        "service": service,
        "alert_code": alert_code,
        "hostname": hostname,
        "text": text
    }

def generate_alerts_report():
    """Generate detailed alerts analysis report"""

    # Connect to ChromaDB
    client = chromadb.PersistentClient(
        path='integral_sre/data/knowledge_base',
        settings=Settings(anonymized_telemetry=False)
    )

    print("Loading critical alerts from vector store...")

    try:
        collection = client.get_collection('slack_messages')
        count = collection.count()
        print(f"Found {count} alerts\n")

        # Get all messages
        all_data = collection.get(include=['documents', 'metadatas'])

        # Parse all alerts
        alerts = []
        for i in range(len(all_data["documents"])):
            text = all_data["documents"][i]
            metadata = all_data["metadatas"][i]

            parsed = parse_alert_message(text)
            parsed["timestamp"] = metadata.get("timestamp", "")
            parsed["user"] = metadata.get("user", "")
            alerts.append(parsed)

        print(f"Analyzed {len(alerts)} alerts\n")

        # Aggregate statistics
        by_region = Counter()
        by_severity = Counter()
        by_service = Counter()
        by_hour = Counter()
        by_day = Counter()
        by_month = Counter()
        alert_codes = Counter()

        for alert in alerts:
            by_region[alert["region"]] += 1
            by_severity[alert["severity"]] += 1
            by_service[alert["service"]] += 1

            if alert["alert_code"]:
                alert_codes[alert["alert_code"]] += 1

            if alert["timestamp"]:
                try:
                    dt = datetime.fromisoformat(alert["timestamp"])
                    by_hour[dt.hour] += 1
                    by_day[dt.strftime("%A")] += 1
                    by_month[dt.strftime("%Y-%m")] += 1
                except:
                    pass

        # Generate markdown report
        top_region = max(by_region.items(), key=lambda x: x[1]) if by_region else ("unknown", 0)
        top_severity = max(by_severity.items(), key=lambda x: x[1]) if by_severity else ("unknown", 0)
        top_service = max(by_service.items(), key=lambda x: x[1]) if by_service else ("unknown", 0)

        report = f"""# Critical Alerts Analysis Report

**Generated**: {datetime.now().isoformat()}
**Source**: #critical-alerts-review Channel (C08BZB7T75Y)
**Analysis Period**: Last 6 months
**Total Alerts**: {len(alerts)}

---

## Executive Summary

- **Total Alerts Analyzed**: {len(alerts):,}
- **Regions Covered**: {len([r for r in by_region if r != 'unknown'])}
- **Top Region**: {top_region[0]} ({top_region[1]} alerts)
- **Most Common Severity**: {top_severity[0]} ({top_severity[1]} alerts)
- **Top Component**: {top_service[0]} ({top_service[1]} alerts)

---

## Alerts by Region

"""

        # Regional breakdown
        sorted_regions = sorted(by_region.items(), key=lambda x: x[1], reverse=True)
        for region, count in sorted_regions:
            percentage = (count / len(alerts)) * 100
            bar = "█" * int(percentage / 3)
            report += f"- **{region}**: {count:4d} ({percentage:5.1f}%) {bar}\n"

        report += f"""
---

## Alerts by Severity

"""
        sorted_severity = sorted(by_severity.items(), key=lambda x: x[1], reverse=True)
        for severity, count in sorted_severity:
            percentage = (count / len(alerts)) * 100
            bar = "█" * int(percentage / 3)
            report += f"- **{severity}**: {count:4d} ({percentage:5.1f}%) {bar}\n"

        report += f"""
---

## Alerts by Component/Service

"""
        sorted_services = sorted(by_service.items(), key=lambda x: x[1], reverse=True)
        for service, count in sorted_services:
            if count > 0:
                percentage = (count / len(alerts)) * 100
                bar = "█" * int(percentage / 3)
                report += f"- **{service.title()}**: {count:4d} ({percentage:5.1f}%) {bar}\n"

        report += f"""
---

## Temporal Analysis

### Alerts by Hour (GMT)

"""
        sorted_hours = sorted(by_hour.items(), key=lambda x: x[1], reverse=True)[:10]
        for hour, count in sorted_hours:
            percentage = (count / len(alerts)) * 100
            bar = "█" * int(percentage / 2)
            report += f"- **{hour:02d}:00-{hour:02d}:59**: {count:3d} ({percentage:5.1f}%) {bar}\n"

        report += f"""
### Alerts by Day of Week

"""
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        for day in day_order:
            count = by_day.get(day, 0)
            if count > 0:
                percentage = (count / len(alerts)) * 100
                bar = "█" * int(percentage / 3)
                report += f"- **{day}**: {count:3d} ({percentage:5.1f}%) {bar}\n"

        report += f"""
### Alerts by Month

"""
        sorted_months = sorted(by_month.items())
        for month, count in sorted_months:
            percentage = (count / len(alerts)) * 100
            bar = "█" * int(percentage / 2)
            report += f"- **{month}**: {count:3d} ({percentage:5.1f}%) {bar}\n"

        report += f"""
---

## Top Alert Codes

"""
        if alert_codes:
            sorted_codes = sorted(alert_codes.items(), key=lambda x: x[1], reverse=True)[:15]
            for code, count in sorted_codes:
                report += f"- **{code}**: {count} occurrences\n"
        else:
            report += "No structured alert codes found in messages.\n"

        report += f"""
---

## Key Findings & Recommendations

### Critical Insights

"""

        # Generate insights (with safety checks)
        top_region_insight = max(by_region.items(), key=lambda x: x[1]) if by_region else ("unknown", 0)
        top_service_insight = max(by_service.items(), key=lambda x: x[1]) if by_service else ("unknown", 0)
        top_hour_insight = max(by_hour.items(), key=lambda x: x[1]) if by_hour else (0, 0)

        report += f"""
1. **Regional Concentration**: {top_region_insight[0]} has {top_region_insight[1]} alerts ({top_region_insight[1]/len(alerts)*100:.1f}% of total)
   - Investigate why this region generates most alerts
   - Review monitoring sensitivity for {top_region_insight[0]}
   - Check if infrastructure issues or over-alerting

2. **Component Focus**: {top_service_insight[0].title()} generates {top_service_insight[1]} alerts ({top_service_insight[1]/len(alerts)*100:.1f}%)
   - Prioritize {top_service_insight[0]} monitoring and stability
   - Review thresholds for {top_service_insight[0]} components
   - Consider automation for common {top_service_insight[0]} issues

3. **Peak Alert Time**: {top_hour_insight[0]:02d}:00 GMT has most alerts ({top_hour_insight[1]} alerts)
   - Align monitoring attention with peak times
   - Ensure adequate coverage during {top_hour_insight[0]:02d}:00-{top_hour_insight[0]+2:02d}:00 GMT window
   - Review what operational activities occur at this time

### Recommended Actions

"""

        # Find day with most alerts
        if by_day:
            busy_day = max(by_day.items(), key=lambda x: x[1])
            report += f"""
4. **Temporal Patterns**
   - {busy_day[0]} has {busy_day[1]} alerts ({busy_day[1]/len(alerts)*100:.1f}% of weekly alerts)
   - Review change management: Avoid deployments before high-alert days
   - Schedule preventive maintenance during low-alert periods

5. **Alert Noise Reduction**
   - Total of {len(alerts)} alerts over 6 months ≈ {len(alerts)/180:.0f} alerts/day
   - Review alert thresholds to reduce noise
   - Implement smart grouping for similar alerts
   - Create alert baseline by region and component

6. **Monitoring Improvements**
   - Top {len(alert_codes)} alert codes identified
   - Create runbook entries for common alert codes
   - Automate responses for repetitive alerts
   - Add context to alerts (affected users, business impact)
"""

        report += """
---

*Report generated by Integral SRE Assistant - Critical Alerts Analysis Module*
*Based on 1,000 alerts from #critical-alerts-review (6 months)*
"""

        return report, len(alerts)

    except Exception as e:
        return f"Error generating report: {e}", 0

if __name__ == "__main__":
    print("=" * 80)
    print("CRITICAL ALERTS ANALYSIS")
    print("=" * 80)
    print()

    report, alert_count = generate_alerts_report()

    if alert_count > 0:
        # Save report
        with open("CRITICAL_ALERTS_REPORT.md", "w") as f:
            f.write(report)

        print(f"✅ Report saved to: CRITICAL_ALERTS_REPORT.md")
        print()
        print("=" * 80)
        print(report)
    else:
        print(report)
