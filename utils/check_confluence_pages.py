#!/usr/bin/env python
"""
Check how many pages are available in each Confluence space
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from atlassian import Confluence
from rich.console import Console
from rich.table import Table

# Load environment variables
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

console = Console()

def main():
    console.print("\n[bold blue]Checking Confluence Space Page Counts[/bold blue]\n")

    # Connect to Confluence
    url = os.getenv("CONFLUENCE_URL")
    user = os.getenv("CONFLUENCE_USER")
    token = os.getenv("CONFLUENCE_TOKEN")

    confluence = Confluence(url=url, username=user, password=token, cloud=True)

    # Spaces to check
    spaces = ["CS", "INTEGRALWA", "PLATFORM", "ANALYTICS", "CREDITNET", "PE"]

    table = Table(title="Confluence Space Page Counts")
    table.add_column("Space", style="cyan")
    table.add_column("Total Pages", justify="right", style="green")
    table.add_column("Status", justify="center")

    total_pages = 0

    for space_key in spaces:
        try:
            # Get all pages from space with a high limit
            pages = confluence.get_all_pages_from_space(
                space_key,
                limit=5000,
                expand="version"
            )

            page_count = len(pages) if pages else 0
            total_pages += page_count

            status = "✅" if page_count > 0 else "⚠️"
            table.add_row(space_key, str(page_count), status)

        except Exception as e:
            table.add_row(space_key, "Error", "❌")
            console.print(f"[red]Error accessing {space_key}: {e}[/red]")

    console.print(table)
    console.print(f"\n[bold]Total pages across all spaces: {total_pages}[/bold]")
    console.print(f"[dim]Limit per space: 5,000[/dim]")

if __name__ == "__main__":
    main()
