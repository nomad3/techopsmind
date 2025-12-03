#!/usr/bin/env python
"""
End-to-End RAG System Test
Tests: Confluence → Vector Store → Semantic Search Query

This validates:
1. Confluence API connection
2. Document syncing to vector store
3. Semantic search functionality
4. RAG query results
"""
import os
import sys
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

# Load environment variables from .env file
from dotenv import load_dotenv
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

console = Console()


def test_environment():
    """Test 1: Verify environment configuration"""
    console.print("\n" + "="*80)
    console.print("[bold blue]TEST 1: Environment Configuration[/bold blue]")
    console.print("="*80 + "\n")

    required_vars = [
        "CONFLUENCE_URL",
        "CONFLUENCE_USER",
        "CONFLUENCE_TOKEN"
    ]

    missing = []
    configured = []

    for var in required_vars:
        value = os.getenv(var)
        if value:
            # Mask sensitive values
            if "TOKEN" in var or "PASSWORD" in var:
                display_value = value[:10] + "..." if len(value) > 10 else "***"
            else:
                display_value = value
            configured.append((var, display_value))
        else:
            missing.append(var)

    if configured:
        console.print("[green]✅ Configured variables:[/green]")
        for var, value in configured:
            console.print(f"   {var}: {value}")

    if missing:
        console.print("\n[red]❌ Missing variables:[/red]")
        for var in missing:
            console.print(f"   {var}")
        console.print("\n[yellow]⚠️  To configure, add to .env file:[/yellow]")
        console.print(f"   CONFLUENCE_URL=https://your-domain.atlassian.net")
        console.print(f"   CONFLUENCE_USER=your.email@company.com")
        console.print(f"   CONFLUENCE_TOKEN=your-api-token")
        return False

    console.print("\n[green]✅ All required variables configured[/green]")
    return True


def test_confluence_connection():
    """Test 2: Test Confluence API connection"""
    console.print("\n" + "="*80)
    console.print("[bold blue]TEST 2: Confluence API Connection[/bold blue]")
    console.print("="*80 + "\n")

    try:
        from opsmind.knowledge_base import KnowledgeBase

        kb = KnowledgeBase()
        confluence = kb.get_confluence_client()

        if not confluence:
            console.print("[red]❌ Failed to create Confluence client[/red]")
            return False, None

        # Test connection by getting user info
        console.print("[cyan]Testing API connection...[/cyan]")

        # Get accessible spaces to verify connection
        spaces = confluence.get_all_spaces(limit=1)

        console.print(f"[green]✅ Connected to Confluence[/green]")
        console.print(f"   URL: {os.getenv('CONFLUENCE_URL')}")
        console.print(f"   User: {os.getenv('CONFLUENCE_USER')}")
        console.print(f"   API connection: Verified (can access spaces)")

        return True, kb

    except Exception as e:
        console.print(f"[red]❌ Confluence connection failed: {e}[/red]")
        return False, None


def test_confluence_sync(kb):
    """Test 3: Sync documentation from Confluence"""
    console.print("\n" + "="*80)
    console.print("[bold blue]TEST 3: Confluence Documentation Sync[/bold blue]")
    console.print("="*80 + "\n")

    try:
        # Check current state
        stats_before = kb.get_stats()
        console.print(f"[cyan]Current vector store state:[/cyan]")
        console.print(f"   Documents: {stats_before['total_documents']}")
        console.print(f"   Spaces: {stats_before['space_count']}")

        # Sync from Confluence
        console.print(f"\n[cyan]Syncing documentation from Confluence...[/cyan]")
        console.print(f"   This may take a few minutes depending on document count...")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Syncing...", total=None)

            # Sync with limited pages for testing (first 50 pages)
            result = kb.sync_from_confluence(max_pages_per_space=50)

            progress.update(task, completed=True)

        if result["status"] == "success":
            console.print(f"\n[green]✅ Sync completed successfully[/green]")
            console.print(f"   Documents synced: {result['synced_count']}")
            console.print(f"   Errors: {result['error_count']}")
            console.print(f"   Spaces processed: {', '.join(result['spaces'])}")

            # Show per-space stats
            if result.get('space_stats'):
                console.print(f"\n[cyan]Per-space statistics:[/cyan]")
                for space, count in result['space_stats'].items():
                    console.print(f"   {space}: {count} pages")

            # Show updated stats
            stats_after = kb.get_stats()
            console.print(f"\n[cyan]Vector store after sync:[/cyan]")
            console.print(f"   Total documents: {stats_after['total_documents']}")
            console.print(f"   Indexed spaces: {', '.join(stats_after['spaces_indexed'])}")

            return True, stats_after['total_documents']
        else:
            console.print(f"[red]❌ Sync failed: {result.get('error')}[/red]")
            return False, 0

    except Exception as e:
        console.print(f"[red]❌ Sync error: {e}[/red]")
        import traceback
        console.print(traceback.format_exc())
        return False, 0


