"""
Session Management System - Organized file handling and reporting.

Handles user-named sessions with clean directory structure, progress tracking,
checkpoint management, and comprehensive result reporting.
"""

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict


@dataclass
class SessionConfig:
    """Session configuration and metadata."""
    session_name: str
    created_at: str
    current_tags: List[str]
    new_tag: str
    batch_tags: List[str]
    semester: str
    api_key_hash: str  # Hashed for security, not stored in plain text
    

@dataclass 
class SessionResults:
    """Session execution results and statistics."""
    session_name: str
    start_time: str
    end_time: Optional[str] = None
    duration_minutes: Optional[float] = None
    
    # Analysis phase results
    total_contacts_analyzed: int = 0
    mass_email_contacts_identified: int = 0
    real_contacts_preserved: int = 0
    
    # Archive phase results  
    contacts_archived: int = 0
    archive_failures: int = 0
    
    # Generation phase results
    new_contacts_generated: int = 0
    email_conflicts_detected: int = 0
    
    # File outputs
    generated_files: List[str] = None
    
    def __post_init__(self):
        if self.generated_files is None:
            self.generated_files = []


class SessionManager:
    """Manages session organization, checkpoints, and reporting."""
    
    def __init__(self, session_name: str, base_dir: str = "🔄 Sync Sessions"):
        self.session_name = session_name
        self.base_dir = Path(base_dir)
        self.session_dir = self.base_dir / session_name
        
        # Session subdirectories (emoji paths by default)
        self.inputs_dir = self.session_dir / "📥 Inputs"
        self.full_export_dir = self.inputs_dir / "📦 Full Export"
        self.new_emails_dir = self.inputs_dir / "✉️ New Emails"
        self.results_dir = self.session_dir / "📄 Results"
        self.checkpoints_dir = self.session_dir / "📌 Checkpoints"
        self.logs_dir = self.session_dir / "🧾 Logs"

        # Legacy fallback mapping for pre-emoji sessions
        legacy_inputs = self.session_dir / "inputs"
        legacy_results = self.session_dir / "results"
        legacy_checkpoints = self.session_dir / "checkpoints"
        legacy_logs = self.session_dir / "logs"
        legacy_full_export = legacy_inputs / "full_export"
        legacy_new_emails = legacy_inputs / "new_emails"

        if not self.inputs_dir.exists() and legacy_inputs.exists():
            self.inputs_dir = legacy_inputs
        if not self.full_export_dir.exists() and legacy_full_export.exists():
            self.full_export_dir = legacy_full_export
        if not self.new_emails_dir.exists() and legacy_new_emails.exists():
            self.new_emails_dir = legacy_new_emails
        if not self.results_dir.exists() and legacy_results.exists():
            self.results_dir = legacy_results
        if not self.checkpoints_dir.exists() and legacy_checkpoints.exists():
            self.checkpoints_dir = legacy_checkpoints
        if not self.logs_dir.exists() and legacy_logs.exists():
            self.logs_dir = legacy_logs
        
        self.config: Optional[SessionConfig] = None
        self.results: Optional[SessionResults] = None
        
    def setup_session_structure(self) -> None:
        """Create organized directory structure for session."""
        directories = [
            self.session_dir,
            self.inputs_dir,
            self.full_export_dir,
            self.new_emails_dir,
            self.results_dir,
            self.checkpoints_dir,
            self.logs_dir
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            
    def save_config(self, config: SessionConfig) -> None:
        """Save session configuration."""
        self.config = config
        config_path = self.session_dir / "session.json"
        
        with open(config_path, 'w') as f:
            json.dump(asdict(config), f, indent=2)
            
    def load_config(self) -> Optional[SessionConfig]:
        """Load existing session configuration."""
        config_path = self.session_dir / "session.json"
        
        if not config_path.exists():
            return None
            
        with open(config_path, 'r') as f:
            data = json.load(f)
            
        self.config = SessionConfig(**data)
        return self.config
        
    def save_checkpoint(self, operation_type: str, progress_data: Dict[str, Any]) -> str:
        """Save operation progress with timestamp."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        checkpoint_filename = f"{operation_type}_{timestamp}.json"
        checkpoint_path = self.checkpoints_dir / checkpoint_filename
        
        checkpoint_data = {
            'session_name': self.session_name,
            'operation_type': operation_type,
            'timestamp': datetime.now().isoformat(),
            'progress_data': progress_data
        }
        
        with open(checkpoint_path, 'w') as f:
            json.dump(checkpoint_data, f, indent=2)
            
        return str(checkpoint_path)
        
    def load_latest_checkpoint(self, operation_type: str) -> Optional[Dict]:
        """Load most recent checkpoint for operation type."""
        pattern = f"{operation_type}_*.json"
        checkpoints = list(self.checkpoints_dir.glob(pattern))
        
        if not checkpoints:
            return None
            
        # Get most recent checkpoint
        latest_checkpoint = max(checkpoints, key=lambda p: p.stat().st_mtime)
        
        with open(latest_checkpoint, 'r') as f:
            return json.load(f)
            
    def copy_input_file(self, source_path: str, filename: str) -> str:
        """Copy input file to session inputs directory."""
        source = Path(source_path)
        destination = self.inputs_dir / filename
        
        shutil.copy2(source, destination)
        return str(destination)
        
    def generate_markdown_report(self, results: SessionResults) -> str:
        """Generate comprehensive session report in markdown format."""
        self.results = results
        
        # Calculate duration if not set
        if results.end_time and results.start_time:
            start = datetime.fromisoformat(results.start_time.replace('Z', '+00:00'))
            end = datetime.fromisoformat(results.end_time.replace('Z', '+00:00'))
            duration = (end - start).total_seconds() / 60
            results.duration_minutes = duration
            
        report_template = f"""# Contact Sync Session: {results.session_name}

**Date**: {datetime.now().strftime('%B %d, %Y')}  
**Duration**: {results.duration_minutes:.1f} minutes  
**Status**: {'✅ Completed' if results.end_time else '🔄 In Progress'}

## Executive Summary

- **Contacts Analyzed**: {results.total_contacts_analyzed:,}
- **Mass Emails Archived**: {results.contacts_archived:,}
- **Real Contacts Preserved**: {results.real_contacts_preserved:,}  
- **New Contacts Ready**: {results.new_contacts_generated:,}
- **Email Conflicts Detected**: {results.email_conflicts_detected:,}

## Phase Results

### 📊 Analysis Phase
- Total contacts processed from export: **{results.total_contacts_analyzed:,}**
- Mass email contacts identified: **{results.mass_email_contacts_identified:,}**
- Real contacts preserved: **{results.real_contacts_preserved:,}**

### 🗂️ Archive Phase  
- Contacts successfully archived: **{results.contacts_archived:,}**
- Archive operation failures: **{results.archive_failures}**
- Success rate: **{((results.contacts_archived / max(results.mass_email_contacts_identified, 1)) * 100):.1f}%**

### 📋 Generation Phase
- New contacts prepared: **{results.new_contacts_generated:,}**
- Email conflicts with real contacts: **{results.email_conflicts_detected:,}**

## Generated Files

"""
        
        # Add file links if any generated files exist
        if results.generated_files:
            for file_path in results.generated_files:
                p = Path(file_path)
                try:
                    rel = p.relative_to(self.results_dir)
                except Exception:
                    rel = p.name
                report_template += f"- [📄 {p.name}]({rel.as_posix()})\n"
        else:
            report_template += "No files generated yet.\n"
            
        report_template += f"""
## Next Steps

1. **Review Results**: Examine the generated files above
2. **Upload to Givebutter**: Use the bulk upload CSV in the web interface
3. **Verify Protection**: Check that real contacts remained intact
4. **Test Email Segments**: Validate new UGA.S.1-8 tag distribution

## Session Details

- **Session Directory**: `🔄 Sync Sessions/{self.session_name}/`
- **Configuration**: [session.json](../session.json)
- **Logs**: [`🧾 Logs/`](../🧾\ Logs/)
- **Checkpoints**: [`📌 Checkpoints/`](../📌\ Checkpoints/)

---
*Generated by Contact Sync v2.0 on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        
        # Save report to results directory
        report_path = self.results_dir / "session_report.md"
        with open(report_path, 'w') as f:
            f.write(report_template)
            
        return str(report_path)
        
    def get_session_status(self) -> Dict[str, Any]:
        """Get current session status and progress."""
        return {
            'session_name': self.session_name,
            'session_dir': str(self.session_dir),
            'config_exists': (self.session_dir / "session.json").exists(),
            'inputs_count': len(list(self.inputs_dir.glob('*'))) if self.inputs_dir.exists() else 0,
            'results_count': len(list(self.results_dir.glob('*'))) if self.results_dir.exists() else 0,
            'checkpoints_count': len(list(self.checkpoints_dir.glob('*.json'))) if self.checkpoints_dir.exists() else 0,
            'has_report': (self.results_dir / "session_report.md").exists(),
        }
        
    def cleanup_session(self, keep_results: bool = True) -> None:
        """Clean up session files, optionally keeping results."""
        if keep_results:
            # Remove only temporary files
            if self.checkpoints_dir.exists():
                shutil.rmtree(self.checkpoints_dir)
            if self.logs_dir.exists():
                shutil.rmtree(self.logs_dir)
        else:
            # Remove entire session directory
            if self.session_dir.exists():
                shutil.rmtree(self.session_dir)
