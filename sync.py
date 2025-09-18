#!/usr/bin/env python3
"""
🦋 Givebutter Contact Sync v2 - CSV-Powered Clean Slate Architecture

Streamlined CLI for semester contact synchronization using archive-first strategy.
Eliminates 24-hour runtime and duplicate issues through CSV-based processing.

Usage: python sync.py
"""

import sys
import hashlib
import time
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Set

# Add project module paths (prefer 'code/', fallback to 'core/')
repo_dir = Path(__file__).parent
backend_dir = repo_dir / "⚠️ Do Not Touch"
code_dir = backend_dir / "code"
legacy_code_dir = repo_dir / "code"  # compatibility if backend not moved
core_dir = repo_dir / "core"  # legacy path, kept for backward-compat
for p in [code_dir, legacy_code_dir, core_dir]:
    if p.exists():
        sp = str(p)
        if sp not in sys.path:
            sys.path.append(sp)

from session_manager import SessionManager, SessionConfig, SessionResults
from csv_processor import GivebutterExportProcessor, EmailListProcessor, detect_csv_format, validate_csv_file
from contact_analyzer import ContactAnalyzer
from api_client import GivebutterAPIClient
from archive_engine import ArchiveEngine, ArchiveResults
from csv_generator import CSVGenerator

from utils.ui import (
    console, print_header, print_success_panel, print_error_panel, print_warning_panel, 
    print_info_panel, print_phase_header, create_analysis_table, create_results_table,
    create_file_links_table, create_progress_bar, prompt_session_name, 
    prompt_file_selection, confirm_dangerous_operation, display_time_estimate,
    print_dry_run_banner
)
from utils.logging import setup_session_logging, log_phase_start, log_phase_end, log_progress_milestone

from rich.prompt import Prompt, Confirm
from rich.text import Text


