"""
Enhanced Incident Triage Module
Leverages all vector store knowledge: ops messages, alerts, Confluence docs, server inventory
"""
import os
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import google.generativeai as genai

from .knowledge_base import KnowledgeBase
from .slack_ops_ingestion import SlackOpsIngestion
from .utils import logger


class EnhancedTriage:
    """Enhanced triage using complete vector store knowledge"""

    def __init__(self):
        self.kb = KnowledgeBase()
        self.ops_ingestion = SlackOpsIngestion()

        # Initialize Gemini if available
        self.gemini_available = False
        gemini_key = os.getenv("GEMINI_API_KEY")
        if gemini_key:
            genai.configure(api_key=gemini_key)
            self.model = genai.GenerativeModel('gemini-pro')
            self.gemini_available = True
            logger.info("Gemini AI configured for enhanced triage")

    def triage_server(self, hostname: str) -> Dict:
        """
        Comprehensive triage for a server using all available knowledge

        Args:
            hostname: Server hostname (e.g., ppfximondb2, lpapp066)

        Returns:
            Dict with triage analysis
        """
        logger.info(f"Starting enhanced triage for {hostname}")

        triage_data = {
            "hostname": hostname,
            "timestamp": datetime.now().isoformat(),
            "server_info": {},
            "similar_incidents": [],
            "related_alerts": [],
            "restart_history": [],
            "confluence_docs": [],
            "recommendations": []
        }

        # 1. Get server info from inventory
        server_results = self.kb.search_inventory(hostname, n_results=1)
        if server_results:
            triage_data["server_info"] = server_results[0]
            logger.info(f"Found server: {server_results[0].get('region')} - {server_results[0].get('server_type')}")

        # 2. Search ops messages for this server (incidents, restarts, mentions)
        ops_query = f"{hostname} incident error restart problem"
        ops_results = self.ops_ingestion.search_ops_messages(ops_query, n_results=20)

        if ops_results:
            # Categorize ops messages
            for msg in ops_results:
                metadata = msg.get("metadata", {})
                msg_type = metadata.get("message_type", "general")

                if msg_type == "incident":
                    triage_data["similar_incidents"].append({
                        "timestamp": metadata.get("timestamp", ""),
                        "user": metadata.get("user_name", ""),
                        "content": msg.get("content", "")[:200],
                        "relevance": msg.get("relevance_score", 0)
                    })
                elif "restart" in msg.get("content", "").lower():
                    triage_data["restart_history"].append({
                        "timestamp": metadata.get("timestamp", ""),
                        "user": metadata.get("user_name", ""),
                        "content": msg.get("content", "")[:200]
                    })

        # 3. Search alerts for this server
        try:
            slack_collection = self.kb.client.get_collection("slack_messages")
            # Search for alerts mentioning this hostname
            alert_results = slack_collection.get(
                where={"$contains": {"document": hostname.lower()}},
                limit=10,
                include=['documents', 'metadatas']
            )

            if alert_results and alert_results.get('documents'):
                for i, doc in enumerate(alert_results['documents']):
                    metadata = alert_results['metadatas'][i] if i < len(alert_results.get('metadatas', [])) else {}
                    triage_data["related_alerts"].append({
                        "timestamp": metadata.get("timestamp", ""),
                        "content": doc[:150]
                    })
        except Exception as e:
            logger.warning(f"Could not search alerts: {e}")

        # 4. Search Confluence for relevant documentation
        server_type = triage_data["server_info"].get("server_type", "")
        service = triage_data["server_info"].get("service", "")

        doc_query = f"{server_type} {service} troubleshooting runbook"
        try:
            conf_results = self.kb.search(doc_query, n_results=3)
            if conf_results:
                for doc in conf_results:
                    triage_data["confluence_docs"].append({
                        "title": doc.get("title", ""),
                        "space": doc.get("space", ""),
                        "url": doc.get("url", ""),
                        "relevance": doc.get("relevance_score", 0)
                    })
        except Exception as e:
            logger.warning(f"Could not search Confluence: {e}")

        # 5. Generate AI recommendations if available
        if self.gemini_available:
            triage_data["ai_analysis"] = self._generate_ai_triage(hostname, triage_data)
        else:
            triage_data["ai_analysis"] = "Gemini AI not configured - set GEMINI_API_KEY for AI insights"

        return triage_data

    def _generate_ai_triage(self, hostname: str, data: Dict) -> str:
        """Generate AI-powered triage recommendations"""
        try:
            # Prepare context for AI
            server_info = data.get("server_info", {})
            incidents = data.get("similar_incidents", [])
            restarts = data.get("restart_history", [])
            alerts = data.get("related_alerts", [])

            prompt = f"""
You are an expert SRE analyzing server issues for {hostname}.

**Server Information:**
- Type: {server_info.get('server_type', 'Unknown')}
- Service: {server_info.get('service', 'Unknown')}
- Region: {server_info.get('region', 'Unknown')}
- Status: {server_info.get('status', 'Unknown')}

**Historical Incidents** ({len(incidents)} found):
"""
            for inc in incidents[:5]:
                prompt += f"\n- [{inc['timestamp'][:10]}] by {inc['user']}: {inc['content'][:100]}"

            prompt += f"""

**Restart History** ({len(restarts)} found):
"""
            for restart in restarts[:5]:
                prompt += f"\n- [{restart['timestamp'][:10]}] by {restart['user']}: {restart['content'][:100]}"

            prompt += f"""

**Related Alerts** ({len(alerts)} found):
"""
            for alert in alerts[:3]:
                prompt += f"\n- {alert['content'][:100]}"

            prompt += """

Based on this historical data, provide:
1. **Assessment**: What issues has this server had?
2. **Patterns**: Any recurring problems?
3. **Root Causes**: Likely underlying issues
4. **Immediate Actions**: What to check right now
5. **Prevention**: How to prevent future issues

Keep response concise (max 400 words).
"""

            response = self.model.generate_content(prompt)
            return response.text

        except Exception as e:
            logger.error(f"Error generating AI triage: {e}")
            return f"AI analysis failed: {str(e)}"

    def format_triage_report(self, triage_data: Dict) -> str:
        """Format triage data as markdown report"""

        hostname = triage_data["hostname"]
        server_info = triage_data.get("server_info", {})
        incidents = triage_data.get("similar_incidents", [])
        restarts = triage_data.get("restart_history", [])
        alerts = triage_data.get("related_alerts", [])
        docs = triage_data.get("confluence_docs", [])
        ai_analysis = triage_data.get("ai_analysis", "")

        report = f"""# Triage Report: {hostname}

**Generated**: {triage_data['timestamp']}

---

## Server Information

- **Hostname**: {hostname}
- **Type**: {server_info.get('server_type', 'Unknown')}
- **Service**: {server_info.get('service', 'Unknown')}
- **Region**: {server_info.get('region', 'Unknown')}
- **Status**: {server_info.get('status', 'Unknown')}
- **Environment**: {server_info.get('environment', 'Unknown')}

---

## Historical Context

### Similar Incidents ({len(incidents)} found)

"""

        if incidents:
            for i, inc in enumerate(incidents[:5], 1):
                report += f"""
**{i}. [{inc['timestamp'][:16]}] by {inc['user']}**
```
{inc['content']}
```
Relevance: {inc.get('relevance', 0):.2%}
"""
        else:
            report += "No historical incidents found for this server.\n"

        report += f"""
---

### Restart History ({len(restarts)} events)

"""

        if restarts:
            for i, restart in enumerate(restarts[:5], 1):
                report += f"""
**{i}. [{restart['timestamp'][:16]}] by {restart['user']}**
```
{restart['content']}
```
"""
        else:
            report += "No restart history found.\n"

        report += f"""
---

### Related Alerts ({len(alerts)} found)

"""

        if alerts:
            for i, alert in enumerate(alerts[:5], 1):
                report += f"{i}. {alert['content']}\n\n"
        else:
            report += "No alerts found for this server.\n"

        report += f"""
---

## Relevant Documentation

"""

        if docs:
            for doc in docs:
                report += f"- **{doc['title']}** ({doc['space']})\n"
                report += f"  {doc['url']}\n"
                report += f"  Relevance: {doc.get('relevance', 0):.2%}\n\n"
        else:
            report += "No specific documentation found. Check general runbooks.\n"

        report += f"""
---

## AI-Powered Analysis

{ai_analysis}

---

## Quick Actions

**Immediate Checks**:
1. Check current server status: `ssh {hostname} 'uptime; df -h; free -m'`
2. Review recent logs: `ssh {hostname} 'tail -100 /integral/logs/*.log'`
3. Check running processes: `ssh {hostname} 'ps aux | head -20'`

**Investigation**:
- Review {len(incidents)} similar past incidents above
- Check if patterns match current issue
- Consult {len(docs)} related documentation pages

**Escalation**:
- If problem persists > 30 min: Escalate to L2
- If critical service impact: Page on-call senior SRE
- Document findings in #apps-ops2 for team awareness

---

*Report generated by Enhanced Triage using {len(incidents) + len(alerts) + len(docs)} knowledge base entries*
"""

        return report


# CLI for testing
def main():
    """CLI for enhanced triage"""
    from rich.console import Console
    from rich.markdown import Markdown
    import sys

    console = Console()

    if len(sys.argv) < 2:
        console.print("[red]Usage: python -m integral_sre.triage_enhanced <hostname>[/red]")
        console.print("\nExample:")
        console.print("  python -m integral_sre.triage_enhanced lpmongo004")
        console.print("  python -m integral_sre.triage_enhanced ppfximondb2")
        return 1

    hostname = sys.argv[1]

    console.print(f"\n🔍 [bold blue]Enhanced Triage: {hostname}[/bold blue]\n")

    with console.status("[bold green]Analyzing server history...[/bold green]"):
        triage = EnhancedTriage()
        result = triage.triage_server(hostname)

    # Format and display
    report = triage.format_triage_report(result)

    # Save to file
    filename = f"triage_{hostname}_{datetime.now().strftime('%Y%m%d_%H%M')}.md"
    with open(filename, 'w') as f:
        f.write(report)

    console.print(f"[green]✅ Report saved to: {filename}[/green]\n")
    console.print(Markdown(report))

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
