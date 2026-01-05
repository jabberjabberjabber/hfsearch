#!/usr/bin/env python3
"""
Hugging Face Hub File Search Tool
Search for files on HF Hub with fuzzy name matching and file size filtering
"""

import argparse
import sys
from typing import Optional
from huggingface_hub import HfApi, hf_hub_url
from huggingface_hub.hf_api import ModelInfo, RepoFile
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeElapsedColumn
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.live import Live
from rich.layout import Layout


console = Console()


def bytes_to_gb(bytes_size: Optional[int]) -> Optional[float]:
    """Convert bytes to gigabytes"""
    if bytes_size is None:
        return None
    return bytes_size / (1024**3)


def format_size(bytes_size: Optional[int]) -> str:
    """Format file size in human-readable format"""
    if bytes_size is None:
        return "Unknown"

    gb = bytes_to_gb(bytes_size)
    if gb >= 1:
        return f"{gb:.2f} GB"

    mb = bytes_size / (1024**2)
    if mb >= 1:
        return f"{mb:.2f} MB"

    kb = bytes_size / 1024
    return f"{kb:.2f} KB"


def create_results_table(results: list, max_display: int = 10) -> Table:
    """Create a rich table for displaying results"""
    table = Table(title=f"Found Files ({len(results)} total, showing latest {min(len(results), max_display)})",
                  title_style="bold green")

    table.add_column("#", style="cyan", width=4)
    table.add_column("Repository", style="magenta")
    table.add_column("File", style="blue")
    table.add_column("Size", style="green", justify="right")
    table.add_column("Downloads", style="yellow", justify="right")

    # Show only the most recent results
    display_results = results[-max_display:] if len(results) > max_display else results

    for i, result in enumerate(display_results, 1):
        actual_index = len(results) - max_display + i if len(results) > max_display else i
        table.add_row(
            str(actual_index),
            result['repo_id'],
            result['file_path'].split('/')[-1],  # Just filename
            format_size(result['size_bytes']),
            f"{result['downloads']:,}"
        )

    return table