class ContactSyncCLI:
    """Main CLI application for Contact Sync v2."""
    
    def __init__(self):
        self.session_manager: Optional[SessionManager] = None
        self.session_config: Optional[SessionConfig] = None
        self.logger = None
        self.api_client: Optional[GivebutterAPIClient] = None
        
        # Processing data
        self.givebutter_contacts = []
        self.new_emails: Set[str] = set()
        self.analysis_results = None
        # Mode flags
        self.dry_run = ('--dry-run' in sys.argv)
        
    def run(self) -> None:
        """Main entry point for CLI application."""
        try:
            print_header("Enterprise Contact Synchronization", "CSV-powered clean slate architecture")
            
            # Phase 1: Session Setup
            if not self._setup_session():
                return
                
            # Phase 2: Data Loading & Analysis  
            if not self._load_and_analyze_data():
                return
                
            # Phase 3: Archive Operation
            if not self._execute_archive_operation():
                return
                
            # Phase 4: CSV Generation & Results
            if not self._generate_results():
                return
                
            # Success!
            self._display_final_results()
            
        except KeyboardInterrupt:
            print_warning_panel("Operation cancelled by user")
            sys.exit(1)
        except Exception as e:
            print_error_panel(f"Unexpected error: {str(e)}")
            if self.logger:
                self.logger.error(f"Unexpected error: {str(e)}", exc_info=True)
            sys.exit(1)
    
    def _setup_session(self) -> bool:
        """Phase 1: Set up session configuration."""
        print_phase_header(1, "Session Setup", "Configure session and validate inputs")
        
        # Offer interactive dry-run if not already enabled
        try:
            if not self.dry_run and Confirm.ask("Enable Dry Run (simulate, no API calls)?", default=False):
                self.dry_run = True
        except Exception:
            pass

        if self.dry_run:
            print_dry_run_banner()
        
        # Check for existing sessions first
        existing_sessions = self._get_existing_sessions()
        
        if existing_sessions:
            print_info_panel(f"Found {len(existing_sessions)} existing session(s)")
            
            # Ask if user wants to resume or create new
            choice = Prompt.ask(
                "\n[bold]Session options[/bold]",
                choices=["new", "resume", "list"],
                default="new"
            )
            
            if choice == "list":
                self._list_existing_sessions(existing_sessions)
                choice = Prompt.ask(
                    "\n[bold]Session options[/bold]",
                    choices=["new", "resume"],
                    default="new"
                )
            
            if choice == "resume":
                session_name = self._select_existing_session(existing_sessions)
                if not session_name:
                    return False
                return self._resume_existing_session(session_name)
        
        # Create new session
        session_name = prompt_session_name()
        if not session_name:
            print_error_panel("Session name required")
            return False
            
        # Check if session already exists
        self.session_manager = SessionManager(session_name)
        if self.session_manager.session_dir.exists():
            if Confirm.ask(f"Session '{session_name}' already exists. Resume it?"):
                return self._resume_existing_session(session_name)
            else:
                print_warning_panel("Please choose a different session name")
                return False
        
        # Create new session structure and initial config
        self.session_manager.setup_session_structure()
        
        # Create initial session config with basic info (can be updated later)
        initial_config = SessionConfig(
            session_name=session_name,
            created_at=datetime.now().isoformat(),
            current_tags=[],  # Will be updated during configuration
            new_tag="",       # Will be updated during configuration
            batch_tags=["UGA.S.1", "UGA.S.2", "UGA.S.3", "UGA.S.4", "UGA.S.5", "UGA.S.6", "UGA.S.7", "UGA.S.8"],
            semester="",      # Will be updated during configuration
            api_key_hash=""   # Will be updated during configuration
        )
        
        # Save initial config immediately
        self.session_manager.save_config(initial_config)
        self.session_config = initial_config
        
        # Setup logging
        self.logger = setup_session_logging(
            session_name, 
            str(self.session_manager.logs_dir),
            log_level="INFO"
        )
        
        log_phase_start(self.logger, "Session Setup", "Configuring new sync session")
        
        # Get file inputs from session directory
        givebutter_export_path = self._get_givebutter_export_file()
        if not givebutter_export_path:
            return False
            
        new_emails_path = self._get_new_emails_file()  
        if not new_emails_path:
            return False
        
        # Get configuration from user
        config_data = self._get_sync_configuration()
        if not config_data:
            return False
            
        # Update existing session config with gathered configuration
        api_key_hash = hashlib.sha256(config_data['api_key'].encode()).hexdigest()[:16]
        
        # Update the existing config (preserves creation time and session name)
        self.session_config.current_tags = config_data['current_tags']
        self.session_config.new_tag = config_data['new_tag']
        self.session_config.batch_tags = config_data['batch_tags']  # Should already be set from initial config
        self.session_config.semester = config_data['semester']
        self.session_config.api_key_hash = api_key_hash
        
        # Initialize API client
        self.api_client = GivebutterAPIClient(config_data['api_key'])
        
        # Test API connection unless dry-run
        if not self.dry_run:
            if not self.api_client.test_connection():
                print_error_panel("Failed to connect to Givebutter API. Please check your API key.")
                return False
        else:
            print_info_panel("DRY RUN: Skipping API connection test. No changes will be made.")
            
        # Save configuration
        self.session_manager.save_config(self.session_config)
        
        print_success_panel(f"Session '{session_name}' configured successfully")
        log_phase_end(self.logger, "Session Setup")
        
        return True
    
    def _load_and_analyze_data(self) -> bool:
        """Phase 2: Load CSV data and perform contact analysis."""
        print_phase_header(2, "Data Analysis", "Load contacts and identify archiving strategy")
        if self.dry_run:
            print_dry_run_banner()
        
        log_phase_start(self.logger, "Data Analysis", "Loading and analyzing contact data")
        
        try:
            # Load Givebutter export (streamlined - no info panel clutter)
            givebutter_file = self._find_file_in_directory(self.session_manager.full_export_dir, "Givebutter full export")
            if not givebutter_file:
                return False
                
            export_processor = GivebutterExportProcessor(str(givebutter_file))
            
            # Load contacts (progress logged to file only, no CLI clutter)
            self.givebutter_contacts = export_processor.load_contacts()
            processing_stats = export_processor.get_processing_stats()
            
            self.logger.info(f"Loaded {len(self.givebutter_contacts):,} contacts from export")
            self.logger.info(f"Processing stats: {processing_stats}")
            
            # Load new emails (streamlined)
            email_file = self._find_file_in_directory(self.session_manager.new_emails_dir, "new semester emails")
            if not email_file:
                return False
                
            email_processor = EmailListProcessor(str(email_file))
            self.new_emails = email_processor.load_emails()
            email_stats = email_processor.get_processing_stats()
            
            self.logger.info(f"Loaded {len(self.new_emails):,} new emails")
            self.logger.info(f"Email processing stats: {email_stats}")
            
            # Perform contact analysis (streamlined)
            analyzer = ContactAnalyzer(
                target_tags=self.session_config.current_tags,
                preserve_tags=[]  # Add any tags that should never be archived
            )
            
            self.analysis_results = analyzer.analyze_contacts(
                self.givebutter_contacts,
                self.new_emails
            )
            
            # Generate analysis summary
            contacts_to_archive = analyzer.identify_contacts_to_archive(self.givebutter_contacts)
            analysis_summary = analyzer.get_analysis_summary(
                self.analysis_results, 
                contacts_to_archive
            )
            
            # Display analysis results
            console.print(create_analysis_table(analysis_summary))
            
            # Log analysis results
            self.logger.info(f"Analysis complete: {analysis_summary}")
            
            # Store contacts to archive for next phase
            self.contacts_to_archive = contacts_to_archive
            
            log_phase_end(self.logger, "Data Analysis")
            return True
            
        except Exception as e:
            print_error_panel(f"Failed to load or analyze data: {str(e)}")
            self.logger.error(f"Data analysis failed: {str(e)}", exc_info=True)
            return False
    
    def _execute_archive_operation(self) -> bool:
        """Phase 3: Execute the bulk archive operation."""
        print_phase_header(3, "Archive Operation", "Clean slate - remove all old mass email contacts")
        if self.dry_run:
            print_dry_run_banner()
        
        if not self.contacts_to_archive:
            print_warning_panel("No contacts identified for archiving")
            # Still create a synthetic archive_results so later phases work
            self.archive_results = ArchiveResults(
                total_contacts=0,
                successful_archives=0,
                failed_archives=0,
                duration_minutes=0.0,
                success_rate=100.0,
                failed_contact_ids=[],
                checkpoint_files=[]
            )
            return True
        
        # Show operation summary
        archive_count = len(self.contacts_to_archive)
        print_info_panel(f"Preparing to archive {archive_count:,} mass email contacts")
        
        # Show time estimate
        archive_engine = ArchiveEngine(self.api_client, self.session_manager, dry_run=self.dry_run)
        time_estimate = archive_engine.estimate_archive_time(archive_count)
        display_time_estimate(time_estimate)
        
        # Confirm dangerous operation
        operation_details = (
            f"This will permanently delete {archive_count:,} contacts from Givebutter.\n"
            f"Only placeholder name contacts (F.XX.N, L.XX.N) with target tags will be removed.\n"
            f"Real contacts with human names will be preserved."
        )
        if self.dry_run:
            operation_details += "\n\nDRY RUN: Simulation mode — no contacts will actually be deleted."
        
        if not confirm_dangerous_operation("Archive Mass Email Contacts", operation_details):
            print_warning_panel("Archive operation cancelled")
            return False
        
        log_phase_start(self.logger, "Archive Operation", f"Archiving {archive_count:,} contacts")
        
        try:
            # Create progress tracking
            progress = create_progress_bar("Archiving contacts", total=archive_count)
            progress.start()
            task = progress.add_task("Archiving contacts", total=archive_count)
            
            # Progress callback
            def progress_callback(archive_progress):
                progress.update(
                    task, 
                    completed=archive_progress.processed_contacts,
                    description=f"Archiving contacts (Success: {archive_progress.get_success_rate():.1f}%)"
                )
                
                # Log milestones
                if archive_progress.processed_contacts % 1000 == 0:
                    log_progress_milestone(
                        self.logger,
                        "Archive progress",
                        archive_progress.processed_contacts,
                        archive_progress.total_contacts,
                        f"Success rate: {archive_progress.get_success_rate():.1f}%"
                    )
            
            # Execute archive operation
            self.archive_results = archive_engine.archive_contacts(
                self.contacts_to_archive,
                progress_callback=progress_callback
            )
            
            progress.stop()
            
            # Display results
            success_rate = self.archive_results.success_rate
            if success_rate >= 95:
                print_success_panel(
                    f"Archive operation completed successfully!\n"
                    f"Archived: {self.archive_results.successful_archives:,} contacts\n"
                    f"Success rate: {success_rate:.1f}%"
                )
            elif success_rate >= 85:
                print_warning_panel(
                    f"Archive operation completed with some failures\n"
                    f"Archived: {self.archive_results.successful_archives:,} contacts\n"
                    f"Failed: {self.archive_results.failed_archives:,} contacts\n"
                    f"Success rate: {success_rate:.1f}%"
                )
            else:
                print_error_panel(
                    f"Archive operation had significant failures\n"
                    f"Archived: {self.archive_results.successful_archives:,} contacts\n"
                    f"Failed: {self.archive_results.failed_archives:,} contacts\n"
                    f"Success rate: {success_rate:.1f}%"
                )
                
                if not Confirm.ask("Continue with CSV generation despite failures?"):
                    return False
            
            # Log archive results
            self.logger.info(f"Archive operation completed: {self.archive_results.to_dict()}")
            
            log_phase_end(self.logger, "Archive Operation", self.archive_results.duration_minutes * 60)
            return True
            
        except Exception as e:
            print_error_panel(f"Archive operation failed: {str(e)}")
            self.logger.error(f"Archive operation failed: {str(e)}", exc_info=True)
            return False
    
    def _generate_results(self) -> bool:
        """Phase 4: Generate CSV files and session report."""
        print_phase_header(4, "Results Generation", "Create bulk upload CSV and session report")
        if self.dry_run:
            print_dry_run_banner()
        
        log_phase_start(self.logger, "Results Generation", "Generating CSV files and reports")
        
        try:
            # Initialize CSV generator
            csv_generator = CSVGenerator(
                semester=self.session_config.semester,
                new_tag=self.session_config.new_tag,
                batch_tags=self.session_config.batch_tags
            )
            
            # Generate bulk upload CSV with clear naming (streamlined)
            bulk_upload_results = csv_generator.generate_bulk_upload_csv(
                new_emails=self.new_emails,
                real_contacts=self.analysis_results.real_contacts,
                output_path=str(self.session_manager.results_dir / "Upload_to_Givebutter.csv")
            )
            
            self.logger.info(f"Bulk upload CSV generated: {bulk_upload_results.get_stats()}")
            
            # Create audit subfolder for audit/log files
            audit_dir = self.session_manager.results_dir / "🧾 Audit"
            audit_dir.mkdir(exist_ok=True)
            
            # Generate archived contacts report (streamlined) - audit file
            archived_csv_path = csv_generator.generate_archived_contacts_csv(
                archived_contacts=self.contacts_to_archive[:self.archive_results.successful_archives],
                output_path=str(audit_dir / "archived_contacts.csv")
            )
            
            # Generate real contacts report (streamlined) - audit file
            real_contacts_csv_path = csv_generator.generate_real_contacts_csv(
                real_contacts=self.analysis_results.real_contacts,
                output_path=str(audit_dir / "real_contacts_preserved.csv")
            )
            
            # Create session results
            self.session_results = SessionResults(
                session_name=self.session_config.session_name,
                start_time=self.session_config.created_at,
                end_time=datetime.now().isoformat(),
                total_contacts_analyzed=len(self.givebutter_contacts),
                mass_email_contacts_identified=len(self.analysis_results.mass_email_contacts),
                real_contacts_preserved=len(self.analysis_results.real_contacts),
                contacts_archived=self.archive_results.successful_archives,
                archive_failures=self.archive_results.failed_archives,
                new_contacts_generated=bulk_upload_results.contacts_generated,
                email_conflicts_detected=bulk_upload_results.emails_skipped_due_to_conflicts,
                generated_files=[
                    bulk_upload_results.generated_file_path,
                    archived_csv_path,
                    real_contacts_csv_path
                ]
            )
            
            # Generate markdown report (streamlined)
            report_path = self.session_manager.generate_markdown_report(self.session_results)
            
            self.logger.info(f"Session report generated: {report_path}")
            
            log_phase_end(self.logger, "Results Generation")
            return True
            
        except Exception as e:
            print_error_panel(f"Results generation failed: {str(e)}")
            self.logger.error(f"Results generation failed: {str(e)}", exc_info=True)
            return False
    
    def _display_final_results(self) -> None:
        """Display final results and next steps."""
        print_success_panel("🎉 Contact Sync Operation Complete!")
        
        # Display results table
        results_data = {
            'successful_archives': self.archive_results.successful_archives,
            'real_contacts_preserved': len(self.analysis_results.real_contacts),
            'new_contacts_generated': self.session_results.new_contacts_generated,
            'duration_minutes': self.archive_results.duration_minutes
        }
        
        console.print(create_results_table(results_data))
        
        # Display generated files
        files_info = [
            {
                'filename': 'Upload_to_Givebutter.csv',
                'description': 'Ready for Givebutter web bulk upload',
                'action': 'Upload to Givebutter web interface'
            },
            {
                'filename': 'session_report.md',
                'description': 'Comprehensive session report',
                'action': 'Share with team members'
            },
            {
                'filename': '🧾 Audit/archived_contacts.csv', 
                'description': 'Audit: Contacts that were archived',
                'action': 'Review for audit trail'
            },
            {
                'filename': '🧾 Audit/real_contacts_preserved.csv',
                'description': 'Audit: Real contacts that were protected',
                'action': 'Verify protection worked correctly'
            }
        ]
        
        console.print(create_file_links_table(files_info))
        
        # Display session directory (streamlined)
        console.print(f"\n📁 Files saved to: [bold green]🔄 Sync Sessions/{self.session_config.session_name}/📄 Results/[/bold green]")
    
    def _get_givebutter_export_file(self) -> Optional[str]:
        """Get Givebutter export CSV file from full_export folder."""
        full_export_dir = self.session_manager.full_export_dir
        
        # Look for Givebutter export (streamlined - no info panel clutter)
        
        csv_files = []
        if full_export_dir.exists():
            for csv_file in full_export_dir.glob("*.csv"):
                file_info = validate_csv_file(str(csv_file))
                if file_info['valid']:
                    csv_files.append({
                        'path': str(csv_file),
                        'name': csv_file.name,
                        'description': f"{file_info['estimated_rows']:,} contacts"
                    })
        
        if not csv_files:
            print_warning_panel(
                f"No CSV files found in full export folder.\n\n"
                f"Please:\n"
                f"1. Export all contacts from Givebutter (Settings → Contacts → Export)\n"
                f"2. Save the CSV file to: {full_export_dir}\n"
                f"3. Press Enter to continue"
            )
            input("\nPress Enter when ready...")
            # Try again after user adds files
            return self._get_givebutter_export_file()
        
        return prompt_file_selection(csv_files, "Givebutter export")
        
    def _get_new_emails_file(self) -> Optional[str]:
        """Get new semester emails CSV file from new_emails folder."""
        new_emails_dir = self.session_manager.new_emails_dir
        
        # Look for new semester emails (streamlined - no info panel clutter)
        
        email_files = []
        if new_emails_dir.exists():
            for csv_file in new_emails_dir.glob("*.csv"):
                file_info = validate_csv_file(str(csv_file))
                if file_info['valid']:
                    email_files.append({
                        'path': str(csv_file),
                        'name': csv_file.name,
                        'description': f"{file_info['estimated_rows']:,} emails"
                    })
        
        if not email_files:
            print_warning_panel(
                f"No CSV files found in new emails folder.\n\n"
                f"Please:\n"
                f"1. Create a CSV file with new semester emails\n"
                f"2. Save the CSV file to: {new_emails_dir}\n"
                f"3. Press Enter to continue"
            )
            input("\nPress Enter when ready...")
            # Try again after user adds files
            return self._get_new_emails_file()
        
        return prompt_file_selection(email_files, "email list")
    
    def _get_sync_configuration(self) -> Optional[Dict]:
        """Get sync configuration from user (with smart defaults from existing config)."""
        console.print("\n[bold]📋 Sync Configuration[/bold]")
        
        # API Key
        if self.dry_run:
            api_key = "DRY_RUN"
        else:
            api_key = Prompt.ask(
                "Givebutter API Key", 
                password=True,
                show_default=False
            )
        
        if not api_key:
            print_error_panel("API key is required")
            return None
        
        # Use existing config values as defaults if available
        existing_semester = getattr(self.session_config, 'semester', '') if self.session_config else ''
        existing_current_tags = getattr(self.session_config, 'current_tags', []) if self.session_config else []
        existing_new_tag = getattr(self.session_config, 'new_tag', '') if self.session_config else ''
        
        # Semester
        semester = Prompt.ask(
            "Semester (e.g., F2025, S2026)",
            default=existing_semester or "F2025"
        )
        
        # Current tags (what to archive)
        current_tags_default = ", ".join(existing_current_tags) if existing_current_tags else "UGA Students 2025"
        current_tags_str = Prompt.ask(
            "Current tags to archive (comma-separated)",
            default=current_tags_default
        )
        current_tags = [tag.strip() for tag in current_tags_str.split(",")]
        
        # New tag
        new_tag_default = existing_new_tag or f"UGA Students {semester}"
        new_tag = Prompt.ask(
            "New semester tag",
            default=new_tag_default
        )
        
        # Batch tags (hardcoded - no user configuration needed)
        batch_tags = ["UGA.S.1", "UGA.S.2", "UGA.S.3", "UGA.S.4", "UGA.S.5", "UGA.S.6", "UGA.S.7", "UGA.S.8"]
        
        return {
            'api_key': api_key,
            'semester': semester,
            'current_tags': current_tags,
            'new_tag': new_tag,
            'batch_tags': batch_tags
        }
    
    def _get_existing_sessions(self) -> List[str]:
        """Get list of existing session directories."""
        # Emoji-named Sessions folder only
        sessions_dir = Path("🔄 Sync Sessions")
        if not sessions_dir.exists():
            return []
        
        sessions = []
        for item in sessions_dir.iterdir():
            if item.is_dir() and not item.name.startswith('.'):
                sessions.append(item.name)
        
        return sorted(sessions)
    
    def _list_existing_sessions(self, sessions: List[str]) -> None:
        """Display table of existing sessions."""
        from rich.table import Table
        
        table = Table(title="📁 Existing Sessions", style="bold")
        table.add_column("Session Name", style="bold green")
        table.add_column("Status", style="bright_white")
        table.add_column("Last Modified", style="bright_black")
        
        for session_name in sessions:
            sm = SessionManager(session_name)
            session_dir = sm.session_dir
            
            # Check session status (emoji-first, legacy-compatible via SessionManager)
            has_config = (session_dir / "session.json").exists()
            has_results = sm.results_dir.exists() and any(sm.results_dir.iterdir())
            
            if has_results:
                status = "✅ Completed"
            elif has_config:
                status = "🔄 In Progress" 
            else:
                status = "❓ Incomplete"
            
            # Get last modified time
            try:
                mtime = session_dir.stat().st_mtime
                last_modified = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
            except:
                last_modified = "Unknown"
            
            table.add_row(session_name, status, last_modified)
        
        console.print(table)
    
    def _select_existing_session(self, sessions: List[str]) -> Optional[str]:
        """Allow user to select from existing sessions."""
        session_options = [
            {'path': session, 'name': session, 'description': self._get_session_description(session)}
            for session in sessions
        ]
        
        return prompt_file_selection(session_options, "session to resume")
    
    def _get_session_description(self, session_name: str) -> str:
        """Get description for a session."""
        session_dir = Path("🔄 Sync Sessions") / session_name
        
        # Try to load config for more info
        config_path = session_dir / "session.json"
        if config_path.exists():
            try:
                import json
                with open(config_path, 'r') as f:
                    config = json.load(f)
                    return f"Semester: {config.get('semester', 'Unknown')}"
            except:
                pass
        
        return "Session directory"
    
    def _resume_existing_session(self, session_name: str) -> bool:
        """Resume an existing session."""
        print_info_panel(f"Resuming session: {session_name}")
        
        # Initialize session manager
        self.session_manager = SessionManager(session_name)
        
        # Load existing configuration
        self.session_config = self.session_manager.load_config()
        
        if not self.session_config:
            print_error_panel("Could not load session configuration")
            return False
        
        # Check if configuration is complete (tags were configured)
        config_incomplete = (
            not self.session_config.current_tags or 
            not self.session_config.new_tag or 
            not self.session_config.semester
        )
        
        if config_incomplete:
            print_warning_panel("Session configuration is incomplete. Let's complete the setup.")
            # Get the missing configuration
            config_data = self._get_sync_configuration()
            if not config_data:
                return False
                
            # Update the session config
            api_key_hash = hashlib.sha256(config_data['api_key'].encode()).hexdigest()[:16]
            self.session_config.current_tags = config_data['current_tags']
            self.session_config.new_tag = config_data['new_tag']
            self.session_config.semester = config_data['semester']
            self.session_config.api_key_hash = api_key_hash
            
            # Save the updated config
            self.session_manager.save_config(self.session_config)
            
            # Initialize API client
            self.api_client = GivebutterAPIClient(config_data['api_key'])
        else:
            # Configuration is complete, just need API key for security
            # Get API key (since it's not stored for security)
            if self.dry_run:
                api_key = "DRY_RUN"
            else:
                api_key = Prompt.ask(
                    "Givebutter API Key (not stored for security)", 
                    password=True,
                    show_default=False
                )
                if not api_key:
                    print_error_panel("API key is required to resume session")
                    return False
            
            # Initialize API client
            self.api_client = GivebutterAPIClient(api_key)
        
        # Setup logging
        self.logger = setup_session_logging(
            session_name, 
            str(self.session_manager.logs_dir),
            log_level="INFO"
        )
        
        self.logger.info(f"Resuming session: {session_name}")
        
        # API client should already be initialized above based on configuration status
        
        # Test API connection unless dry-run
        if not self.dry_run:
            if not self.api_client.test_connection():
                print_error_panel("Failed to connect to Givebutter API. Please check your API key.")
                return False
        else:
            print_info_panel("DRY RUN: Skipping API connection test. No changes will be made.")
        
        print_success_panel(f"Session '{session_name}' resumed successfully")
        
        # Check what phase to resume from
        results_dir = self.session_manager.results_dir
        if (results_dir / "session_report.md").exists():
            print_success_panel("Session appears to be completed! Check results directory.")
            return True
        elif (results_dir / "Upload_to_Givebutter.csv").exists() or (results_dir / "bulk_upload_ready.csv").exists():
            print_info_panel("Session has results ready. Skipping to final display.")
            self._display_existing_results()
            return True
        else:
            print_info_panel("Session will continue from where it left off.")
            return True
    
    def _display_existing_results(self) -> None:
        """Display results from a completed session."""
        results_dir = self.session_manager.results_dir
        
        if not results_dir.exists():
            print_warning_panel("No results directory found")
            return
        
        # List available files
        result_files = list(results_dir.glob("**/*"))
        if not result_files:
            print_warning_panel("No result files found")
            return
        
        print_success_panel("Session Results Available!")
        
        files_info = []
        for file_path in result_files:
            if file_path.is_file():
                files_info.append({
                    'filename': file_path.name,
                    'description': self._get_file_description(file_path.name),
                    'action': 'Review file contents'
                })
        
        if files_info:
            console.print(create_file_links_table(files_info))
            
        console.print(f"\n📁 Files available in: [bold green]{results_dir}[/bold green]")
    
    def _get_file_description(self, filename: str) -> str:
        """Get description for result files."""
        descriptions = {
            'session_report.md': 'Comprehensive session summary',
            'Upload_to_Givebutter.csv': 'Ready for Givebutter web upload', 
            'archived_contacts.csv': 'Audit: Contacts that were archived',
            'real_contacts_preserved.csv': 'Audit: Protected real contacts'
        }
        return descriptions.get(filename, 'Session output file')
    
    def _find_file_in_directory(self, directory: Path, file_description: str) -> Optional[Path]:
        """Find any CSV file in the specified directory."""
        if not directory.exists():
            print_error_panel(f"Directory does not exist: {directory}")
            return None
            
        csv_files = list(directory.glob("*.csv"))
        if not csv_files:
            print_error_panel(f"No CSV files found in {file_description} directory: {directory}")
            return None
        
        if len(csv_files) == 1:
            return csv_files[0]
        
        # Multiple files - let user choose
        file_options = []
        for csv_file in csv_files:
            file_info = validate_csv_file(str(csv_file))
            file_options.append({
                'path': str(csv_file),
                'name': csv_file.name,
                'description': f"{file_info['estimated_rows']:,} rows" if file_info['valid'] else "Invalid CSV"
            })
        
        selected_path = prompt_file_selection(file_options, file_description)
        return Path(selected_path) if selected_path else None


def main():
    """Entry point for Contact Sync v2."""
    app = ContactSyncCLI()
    app.run()


if __name__ == "__main__":
    main()
