"""
Runbook retrieval module from Confluence
"""
import typer
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
import os
from atlassian import Confluence
from .utils import load_config, logger

console = Console()


def get_confluence_client():
    """Initialize Confluence client"""
    config = load_config()
    url = os.getenv("CONFLUENCE_URL")
    user = os.getenv("CONFLUENCE_USER")
    token = os.getenv("CONFLUENCE_TOKEN")

    if not all([url, user, token]):
        logger.warning("Confluence credentials not configured")
        return None

    try:
        confluence = Confluence(url=url, username=user, password=token, cloud=True)
        logger.info(f"Connected to Confluence at {url}")
        return confluence
    except Exception as e:
        logger.error(f"Failed to connect to Confluence: {e}")
        return None


def search_runbook(service: str) -> str:
    """Search for runbook related to a service"""
    confluence = get_confluence_client()

    if not confluence:
        return f"""
# Runbook for {service}

⚠️ **Confluence not configured**

To enable runbook retrieval, configure the following in your `.env` file:
- CONFLUENCE_URL
- CONFLUENCE_USER
- CONFLUENCE_TOKEN

## Mock Runbook (Example)

### Service: {service}

#### Common Issues
1. **High CPU Usage**
   - Check active connections
   - Review recent deployments
   - Restart service if necessary

2. **Memory Leaks**
   - Analyze heap dumps
   - Check for connection leaks
   - Schedule service restart

3. **Database Connection Issues**
   - Verify connection pool settings
   - Check database server health
   - Review connection timeout configuration

#### Escalation Path
1. Check #sre-alerts Slack channel
2. Page on-call SRE if critical
3. Escalate to service owner team

#### Relevant Links
- [Service Documentation](https://confluence.integral.internal/sre)
- [Alert Runbook](https://confluence.integral.internal/sre/runbooks)
- [Capacity Planning](https://confluence.integral.internal/sre/capacity)
"""

    try:
        config = load_config()
        space_key = config.get("confluence", {}).get("space_key", "CS")

        # Accessible spaces to search across
        accessible_spaces = ["CS", "INTEGRALWA", "PLATFORM", "ANALYTICS", "CREDITNET", "PE"]

        # Try multiple search strategies
        search_queries = [
            # Strategy 1: Exact match in title with runbook label
            f'(title ~ "{service}" OR title ~ "runbook") AND label = "runbook"',
            # Strategy 2: Service name in content
            f'text ~ "{service}" AND (title ~ "runbook" OR label in ("runbook", "sre"))',
            # Strategy 3: Broad search in accessible spaces
            f'(text ~ "{service}" OR title ~ "{service}") AND space in ({",".join(accessible_spaces)})',
        ]

        results = None
        for query in search_queries:
            try:
                logger.info(f"Searching Confluence with CQL: {query}")
                results = confluence.cql(query, limit=5)
                if results.get("results"):
                    logger.info(f"Found {len(results['results'])} results")
                    break
            except Exception as e:
                logger.warning(f"Search query failed: {e}")
                continue

        if not results or not results.get("results"):
            logger.warning(f"No runbook found for {service}")
            return f"""
# No Runbook Found for {service}

🔍 No specific runbook found in accessible Confluence spaces.

**Searched in:** {', '.join(accessible_spaces)}

## General Troubleshooting Steps
1. Check recent alerts for this service
2. Review service logs
3. Check resource utilization (CPU, memory, disk)
4. Verify network connectivity
5. Review recent deployments

## Suggested Actions
- Create a runbook for {service} in Confluence
- Document common issues and resolutions
- Add label "runbook" for easy discovery
- Request access to SRE/OPS space if it exists

📝 [Create Runbook in Confluence]({os.getenv("CONFLUENCE_URL")})

💡 **Note:** You currently have access to {len(accessible_spaces)} spaces. There may be additional SRE content in restricted spaces.
"""

        # Get the first matching page
        page_id = results["results"][0]["content"]["id"]
        page = confluence.get_page_by_id(page_id, expand="body.storage,space")

        title = page["title"]
        space_name = page.get("space", {}).get("name", "Unknown")
        content = page["body"]["storage"]["value"]
        page_url = f"{os.getenv('CONFLUENCE_URL')}/wiki/spaces/{page['space']['key']}/pages/{page_id}"

        # Convert HTML to markdown (simplified)
        # Remove HTML tags but keep basic structure
        import re
        # Remove style and script tags
        content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL)
        content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL)
        # Convert headers
        content = re.sub(r'<h1[^>]*>(.*?)</h1>', r'\n# \1\n', content)
        content = re.sub(r'<h2[^>]*>(.*?)</h2>', r'\n## \1\n', content)
        content = re.sub(r'<h3[^>]*>(.*?)</h3>', r'\n### \1\n', content)
        # Convert formatting
        content = content.replace("<p>", "\n").replace("</p>", "\n")
        content = content.replace("<br/>", "\n").replace("<br>", "\n")
        content = content.replace("<strong>", "**").replace("</strong>", "**")
        content = content.replace("<b>", "**").replace("</b>", "**")
        content = content.replace("<em>", "*").replace("</em>", "*")
        content = content.replace("<i>", "*").replace("</i>", "*")
        # Convert lists
        content = re.sub(r'<li[^>]*>(.*?)</li>', r'- \1\n', content)
        content = content.replace("<ul>", "\n").replace("</ul>", "\n")
        content = content.replace("<ol>", "\n").replace("</ol>", "\n")
        # Remove remaining HTML tags
        content = re.sub(r'<[^>]+>', '', content)
        # Clean up extra whitespace
        content = re.sub(r'\n\s*\n\s*\n', '\n\n', content)

        logger.info(f"Retrieved runbook: {title} from space {space_name}")

        return f"""
# {title}

**Source:** {space_name} Space

{content.strip()}

---
🔗 [View in Confluence]({page_url})
"""

    except Exception as e:
        logger.error(f"Error searching Confluence: {e}")
        return f"""
# Error Retrieving Runbook

❌ Failed to retrieve runbook from Confluence: {e}

## Fallback Actions
1. Check #sre-runbooks Slack channel
2. Review service documentation
3. Contact service owner

📝 [Open Confluence]({os.getenv("CONFLUENCE_URL", "https://confluence.integral.internal")})
"""


def runbook(service: str):
    """Retrieve runbook documentation for a service from Confluence"""
    console.print(f"\n📖 [bold blue]Fetching runbook for: {service}[/bold blue]\n")

    content = search_runbook(service)
    md = Markdown(content)

    console.print(Panel(md, title=f"📚 Runbook: {service}", border_style="blue"))


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        runbook(sys.argv[1])
    else:
        console.print("[red]Usage: python runbooks.py <service_name>[/red]")