def search_hf_files(
    search_term: str,
    min_size_gb: Optional[float] = None,
    max_size_gb: Optional[float] = None,
    file_extension: Optional[str] = None,
    limit: int = 50,
    sort_by_size: bool = False
):
    """
    Search Hugging Face Hub for files matching criteria

    Args:
        search_term: Fuzzy search term for model/file names
        min_size_gb: Minimum file size in GB
        max_size_gb: Maximum file size in GB
        file_extension: Filter by file extension (e.g., 'gguf')
        limit: Maximum number of models to check
        sort_by_size: Sort results by file size
    """
    api = HfApi()

    # Display search criteria
    criteria_lines = [
        f"🔍 Search term: [bold cyan]{search_term}[/bold cyan]",
    ]
    if min_size_gb or max_size_gb:
        size_range = f"{min_size_gb or 0} GB - {max_size_gb or '∞'} GB"
        criteria_lines.append(f"📏 Size range: [bold yellow]{size_range}[/bold yellow]")
    if file_extension:
        criteria_lines.append(f"📄 File type: [bold green].{file_extension}[/bold green]")
    criteria_lines.append(f"🎯 Checking up to [bold]{limit}[/bold] models")

    console.print(Panel("\n".join(criteria_lines), title="Search Criteria", border_style="blue"))
    console.print()

    # First, get the list of models
    with console.status("[bold green]Fetching model list from Hugging Face Hub...") as status:
        models = list(api.list_models(
            search=search_term,
            limit=limit,
            sort="downloads",
            direction=-1
        ))
        console.print(f"✅ Found [bold]{len(models)}[/bold] models to scan\n")

    results = []
    models_checked = 0
    files_scanned = 0

    # Create progress display
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TextColumn("•"),
        TimeElapsedColumn(),
        console=console,
        transient=False
    ) as progress:

        # Main progress task
        main_task = progress.add_task("[cyan]Scanning models...", total=len(models))

        # Results display area
        console.print()

        for model in models:
            models_checked += 1
            progress.update(main_task,
                          description=f"[cyan]Scanning: [yellow]{model.id}[/yellow] ({models_checked}/{len(models)})")

            try:
                # Get all files in the model
                files = api.list_repo_files(
                    repo_id=model.id,
                    repo_type="model"
                )

                # Filter files by extension first
                if file_extension:
                    files = [f for f in files if f.lower().endswith(f".{file_extension.lower()}")]

                files_scanned += len(files)

                # Get detailed file info
                for file_path in files:
                    # Check if search term is in the filename (fuzzy match)
                    if search_term.lower() not in file_path.lower():
                        continue

                    # Get file metadata
                    try:
                        file_info = api.get_paths_info(
                            repo_id=model.id,
                            paths=[file_path],
                            repo_type="model"
                        )

                        if not file_info:
                            continue

                        file_size = file_info[0].size
                        size_gb = bytes_to_gb(file_size) if file_size else None

                        # Apply size filters
                        if size_gb is not None:
                            if min_size_gb and size_gb < min_size_gb:
                                continue
                            if max_size_gb and size_gb > max_size_gb:
                                continue

                        result = {
                            'repo_id': model.id,
                            'file_path': file_path,
                            'size_bytes': file_size,
                            'size_gb': size_gb,
                            'downloads': model.downloads or 0
                        }
                        results.append(result)

                        # Show immediate feedback when a file is found
                        console.print(f"  ✨ [green]Found:[/green] [magenta]{model.id}[/magenta] / "
                                    f"[blue]{file_path.split('/')[-1]}[/blue] "
                                    f"[yellow]({format_size(file_size)})[/yellow]")

                    except Exception as e:
                        # Skip files that cause errors
                        continue

            except Exception as e:
                # Skip models that cause errors
                pass

            progress.update(main_task, advance=1)

    # Display summary
    console.print()
    console.print("─" * console.width)
    console.print()

    summary_text = (
        f"📊 [bold]Scan Complete[/bold]\n"
        f"   Models checked: {models_checked}\n"
        f"   Files scanned: {files_scanned}\n"
        f"   Matches found: [bold green]{len(results)}[/bold green]"
    )
    console.print(Panel(summary_text, border_style="green"))
    console.print()

    # Display final results
    if not results:
        console.print("[bold red]❌ No files found matching your criteria[/bold red]")
        return

    # Sort results
    if sort_by_size and results:
        results.sort(key=lambda x: x['size_gb'] or 0, reverse=True)
    else:
        results.sort(key=lambda x: x['downloads'], reverse=True)

    # Display detailed results table
    console.print(f"\n[bold green]✅ Found {len(results)} matching file(s):[/bold green]\n")

    for i, result in enumerate(results, 1):
        # Create a panel for each result
        file_name = result['file_path'].split('/')[-1]

        details = [
            f"[bold]Repository:[/bold] [magenta]{result['repo_id']}[/magenta]",
            f"[bold]File:[/bold] [blue]{result['file_path']}[/blue]",
            f"[bold]Size:[/bold] [green]{format_size(result['size_bytes'])}[/green]",
            f"[bold]Downloads:[/bold] [yellow]{result['downloads']:,}[/yellow]",
        ]

        # Generate download URL
        url = hf_hub_url(
            repo_id=result['repo_id'],
            filename=result['file_path'],
            repo_type="model"
        )
        details.append(f"[bold]URL:[/bold] [link={url}]{url}[/link]")

        console.print(Panel(
            "\n".join(details),
            title=f"[bold cyan]Result {i}[/bold cyan]",
            border_style="cyan"
        ))
        console.print()


def main():
    parser = argparse.ArgumentParser(
        description="Search Hugging Face Hub for files with fuzzy matching and size filtering",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Search for Q4 GGUF files of a 24B model between 15-19GB
  python main.py "24B" --ext gguf --min 15 --max 19

  # Search for any Qwen GGUF files
  python main.py "qwen" --ext gguf

  # Search for large models over 50GB
  python main.py "70B" --min 50 --sort-size
        """
    )

    parser.add_argument(
        "search",
        help="Search term (fuzzy match on model and file names)"
    )

    parser.add_argument(
        "--min",
        type=float,
        help="Minimum file size in GB"
    )

    parser.add_argument(
        "--max",
        type=float,
        help="Maximum file size in GB"
    )

    parser.add_argument(
        "--ext",
        "--extension",
        help="File extension filter (e.g., 'gguf', 'safetensors')"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Maximum number of models to check (default: 50)"
    )

    parser.add_argument(
        "--sort-size",
        action="store_true",
        help="Sort results by file size instead of downloads"
    )

    args = parser.parse_args()

    try:
        search_hf_files(
            search_term=args.search,
            min_size_gb=args.min,
            max_size_gb=args.max,
            file_extension=args.ext,
            limit=args.limit,
            sort_by_size=args.sort_size
        )
    except KeyboardInterrupt:
        console.print("\n\n[bold yellow]⚠️  Search interrupted by user[/bold yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[bold red]❌ Error: {e}[/bold red]", style="bold red")
        import traceback
        console.print(traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()
