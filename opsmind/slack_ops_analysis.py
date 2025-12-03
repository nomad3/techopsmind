"""
Slack Ops Channel Pattern Analysis Module
Analyzes operational messages from #apps-ops2 to identify patterns and recurring issues
"""
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from collections import Counter, defaultdict
import json

from .slack_ops_ingestion import SlackOpsIngestion
from .utils import logger

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class OpsPatternAnalyzer:
    """Analyzes ops channel messages for patterns, recurring issues, and insights"""

    def __init__(self):
        self.ingestion = SlackOpsIngestion()

        # Initialize Gemini if available
        self.gemini_available = False
        gemini_key = os.getenv("GEMINI_API_KEY")
        if GEMINI_AVAILABLE and gemini_key:
            genai.configure(api_key=gemini_key)
            self.model = genai.GenerativeModel('gemini-pro')
            self.gemini_available = True
            logger.info("Gemini AI configured for analysis")
        else:
            logger.warning("Gemini AI not available - will use basic analysis only")

    def get_all_messages(self) -> List[Dict]:
        """Retrieve all messages from vector store"""
        try:
            collection = self.ingestion.ops_collection
            all_data = collection.get()

            messages = []
            if all_data["documents"]:
                for i in range(len(all_data["documents"])):
                    messages.append({
                        "content": all_data["documents"][i],
                        "metadata": all_data["metadatas"][i]
                    })

            logger.info(f"Retrieved {len(messages)} messages for analysis")
            return messages

        except Exception as e:
            logger.error(f"Error retrieving messages: {e}")
            return []

    def analyze_message_types(self, messages: List[Dict]) -> Dict:
        """Analyze distribution of message types"""
        type_counts = Counter()
        type_by_month = defaultdict(lambda: Counter())

        for msg in messages:
            metadata = msg.get("metadata", {})
            msg_type = metadata.get("message_type", "general")
            timestamp = metadata.get("timestamp")

            type_counts[msg_type] += 1

            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp)
                    month_key = dt.strftime("%Y-%m")
                    type_by_month[month_key][msg_type] += 1
                except:
                    pass

        return {
            "total_by_type": dict(type_counts),
            "by_month": {month: dict(counts) for month, counts in type_by_month.items()}
        }

    def analyze_incident_patterns(self, messages: List[Dict]) -> Dict:
        """Analyze incident-related messages for patterns"""
        incidents = [msg for msg in messages if msg.get("metadata", {}).get("message_type") == "incident"]

        # Extract keywords from incident messages
        incident_keywords = Counter()
        incident_by_hour = Counter()
        incident_by_day = Counter()

        for incident in incidents:
            content = incident.get("content", "").lower()
            metadata = incident.get("metadata", {})

            # Extract common incident keywords
            keywords = ["database", "replication", "jboss", "heap", "disk", "cpu", "memory",
                       "network", "timeout", "haproxy", "clob", "backup", "jenkins"]

            for keyword in keywords:
                if keyword in content:
                    incident_keywords[keyword] += 1

            # Time analysis
            timestamp = metadata.get("timestamp")
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp)
                    incident_by_hour[dt.hour] += 1
                    incident_by_day[dt.strftime("%A")] += 1
                except:
                    pass

        return {
            "total_incidents": len(incidents),
            "top_keywords": dict(incident_keywords.most_common(15)),
            "by_hour_of_day": dict(sorted(incident_by_hour.items())),
            "by_day_of_week": dict(incident_by_day)
        }

    def analyze_user_contributions(self, messages: List[Dict]) -> Dict:
        """Analyze user participation patterns"""
        user_stats = defaultdict(lambda: {"total": 0, "by_type": Counter()})

        for msg in messages:
            metadata = msg.get("metadata", {})
            user_name = metadata.get("user_name", "Unknown")
            msg_type = metadata.get("message_type", "general")

            user_stats[user_name]["total"] += 1
            user_stats[user_name]["by_type"][msg_type] += 1

        # Convert to regular dict and sort
        user_summary = {}
        for user, stats in user_stats.items():
            user_summary[user] = {
                "total_messages": stats["total"],
                "by_type": dict(stats["by_type"])
            }

        # Get top contributors
        top_contributors = sorted(user_summary.items(), key=lambda x: x[1]["total_messages"], reverse=True)[:15]

        return {
            "unique_users": len(user_summary),
            "top_contributors": {user: data for user, data in top_contributors}
        }

    def find_recurring_issues(self, messages: List[Dict]) -> Dict:
        """Identify recurring issues using semantic search"""
        # Get incident and question messages
        problem_messages = [
            msg for msg in messages
            if msg.get("metadata", {}).get("message_type") in ["incident", "question"]
        ]

        # Common issues to search for
        issue_patterns = {
            "database_replication_lag": "database replication lag slow behind master",
            "jvm_heap_issues": "jvm heap memory outofmemory garbage collection",
            "disk_space": "disk space full running out storage",
            "haproxy_backend_down": "haproxy backend down unavailable",
            "deployment_failures": "deployment failed error release",
            "network_timeouts": "timeout connection refused network unreachable",
            "backup_failures": "backup failed error missing",
            "clob_performance": "clob latency slow performance",
            "jenkins_build_failures": "jenkins build failed error"
        }

        recurring_issues = {}

        for issue_name, search_query in issue_patterns.items():
            # Search for similar messages
            results = self.ingestion.search_ops_messages(search_query, n_results=20)

            if len(results) > 3:  # At least 3 mentions to be "recurring"
                # Extract timestamps
                timestamps = []
                for result in results:
                    ts = result.get("metadata", {}).get("timestamp")
                    if ts:
                        try:
                            timestamps.append(datetime.fromisoformat(ts))
                        except:
                            pass

                if timestamps:
                    timestamps.sort()
                    recurring_issues[issue_name] = {
                        "count": len(results),
                        "first_seen": timestamps[0].isoformat() if timestamps else None,
                        "last_seen": timestamps[-1].isoformat() if timestamps else None,
                        "sample_messages": [r.get("content", "")[:150] for r in results[:3]]
                    }

        return recurring_issues

    def analyze_with_gemini(self, messages: List[Dict], sample_size: int = 100) -> Optional[str]:
        """Use Gemini AI to provide advanced pattern analysis"""
        if not self.gemini_available:
            return None

        try:
            # Sample recent messages for analysis
            recent_messages = sorted(
                messages,
                key=lambda x: x.get("metadata", {}).get("timestamp", ""),
                reverse=True
            )[:sample_size]

            # Prepare text for AI analysis
            message_text = "\n\n".join([
                f"[{msg.get('metadata', {}).get('message_type', 'general')}] "
                f"{msg.get('content', '')[:200]}"
                for msg in recent_messages
            ])

            prompt = f"""
You are an SRE analyst reviewing operational messages from a 24/7 infrastructure team managing 1,122 servers across 6 datacenters.

Analyze the following operational messages from #apps-ops2 channel and provide insights:

{message_text}

Please provide:
1. Top 5 recurring issues or patterns
2. Potential root causes
3. Recommendations for automation or process improvements
4. Areas requiring attention

Keep your analysis concise and actionable (max 500 words).
"""

            response = self.model.generate_content(prompt)
            return response.text

        except Exception as e:
            logger.error(f"Error in Gemini analysis: {e}")
            return None

    def generate_report(self) -> Dict:
        """Generate comprehensive analysis report"""
        logger.info("Starting ops channel pattern analysis...")

        # Get statistics
        stats = self.ingestion.get_stats()
        if stats["status"] != "success":
            return {
                "status": "error",
                "error": "No data available",
                "message": "Run ingestion first: poetry run python -m integral_sre.slack_ops_ingestion ingest 180"
            }

        # Get all messages
        messages = self.get_all_messages()
        if not messages:
            return {
                "status": "error",
                "error": "No messages found"
            }

        # Perform analyses
        logger.info("Analyzing message types...")
        message_type_analysis = self.analyze_message_types(messages)

        logger.info("Analyzing incident patterns...")
        incident_analysis = self.analyze_incident_patterns(messages)

        logger.info("Analyzing user contributions...")
        user_analysis = self.analyze_user_contributions(messages)

        logger.info("Finding recurring issues...")
        recurring_issues = self.find_recurring_issues(messages)

        # AI analysis
        ai_insights = None
        if self.gemini_available:
            logger.info("Generating AI insights...")
            ai_insights = self.analyze_with_gemini(messages)

        report = {
            "status": "success",
            "generated_at": datetime.now().isoformat(),
            "data_summary": {
                "total_messages": len(messages),
                "date_range": {
                    "oldest": stats.get("oldest_message"),
                    "newest": stats.get("newest_message")
                },
                "unique_users": stats.get("unique_users")
            },
            "message_type_analysis": message_type_analysis,
            "incident_analysis": incident_analysis,
            "user_contributions": user_analysis,
            "recurring_issues": recurring_issues,
            "ai_insights": ai_insights
        }

        return report

    def save_report(self, report: Dict, output_path: str = "ops_analysis_report.json"):
        """Save analysis report to file"""
        try:
            with open(output_path, 'w') as f:
                json.dump(report, f, indent=2)
            logger.info(f"Report saved to {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"Error saving report: {e}")
            return None

    def format_report_markdown(self, report: Dict) -> str:
        """Format analysis report as Markdown"""
        if report.get("status") != "success":
            return f"# Error\n\n{report.get('error', 'Unknown error')}\n\n{report.get('message', '')}"

        data = report["data_summary"]
        types = report["message_type_analysis"]
        incidents = report["incident_analysis"]
        users = report["user_contributions"]
        recurring = report["recurring_issues"]
        ai = report.get("ai_insights")

        md = f"""# Ops Channel Pattern Analysis Report

**Generated**: {report['generated_at']}
**Channel**: #apps-ops2
**Analysis Period**: {data['date_range']['oldest']} to {data['date_range']['newest']}

---

## Executive Summary

- **Total Messages Analyzed**: {data['total_messages']:,}
- **Unique Contributors**: {data['unique_users']}
- **Incidents Detected**: {incidents['total_incidents']}
- **Recurring Issues Found**: {len(recurring)}

---

## Message Type Distribution

"""
        # Message types
        total_by_type = types["total_by_type"]
        for msg_type, count in sorted(total_by_type.items(), key=lambda x: x[1], reverse=True):
            percentage = (count / data['total_messages']) * 100
            md += f"- **{msg_type.title()}**: {count:,} ({percentage:.1f}%)\n"

        md += "\n---\n\n## Incident Analysis\n\n"

        # Top incident keywords
        md += "### Most Common Incident Keywords\n\n"
        for keyword, count in list(incidents['top_keywords'].items())[:10]:
            md += f"- **{keyword}**: {count} incidents\n"

        # Peak incident times
        md += "\n### Peak Incident Hours (GMT)\n\n"
        hour_counts = incidents['by_hour_of_day']
        if hour_counts:
            top_hours = sorted(hour_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            for hour, count in top_hours:
                md += f"- **{hour:02d}:00-{hour:02d}:59**: {count} incidents\n"

        # Day of week
        md += "\n### Incidents by Day of Week\n\n"
        for day, count in incidents['by_day_of_week'].items():
            md += f"- **{day}**: {count} incidents\n"

        md += "\n---\n\n## Recurring Issues\n\n"

        if recurring:
            for issue_name, data in recurring.items():
                issue_title = issue_name.replace("_", " ").title()
                md += f"### {issue_title}\n\n"
                md += f"- **Occurrences**: {data['count']}\n"
                md += f"- **First Seen**: {data['first_seen'][:10] if data['first_seen'] else 'N/A'}\n"
                md += f"- **Last Seen**: {data['last_seen'][:10] if data['last_seen'] else 'N/A'}\n"
                md += f"\n**Sample Messages**:\n"
                for sample in data['sample_messages']:
                    md += f"- {sample}...\n"
                md += "\n"
        else:
            md += "No recurring issues detected (threshold: 3+ occurrences)\n\n"

        md += "---\n\n## Top Contributors\n\n"

        top_users = list(users['top_contributors'].items())[:10]
        for user, user_data in top_users:
            md += f"### {user}\n\n"
            md += f"- **Total Messages**: {user_data['total_messages']}\n"
            md += f"- **By Type**: {', '.join([f'{k}: {v}' for k, v in user_data['by_type'].items()])}\n\n"

        # AI Insights
        if ai:
            md += "---\n\n## AI-Powered Insights\n\n"
            md += ai
            md += "\n"

        md += "\n---\n\n## Recommendations\n\n"

        # Generate recommendations based on data
        md += "### Based on Pattern Analysis\n\n"

        # Check for high incident keywords
        top_keyword = list(incidents['top_keywords'].items())[0] if incidents['top_keywords'] else None
        if top_keyword:
            md += f"1. **{top_keyword[0].title()} Issues**: {top_keyword[1]} incidents mentioned '{top_keyword[0]}'. "
            md += f"Consider creating automated monitoring and alerting for {top_keyword[0]}-related metrics.\n\n"

        # Check for time patterns
        if hour_counts:
            peak_hour = max(hour_counts.items(), key=lambda x: x[1])
            md += f"2. **Peak Incident Time**: Most incidents occur around {peak_hour[0]:02d}:00 GMT. "
            md += f"Ensure adequate staffing and monitoring during this period.\n\n"

        # Check for recurring issues
        if recurring:
            top_recurring = max(recurring.items(), key=lambda x: x[1]['count'])
            issue_name = top_recurring[0].replace("_", " ")
            md += f"3. **Recurring Issue**: {issue_name.title()} appears {top_recurring[1]['count']} times. "
            md += f"Investigate root cause and implement permanent fix.\n\n"

        md += "---\n\n"
        md += "*Report generated by Integral SRE Assistant - Ops Channel Analysis Module*\n"

        return md


def main():
    """CLI for ops pattern analysis"""
    from rich.console import Console
    from rich.markdown import Markdown
    import sys

    console = Console()

    console.print("\n🔍 [bold blue]Ops Channel Pattern Analysis[/bold blue]\n")

    analyzer = OpsPatternAnalyzer()

    # Generate report
    with console.status("[bold green]Analyzing patterns...[/bold green]"):
        report = analyzer.generate_report()

    if report.get("status") != "success":
        console.print(f"[red]Error: {report.get('error')}[/red]")
        console.print(f"[yellow]{report.get('message', '')}[/yellow]")
        return 1

    # Format as markdown
    markdown_report = analyzer.format_report_markdown(report)

    # Save reports
    json_path = analyzer.save_report(report, "ops_analysis_report.json")

    with open("ops_analysis_report.md", "w") as f:
        f.write(markdown_report)

    console.print(f"[green]✅ Reports generated:[/green]")
    console.print(f"  - ops_analysis_report.json")
    console.print(f"  - ops_analysis_report.md")
    console.print()

    # Display report
    console.print(Markdown(markdown_report))

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
