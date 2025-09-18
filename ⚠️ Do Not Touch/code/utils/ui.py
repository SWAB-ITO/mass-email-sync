"""
Rich UI components for CLI interface.

Beautiful, user-friendly interface components using Rich library for 
progress tracking, panels, tables, and user interaction.
"""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn, MofNCompleteColumn
from rich.prompt import Prompt, Confirm
from rich.text import Text
from rich.align import Align
from typing import List, Dict, Optional, Any


# Global console instance with SWAB branding
console = Console()
SWAB_GREEN = "#00ab15"


def print_header(title: str, subtitle: str = "") -> None:
    """Print application header with SWAB branding."""
    header_text = Text()
    header_text.append("🦋 GIVEBUTTER SYNC v2", style=f"bold {SWAB_GREEN}")
    header_text.append(" - SWAB UGA", style="bright_black")
    
    if subtitle:
        header_text.append(f"\n{subtitle}", style="bright_white")
    
    panel = Panel(
        Align.center(header_text),
        style=f"bold {SWAB_GREEN}",
        padding=(1, 2)
    )
    console.print(panel)
    console.print()


def print_success_panel(message: str, title: str = "✅ Success") -> None:
    """Print success message in green panel."""
    panel = Panel(
        message,
        title=title,
        style="bold green",
        padding=(1, 2)
    )
    console.print(panel)


def print_error_panel(message: str, title: str = "❌ Error") -> None:
    """Print error message in red panel."""
    panel = Panel(
        message,
        title=title,
        style="bold red",
        padding=(1, 2)
    )
    console.print(panel)


def print_warning_panel(message: str, title: str = "⚠️ Warning") -> None:
    """Print warning message in yellow panel."""
    panel = Panel(
        message,
        title=title,
        style="bold yellow",
        padding=(1, 2)
    )
    console.print(panel)


def print_info_panel(message: str, title: str = "ℹ️ Information") -> None:
    """Print info message in blue panel."""
    panel = Panel(
        message,
        title=title,
        style="bold blue",
        padding=(1, 2)
    )
    console.print(panel)


def print_dry_run_banner() -> None:
    """Show a prominent DRY RUN banner so users know no changes occur."""
    message = Text()
    message.append("DRY RUN ENABLED\n", style="bold magenta")
    message.append("No API calls will be made. This session simulates actions only.", style="bright_white")
    panel = Panel(message, title="DRY RUN", style="bold magenta", padding=(1, 2))
    console.print(panel)


def print_phase_header(phase_number: int, phase_name: str, description: str) -> None:
    """Print phase header with consistent formatting."""
    phase_text = Text()
    phase_text.append(f"📋 Phase {phase_number}: {phase_name}", style=f"bold {SWAB_GREEN}")
    phase_text.append(f"\n{description}", style="bright_white")
    
    panel = Panel(
        phase_text,
        style=f"bold {SWAB_GREEN}",
        padding=(1, 2)
    )
    console.print(panel)


def create_analysis_table(analysis_data: Dict[str, Any]) -> Table:
    """Create formatted table for analysis results."""
    table = Table(title="📊 Contact Analysis Results", style="bold")
    table.add_column("Metric", style="bold white", no_wrap=True)
    table.add_column("Count", style=SWAB_GREEN, justify="right")
    table.add_column("Description", style="bright_black")
    
    # Add analysis rows
    table.add_row(
        "Total Contacts",
        f"{analysis_data.get('total_contacts_analyzed', 0):,}",
        "All contacts from Givebutter export"
    )
    
    table.add_row(
        "Mass Email Contacts",
        f"{analysis_data.get('mass_email_contacts_found', 0):,}",
        "Placeholder names (F.XX.N, L.XX.N pattern)"
    )

    table.add_row(
        "Real Contacts Preserved",
        f"{analysis_data.get('real_contacts_preserved', 0):,}",
        "Human-named contacts (never archived)"
    )

    table.add_row(
        "Contacts to Archive",
        f"{analysis_data.get('contacts_to_archive', 0):,}",
        "Mass contacts with target tags to remove"
    )

    table.add_row(
        "Email Conflicts",
        f"{analysis_data.get('email_conflicts_detected', 0):,}",
        "New emails that match existing real contacts"
    )
    
    return table


def create_results_table(results: Dict[str, Any]) -> Table:
    """Create results summary table."""
    table = Table(title="✅ Operation Summary", style="bold")
    table.add_column("Metric", style="bold white")
    table.add_column("Value", style=SWAB_GREEN, justify="right")
    
    table.add_row("Successful Archives", f"{results.get('successful_archives', 0):,}")
    table.add_row("Real Contacts Preserved", f"{results.get('real_contacts_preserved', 0):,}")
    table.add_row("New Contacts Generated", f"{results.get('new_contacts_generated', 0):,}")
    table.add_row("Duration (min)", f"{results.get('duration_minutes', 0):.1f}")
    
    return table


def create_file_links_table(files_info: List[Dict[str, str]]) -> Table:
    """Create table with file links and actions."""
    table = Table(title="📁 Generated Files", style="bold")
    table.add_column("Filename", style="bold white")
    table.add_column("Description", style="bright_black")
    table.add_column("Action", style=SWAB_GREEN)
    
    for info in files_info:
        table.add_row(info.get('filename', ''), info.get('description', ''), info.get('action', ''))
    
    return table


def create_progress_bar(description: str, total: int) -> Progress:
    """Create configured progress bar for operations."""
    progress = Progress(
        TextColumn("[bold]" + description + "[/bold]"),
        BarColumn(),
        MofNCompleteColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.1f}%"),
        TimeRemainingColumn()
    )
    return progress


def prompt_session_name() -> str:
    """Prompt user for session name with validation."""
    while True:
        session_name = Prompt.ask("Enter a session name (e.g., F2025-Initial-Import)")
        if session_name and session_name.strip():
            return session_name.strip()
        print_error_panel("Session name cannot be empty")


def prompt_file_selection(files: List[Dict[str, str]], description: str) -> Optional[str]:
    """Prompt user to select a file from a list."""
    if not files:
        print_error_panel("No files available for selection")
        return None
        
    table = Table(title=f"Select {description}")
    table.add_column("#", style="bold")
    table.add_column("Filename")
    table.add_column("Details", style="bright_black")
    
    for idx, file in enumerate(files, 1):
        table.add_row(str(idx), file.get('name', 'unknown'), file.get('description', ''))
        
    console.print(table)
    
    while True:
        choice = Prompt.ask(f"Enter the number of the {description} to use")
        try:
            index = int(choice) - 1
            if 0 <= index < len(files):
                return files[index]['path']
            print_warning_panel("Invalid selection. Please choose a valid number.")
        except ValueError:
            print_warning_panel("Please enter a number.")


def confirm_dangerous_operation(title: str, details: str) -> bool:
    """Display confirmation prompt for dangerous operations."""
    panel = Panel(details, title=f"⚠️ {title}")
    console.print(panel)
    return Confirm.ask("Do you want to proceed?", default=False)


def display_time_estimate(estimates: Dict[str, Any]) -> None:
    """Display time estimate for operations."""
    table = Table(title="⏱️ Estimated Time")
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    
    table.add_row("Contacts", f"{estimates.get('contacts', 0):,}")
    table.add_row("Minutes", f"{estimates.get('estimated_minutes', 0):.1f}")
    table.add_row("Hours", f"{estimates.get('estimated_hours', 0):.2f}")
    
    console.print(table)
