"""
Confluence recent updates digest module
"""
from datetime import datetime, timedelta
import os
from atlassian import Confluence
from .utils import load_config, logger
from rich.console import Console

console = Console()


def get_confluence_updates(hours: int = 24) -> str:
    """Fetch recent Confluence updates from SRE space"""
    url = os.getenv("CONFLUENCE_URL")
    user = os.getenv("CONFLUENCE_USER")
    token = os.getenv("CONFLUENCE_TOKEN")

    if not all([url, user, token]):
        return """
### 📝 Confluence Updates
⚠️ *Confluence not configured - skipping documentation updates*

Configure CONFLUENCE_URL, CONFLUENCE_USER, and CONFLUENCE_TOKEN to enable.
"""

    try:
        confluence = Confluence(url=url, username=user, password=token, cloud=True)
        config = load_config()
        space_key = config.get("confluence", {}).get("space_key", "CS")

        # Accessible spaces to search across
        accessible_spaces = ["CS", "INTEGRALWA", "PLATFORM", "ANALYTICS", "CREDITNET", "PE"]

        # Calculate timestamp for lookback period
        since = datetime.now() - timedelta(hours=hours)
        since_str = since.strftime("%Y-%m-%d")

        logger.info(f"Searching for Confluence updates since {since_str}")

        # Search for recently updated pages across all accessible spaces
        # Also prioritize SRE-related content
        cql = (
            f'space in ({",".join(accessible_spaces)}) '
            f'AND lastModified >= "{since_str}" '
            f'ORDER BY lastModified DESC'
        )

        results = confluence.cql(cql, limit=15)

        if not results.get("results"):
            logger.info(f"No updates found in accessible spaces: {accessible_spaces}")
            return f"""
### 📝 Confluence Updates (Last {hours}h)
✅ *No recent documentation updates in accessible spaces*

**Searched in:** {', '.join(accessible_spaces)}
"""

        updates = [f"### 📝 Confluence Updates (Last {hours}h)\n"]
        count = 0

        for result in results["results"]:
            try:
                page_data = result.get("content", {})
                page_id = page_data.get("id")
                if not page_id:
                    continue

                # Get full page details
                page = confluence.get_page_by_id(
                    page_id,
                    expand="version,history,space"
                )

                title = page["title"]
                space_name = page.get("space", {}).get("name", "Unknown")
                space_key_actual = page.get("space", {}).get("key", "")

                # Parse timestamp
                last_modified_str = page["version"]["when"]
                try:
                    # Parse ISO format timestamp
                    last_modified = datetime.fromisoformat(
                        last_modified_str.replace('Z', '+00:00')
                    )
                    time_ago = datetime.now(last_modified.tzinfo) - last_modified
                    if time_ago.total_seconds() < 3600:
                        time_str = f"{int(time_ago.total_seconds() / 60)} minutes ago"
                    elif time_ago.total_seconds() < 86400:
                        time_str = f"{int(time_ago.total_seconds() / 3600)} hours ago"
                    else:
                        time_str = f"{int(time_ago.total_seconds() / 86400)} days ago"
                except:
                    time_str = last_modified_str

                author = page["version"]["by"].get("displayName", "Unknown")
                page_url = f"{url}/wiki/spaces/{space_key_actual}/pages/{page_id}"

                updates.append(f"- **{title}**")
                updates.append(f"  - Space: {space_name}")
                updates.append(f"  - Updated by: {author}")
                updates.append(f"  - When: {time_str}")
                updates.append(f"  - [View Page]({page_url})")
                updates.append("")

                count += 1
                if count >= 10:  # Limit to 10 most recent
                    break

            except Exception as e:
                logger.warning(f"Error processing page {page_id}: {e}")
                continue

        if count == 0:
            return f"""
### 📝 Confluence Updates (Last {hours}h)
✅ *No readable updates in accessible spaces*
"""

        logger.info(f"Found {count} recent Confluence updates")
        return "\n".join(updates)

    except Exception as e:
        logger.error(f"Error fetching Confluence updates: {e}")
        return f"""
### 📝 Confluence Updates
⚠️ *Error retrieving updates: {e}*

Check your Confluence credentials and connectivity.
"""


def get_mock_confluence_updates(hours: int = 24) -> str:
    """Generate mock Confluence updates for demo"""
    return f"""
### 📝 Confluence Updates (Last {hours}h)

- **SRE Runbook: Database Connection Pool Tuning**
  - Updated by: Sarah Chen
  - When: 2025-10-29 08:30
  - [View Page](https://confluence.integral.internal/sre/runbooks/db-pool)

- **Alert Response Guide: FCC-XX-008 Errors**
  - Updated by: Michael Rodriguez
  - When: 2025-10-29 07:15
  - [View Page](https://confluence.integral.internal/sre/alerts/fcc-008)

- **Capacity Planning Q4 2025**
  - Updated by: Lisa Wang
  - When: 2025-10-28 16:45
  - [View Page](https://confluence.integral.internal/sre/capacity/q4-2025)

- **Incident Post-Mortem: INC-2025-006**
  - Updated by: David Kim
  - When: 2025-10-28 14:20
  - [View Page](https://confluence.integral.internal/sre/incidents/inc-2025-006)
"""


if __name__ == "__main__":
    console.print(get_confluence_updates())
