#!/usr/bin/env python
"""
Check the SA Confluence space
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from atlassian import Confluence
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Load environment variables
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

console = Console()

def main():
    console.print("\n[bold blue]Checking SA Space[/bold blue]\n")

    # Connect to Confluence
    url = os.getenv("CONFLUENCE_URL")
    user = os.getenv("CONFLUENCE_USER")
    token = os.getenv("CONFLUENCE_TOKEN")

    confluence = Confluence(url=url, username=user, password=token, cloud=True)

    try:
        # Get space information
        space_key = "SA"

        console.print(f"[cyan]Fetching space information for: {space_key}[/cyan]\n")

        # Get space details
        space = confluence.get_space(space_key)

        console.print(Panel(
            f"[bold]{space.get('name', 'Unknown')}[/bold]\n\n"
            f"Key: {space.get('key')}\n"
            f"Type: {space.get('type')}\n"
            f"URL: {url}/wiki/spaces/{space_key}/overview",
            title="Space Details",
            border_style="green"
        ))

        # Get all pages from space
        console.print("\n[cyan]Fetching pages from SA space...[/cyan]\n")

        pages = confluence.get_all_pages_from_space(
            space_key,
            limit=5000,
            expand="version,space"
        )

        page_count = len(pages) if pages else 0

        console.print(f"[green]✅ Found {page_count} pages in SA space[/green]\n")

        if page_count > 0:
            # Show first 10 pages as preview
            table = Table(title=f"SA Space Pages (showing first 10 of {page_count})")
            table.add_column("Title", style="cyan", overflow="fold")
            table.add_column("ID", style="dim")
            table.add_column("Version", justify="center")

            for i, page in enumerate(pages[:10]):
                title = page.get('title', 'Unknown')
                page_id = page.get('id', 'Unknown')
                version = str(page.get('version', {}).get('number', '?'))
                table.add_row(title, page_id, version)

            console.print(table)

            if page_count > 10:
                console.print(f"\n[dim]... and {page_count - 10} more pages[/dim]")

            # Summary
            console.print(f"\n[bold green]✅ SA space is accessible and ready to sync![/bold green]")
            console.print(f"[cyan]Total pages available: {page_count}[/cyan]")

        else:
            console.print("[yellow]⚠️  Space exists but contains no pages[/yellow]")

    except Exception as e:
        console.print(f"[red]❌ Error accessing SA space: {e}[/red]")
        console.print("\n[yellow]Possible reasons:[/yellow]")
        console.print("  • Space doesn't exist")
        console.print("  • No permission to access")
        console.print("  • Space key is incorrect")
        return 1

    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())
