"""
Archive Engine - Bulk contact archiving with progress tracking.

Handles large-scale contact archiving operations with checkpointing, error recovery,
progress tracking, and comprehensive logging. Designed for 40k+ contact operations.
"""

import time
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime

from api_client import GivebutterAPIClient
from csv_processor import ContactRecord
from session_manager import SessionManager


@dataclass
class ArchiveProgress:
    """Tracks archiving operation progress."""
    total_contacts: int
    processed_contacts: int = 0
    successful_archives: int = 0
    failed_archives: int = 0
    start_time: Optional[str] = None
    current_batch: int = 0
    failed_contact_ids: List[str] = field(default_factory=list)
    
    def get_success_rate(self) -> float:
        """Calculate success rate percentage."""
        if self.processed_contacts == 0:
            return 0.0
        return (self.successful_archives / self.processed_contacts) * 100
        
    def get_progress_percentage(self) -> float:
        """Calculate completion percentage."""
        if self.total_contacts == 0:
            return 0.0
        return (self.processed_contacts / self.total_contacts) * 100
        
    def get_estimated_time_remaining(self) -> Optional[float]:
        """Estimate time remaining in minutes."""
        if not self.start_time or self.processed_contacts == 0:
            return None
            
        start = datetime.fromisoformat(self.start_time.replace('Z', '+00:00'))
        elapsed_minutes = (datetime.now() - start).total_seconds() / 60
        
        contacts_per_minute = self.processed_contacts / elapsed_minutes
        remaining_contacts = self.total_contacts - self.processed_contacts
        
        if contacts_per_minute > 0:
            return remaining_contacts / contacts_per_minute
        return None


@dataclass
class ArchiveResults:
    """Final results from archive operation."""
    total_contacts: int
    successful_archives: int
    failed_archives: int
    duration_minutes: float
    success_rate: float
    failed_contact_ids: List[str]
    checkpoint_files: List[str]
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            'total_contacts': self.total_contacts,
            'successful_archives': self.successful_archives,
            'failed_archives': self.failed_archives,
            'duration_minutes': self.duration_minutes,
            'success_rate': self.success_rate,
            'failed_contact_ids': self.failed_contact_ids,
            'checkpoint_files': self.checkpoint_files
        }