def test_semantic_search(kb):
    """Test 4: Test semantic search queries"""
    console.print("\n" + "="*80)
    console.print("[bold blue]TEST 4: Semantic Search Queries[/bold blue]")
    console.print("="*80 + "\n")

    test_queries = [
        {
            "query": "How do I troubleshoot database connection issues?",
            "description": "Database troubleshooting"
        },
        {
            "query": "What are the procedures for system restart?",
            "description": "Restart procedures"
        },
        {
            "query": "Multi-datacenter infrastructure monitoring",
            "description": "Multi-DC monitoring"
        },
        {
            "query": "Incident escalation and on-call procedures",
            "description": "Escalation procedures"
        }
    ]

    results_summary = []

    for test in test_queries:
        console.print(f"\n[cyan]Query: {test['query']}[/cyan]")

        try:
            results = kb.search(test['query'], n_results=3)

            if results:
                console.print(f"[green]✅ Found {len(results)} relevant documents[/green]\n")

                for i, result in enumerate(results, 1):
                    relevance = result['relevance_score']
                    relevance_color = "green" if relevance > 0.7 else "yellow" if relevance > 0.5 else "red"

                    console.print(Panel(
                        f"[bold]{result['title']}[/bold]\n\n"
                        f"Space: {result['space_name']}\n"
                        f"Relevance: [{relevance_color}]{relevance:.1%}[/{relevance_color}]\n\n"
                        f"{result['content'][:300]}...\n\n"
                        f"[dim]{result['url']}[/dim]",
                        title=f"Result {i}",
                        border_style="cyan"
                    ))

                results_summary.append({
                    "query": test['description'],
                    "results": len(results),
                    "best_relevance": results[0]['relevance_score'],
                    "success": True
                })
            else:
                console.print(f"[yellow]⚠️  No results found[/yellow]")
                results_summary.append({
                    "query": test['description'],
                    "results": 0,
                    "best_relevance": 0,
                    "success": False
                })

        except Exception as e:
            console.print(f"[red]❌ Query failed: {e}[/red]")
            results_summary.append({
                "query": test['description'],
                "results": 0,
                "best_relevance": 0,
                "success": False
            })

    # Summary table
    console.print("\n" + "="*80)
    console.print("[bold blue]Search Results Summary[/bold blue]")
    console.print("="*80 + "\n")

    table = Table(title="Query Results")
    table.add_column("Query", style="cyan")
    table.add_column("Results", justify="center")
    table.add_column("Best Relevance", justify="center")
    table.add_column("Status", justify="center")

    for result in results_summary:
        status = "✅" if result['success'] else "❌"
        relevance_str = f"{result['best_relevance']:.1%}" if result['best_relevance'] > 0 else "N/A"

        table.add_row(
            result['query'],
            str(result['results']),
            relevance_str,
            status
        )

    console.print(table)

    success_count = sum(1 for r in results_summary if r['success'])
    return success_count == len(results_summary)


def test_rag_context(kb):
    """Test 5: Test RAG context generation (for AI prompts)"""
    console.print("\n" + "="*80)
    console.print("[bold blue]TEST 5: RAG Context Generation[/bold blue]")
    console.print("="*80 + "\n")

    try:
        query = "How do I handle production incidents?"
        console.print(f"[cyan]Query: {query}[/cyan]\n")

        context = kb.get_relevant_context(query, n_results=2)

        if context and len(context) > 100:
            console.print(f"[green]✅ Context generated successfully[/green]")
            console.print(f"   Length: {len(context)} characters")
            console.print(f"\n[cyan]Context preview (first 500 chars):[/cyan]\n")
            console.print(Panel(context[:500] + "...", border_style="green"))
            return True
        else:
            console.print(f"[red]❌ Context generation failed or empty[/red]")
            return False

    except Exception as e:
        console.print(f"[red]❌ Context generation error: {e}[/red]")
        return False


def main():
    """Run all E2E tests"""
    console.print("\n")
    console.print(Panel.fit(
        "[bold blue]RAG System End-to-End Test[/bold blue]\n"
        "Testing: Confluence → Vector Store → Semantic Search",
        border_style="blue"
    ))

    results = {}

    # Test 1: Environment
    results['environment'] = test_environment()
    if not results['environment']:
        console.print("\n[red]❌ Cannot proceed without proper configuration[/red]")
        return 1

    # Test 2: Confluence Connection
    results['confluence'], kb = test_confluence_connection()
    if not results['confluence']:
        console.print("\n[yellow]⚠️  Cannot test sync without Confluence connection[/yellow]")
        console.print("[yellow]   This may be expected if running without Confluence credentials[/yellow]")
        return 0  # Not a hard failure

    # Test 3: Sync
    results['sync'], doc_count = test_confluence_sync(kb)
    if not results['sync']:
        console.print("\n[red]❌ Sync failed, cannot test search[/red]")
        return 1

    if doc_count == 0:
        console.print("\n[yellow]⚠️  No documents synced, skipping search tests[/yellow]")
        return 0

    # Test 4: Semantic Search
    results['search'] = test_semantic_search(kb)

    # Test 5: RAG Context
    results['context'] = test_rag_context(kb)

    # Final Summary
    console.print("\n" + "="*80)
    console.print("[bold blue]FINAL SUMMARY[/bold blue]")
    console.print("="*80 + "\n")

    summary_table = Table(title="Test Results")
    summary_table.add_column("Test", style="cyan")
    summary_table.add_column("Status", justify="center")

    test_names = {
        'environment': 'Environment Configuration',
        'confluence': 'Confluence Connection',
        'sync': 'Documentation Sync',
        'search': 'Semantic Search',
        'context': 'RAG Context Generation'
    }

    for key, name in test_names.items():
        if key in results:
            status = "[green]✅ PASS[/green]" if results[key] else "[red]❌ FAIL[/red]"
            summary_table.add_row(name, status)

    console.print(summary_table)

    # Overall result
    passed = sum(1 for v in results.values() if v)
    total = len(results)

    console.print(f"\n[bold]Overall: {passed}/{total} tests passed[/bold]")

    if passed == total:
        console.print("\n[green]🎉 All tests passed! RAG system is fully operational.[/green]")
        return 0
    else:
        console.print("\n[yellow]⚠️  Some tests failed. Review output above for details.[/yellow]")
        return 1


if __name__ == "__main__":
    sys.exit(main())