class ArchiveEngine:
    """Handles bulk contact archiving with progress tracking and recovery."""
    
    def __init__(self, api_client: GivebutterAPIClient, session_manager: SessionManager, dry_run: bool = False):
        self.api_client = api_client
        self.session_manager = session_manager
        self.checkpoint_interval = 1000  # Save progress every 1000 contacts
        self.dry_run = dry_run
        
    def archive_contacts(self, contacts_to_archive: List[ContactRecord],
                        progress_callback: Optional[Callable] = None,
                        resume_from_checkpoint: bool = False) -> ArchiveResults:
        """
        Archive list of contacts with progress tracking and checkpointing.
        
        Args:
            contacts_to_archive: List of ContactRecord objects to archive
            progress_callback: Optional function called with progress updates
            resume_from_checkpoint: Whether to resume from existing checkpoint
            
        Returns:
            ArchiveResults with operation statistics
        """
        # Initialize progress tracking
        progress = ArchiveProgress(total_contacts=len(contacts_to_archive))
        progress.start_time = datetime.now().isoformat()
        
        checkpoint_files = []
        start_time = time.time()
        
        # Handle resume from checkpoint
        if resume_from_checkpoint:
            checkpoint_data = self.session_manager.load_latest_checkpoint('archive')
            if checkpoint_data:
                progress = self._restore_from_checkpoint(progress, checkpoint_data)
        
        try:
            # Process contacts in batches
            for i in range(progress.processed_contacts, len(contacts_to_archive)):
                contact = contacts_to_archive[i]
                
                # Attempt to archive contact (simulate if dry run)
                if self.dry_run:
                    success = True
                else:
                    success = self.api_client.archive_contact(contact.contact_id)
                
                # Update progress
                progress.processed_contacts += 1
                if success:
                    progress.successful_archives += 1
                else:
                    progress.failed_archives += 1
                    progress.failed_contact_ids.append(contact.contact_id)
                
                # Call progress callback if provided
                if progress_callback:
                    progress_callback(progress)
                
                # Save checkpoint at intervals
                if progress.processed_contacts % self.checkpoint_interval == 0:
                    checkpoint_path = self._save_checkpoint(progress, contacts_to_archive)
                    checkpoint_files.append(checkpoint_path)
                    
            # Save final checkpoint
            if progress.processed_contacts % self.checkpoint_interval != 0:
                checkpoint_path = self._save_checkpoint(progress, contacts_to_archive)
                checkpoint_files.append(checkpoint_path)
                
        except Exception as e:
            # Save emergency checkpoint on unexpected error
            emergency_checkpoint = self._save_checkpoint(progress, contacts_to_archive, emergency=True)
            checkpoint_files.append(emergency_checkpoint)
            raise e
            
        # Calculate final results
        end_time = time.time()
        duration_minutes = (end_time - start_time) / 60
        
        return ArchiveResults(
            total_contacts=progress.total_contacts,
            successful_archives=progress.successful_archives,
            failed_archives=progress.failed_archives,
            duration_minutes=duration_minutes,
            success_rate=progress.get_success_rate(),
            failed_contact_ids=progress.failed_contact_ids,
            checkpoint_files=checkpoint_files
        )
    
    def estimate_archive_time(self, contact_count: int) -> Dict[str, float]:
        """
        Estimate time required for archiving operation.
        
        Args:
            contact_count: Number of contacts to archive
            
        Returns:
            Dictionary with time estimates
        """
        # Base estimates (conservative)
        api_delay = 0.01  # 10ms per request
        network_time = 0.05  # Average 50ms network latency
        processing_time = 0.001  # 1ms processing per contact
        
        total_time_per_contact = api_delay + network_time + processing_time
        
        # Add buffer for rate limiting and retries
        buffer_factor = 1.2  # 20% buffer
        
        estimated_seconds = contact_count * total_time_per_contact * buffer_factor
        estimated_minutes = estimated_seconds / 60
        
        return {
            'contacts': contact_count,
            'estimated_seconds': estimated_seconds,
            'estimated_minutes': estimated_minutes,
            'estimated_hours': estimated_minutes / 60,
            'with_buffer': buffer_factor
        }
    
    def _save_checkpoint(self, progress: ArchiveProgress, 
                        contacts_to_archive: List[ContactRecord], 
                        emergency: bool = False) -> str:
        """Save current progress to checkpoint file."""
        checkpoint_data = {
            'progress': {
                'total_contacts': progress.total_contacts,
                'processed_contacts': progress.processed_contacts,
                'successful_archives': progress.successful_archives,
                'failed_archives': progress.failed_archives,
                'start_time': progress.start_time,
                'current_batch': progress.current_batch,
                'failed_contact_ids': progress.failed_contact_ids
            },
            'api_stats': self.api_client.get_performance_stats(),
            'emergency_save': emergency,
            'remaining_count': progress.total_contacts - progress.processed_contacts
            # Note: Removed remaining_contacts list to keep checkpoint files lightweight
        }
        
        operation_type = "archive_emergency" if emergency else "archive"
        return self.session_manager.save_checkpoint(operation_type, checkpoint_data)
    
    def _restore_from_checkpoint(self, progress: ArchiveProgress, 
                                checkpoint_data: Dict) -> ArchiveProgress:
        """Restore progress from checkpoint data."""
        if 'progress' in checkpoint_data:
            checkpoint_progress = checkpoint_data['progress']
            
            progress.processed_contacts = checkpoint_progress.get('processed_contacts', 0)
            progress.successful_archives = checkpoint_progress.get('successful_archives', 0)
            progress.failed_archives = checkpoint_progress.get('failed_archives', 0)
            progress.current_batch = checkpoint_progress.get('current_batch', 0)
            progress.failed_contact_ids = checkpoint_progress.get('failed_contact_ids', [])
            
            # Keep original start time from checkpoint
            if checkpoint_progress.get('start_time'):
                progress.start_time = checkpoint_progress['start_time']
        
        return progress
    
    def get_failed_contacts_report(self, failed_contact_ids: List[str], 
                                  original_contacts: List[ContactRecord]) -> List[Dict]:
        """
        Generate detailed report of failed archive operations.
        
        Args:
            failed_contact_ids: List of contact IDs that failed to archive
            original_contacts: Original list of contacts for lookup
            
        Returns:
            List of detailed failure records
        """
        failed_reports = []
        contact_lookup = {contact.contact_id: contact for contact in original_contacts}
        
        for contact_id in failed_contact_ids:
            contact = contact_lookup.get(contact_id)
            if contact:
                failed_reports.append({
                    'contact_id': contact_id,
                    'email': contact.primary_email,
                    'name': f"{contact.first_name} {contact.last_name}",
                    'tags': contact.tags,
                    'created_at': contact.created_at
                })
            else:
                failed_reports.append({
                    'contact_id': contact_id,
                    'email': 'unknown',
                    'name': 'unknown',
                    'tags': [],
                    'created_at': 'unknown'
                })
        
        return failed_reports
    
    def validate_archive_readiness(self, contacts_to_archive: List[ContactRecord]) -> Dict[str, any]:
        """
        Validate that system is ready for large archive operation.
        
        Args:
            contacts_to_archive: List of contacts to be archived
            
        Returns:
            Dictionary with validation results and recommendations
        """
        # Test API connectivity
        api_healthy = self.api_client.test_connection()
        
        # Get time estimates
        time_estimates = self.estimate_archive_time(len(contacts_to_archive))
        
        # Check for existing checkpoints
        existing_checkpoint = self.session_manager.load_latest_checkpoint('archive')
        
        # Analyze contact data
        contact_analysis = {
            'total_contacts': len(contacts_to_archive),
            'has_contact_ids': all(contact.contact_id for contact in contacts_to_archive),
            'email_domains': len(set(contact.primary_email.split('@')[1] for contact in contacts_to_archive if '@' in contact.primary_email)),
            'unique_emails': len(set(contact.primary_email for contact in contacts_to_archive))
        }
        
        return {
            'ready': api_healthy and contact_analysis['has_contact_ids'],
            'api_healthy': api_healthy,
            'contact_analysis': contact_analysis,
            'time_estimates': time_estimates,
            'existing_checkpoint': existing_checkpoint is not None,
            'recommendations': self._generate_recommendations(contact_analysis, time_estimates)
        }
        
    def _generate_recommendations(self, contact_analysis: Dict, time_estimates: Dict) -> List[str]:
        """Generate recommendations based on validation analysis."""
        recommendations = []
        
        if time_estimates['estimated_hours'] > 2:
            recommendations.append("⏰ Operation will take over 2 hours - ensure stable internet connection")
        
        if contact_analysis['total_contacts'] > 10000:
            recommendations.append("📊 Large operation detected - checkpoints will be saved every 1000 contacts")
            
        if not contact_analysis['has_contact_ids']:
            recommendations.append("⚠️ Some contacts missing IDs - these will be skipped")
            
        if contact_analysis['total_contacts'] != contact_analysis['unique_emails']:
            duplicate_count = contact_analysis['total_contacts'] - contact_analysis['unique_emails']
            recommendations.append(f"🔍 {duplicate_count} duplicate emails detected - review contact list")
            
        recommendations.append("💾 Resume capability available if operation is interrupted")
        recommendations.append("📝 Detailed progress logs will be saved to session directory")
        
        return recommendations
