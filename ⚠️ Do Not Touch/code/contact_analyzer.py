"""
Contact Analysis Engine - Mass vs Real Contact Detection.

Critical business logic for identifying placeholder mass email contacts vs real human 
contacts, conflict detection, and safe archiving decisions.
"""

import re
from typing import List, Set, Dict, Tuple, Optional
from dataclasses import dataclass
from csv_processor import ContactRecord


@dataclass
class AnalysisResults:
    """Results from contact analysis operations."""
    total_contacts: int
    mass_email_contacts: List[ContactRecord]
    real_contacts: List[ContactRecord]
    target_tag_contacts: List[ContactRecord]
    email_conflicts: Dict[str, ContactRecord]
    
    def get_stats(self) -> Dict[str, int]:
        """Get analysis statistics."""
        return {
            'total_contacts': self.total_contacts,
            'mass_email_count': len(self.mass_email_contacts),
            'real_contacts_count': len(self.real_contacts),
            'target_tag_count': len(self.target_tag_contacts),
            'email_conflicts': len(self.email_conflicts)
        }


class ContactAnalyzer:
    """Analyzes contacts to determine archiving and preservation strategies."""
    
    def __init__(self, target_tags: List[str], preserve_tags: Optional[List[str]] = None):
        """
        Initialize analyzer with tag configuration.
        
        Args:
            target_tags: Tags identifying mass email contacts to potentially archive
            preserve_tags: Tags that should never be archived (safety list)
        """
        self.target_tags = target_tags
        self.preserve_tags = preserve_tags or []
        
        # Compile regex patterns for efficiency
        self.placeholder_pattern = re.compile(r'^[FS]\.\d{2}\.\d+$')
        self.last_name_pattern = re.compile(r'^L\.\d{2}\.\d+$')
        
    def analyze_contacts(self, contacts: List[ContactRecord], 
                        new_emails: Set[str]) -> AnalysisResults:
        """
        Perform comprehensive contact analysis.
        
        Args:
            contacts: All contacts from Givebutter export
            new_emails: Set of new semester emails to add
            
        Returns:
            AnalysisResults with categorized contacts and conflicts
        """
        mass_email_contacts = []
        real_contacts = []
        target_tag_contacts = []
        email_conflicts = {}
        
        for contact in contacts:
            # Check if contact has target tags
            has_target_tags = any(tag in contact.tags for tag in self.target_tags)
            
            if has_target_tags:
                target_tag_contacts.append(contact)
                
            # Determine if this is a mass email contact (placeholder name)
            if self._is_mass_email_contact(contact):
                mass_email_contacts.append(contact)
            else:
                # Real contact - check for email conflicts with new list
                real_contacts.append(contact)
                
                if contact.primary_email in new_emails:
                    email_conflicts[contact.primary_email] = contact
        
        return AnalysisResults(
            total_contacts=len(contacts),
            mass_email_contacts=mass_email_contacts,
            real_contacts=real_contacts,
            target_tag_contacts=target_tag_contacts,
            email_conflicts=email_conflicts
        )
    
    def identify_contacts_to_archive(self, contacts: List[ContactRecord]) -> List[ContactRecord]:
        """
        Identify all mass email contacts that should be archived.
        
        This implements the "clean slate" strategy - archive ALL placeholder contacts
        with target tags to eliminate tag pollution and duplicates.
        
        Args:
            contacts: All contacts from Givebutter export
            
        Returns:
            List of contacts that should be archived
        """
        contacts_to_archive = []
        
        for contact in contacts:
            # Must have target tags to be considered for archiving
            if not any(tag in contact.tags for tag in self.target_tags):
                continue
                
            # Must be mass email contact (placeholder name)
            if not self._is_mass_email_contact(contact):
                continue
                
            # Safety check - don't archive if has preserve tags
            if any(tag in contact.tags for tag in self.preserve_tags):
                continue
                
            contacts_to_archive.append(contact)
        
        return contacts_to_archive
    
    def identify_real_contacts(self, contacts: List[ContactRecord]) -> List[ContactRecord]:
        """
        Identify all real (human-named) contacts that should be preserved.
        
        Returns:
            List of real contacts to preserve
        """
        real_contacts = []
        
        for contact in contacts:
            if not self._is_mass_email_contact(contact):
                real_contacts.append(contact)
        
        return real_contacts
    
    def detect_email_conflicts(self, new_emails: Set[str], 
                              real_contacts: List[ContactRecord]) -> Dict[str, ContactRecord]:
        """
        Detect new emails that conflict with existing real contacts.
        
        Args:
            new_emails: Set of new emails to add
            real_contacts: List of existing real contacts
            
        Returns:
            Dictionary mapping conflicting emails to existing contacts
        """
        conflicts = {}
        real_emails = {contact.primary_email for contact in real_contacts}
        
        for email in new_emails:
            if email in real_emails:
                # Find the conflicting contact
                for contact in real_contacts:
                    if contact.primary_email == email:
                        conflicts[email] = contact
                        break
        
        return conflicts
    
    def _is_mass_email_contact(self, contact: ContactRecord) -> bool:
        """
        Determine if contact is a mass email contact based on placeholder name pattern.
        
        Mass email contacts have pattern: F.XX.N, L.XX.N where XX is year and N is sequence
        Examples: F.25.1, L.25.1 or F.26.43786, L.26.43786
        
        Args:
            contact: ContactRecord to analyze
            
        Returns:
            True if contact has placeholder names, False otherwise
        """
        first_name = contact.first_name or ""
        last_name = contact.last_name or ""
        
        # Check if both names match the placeholder pattern
        first_match = bool(self.placeholder_pattern.match(first_name))
        last_match = bool(self.last_name_pattern.match(last_name))
        
        return first_match and last_match
    
    def _has_extra_tags(self, contact: ContactRecord, allowed_tags: List[str]) -> bool:
        """
        Check if contact has tags beyond the allowed set.
        
        Args:
            contact: ContactRecord to check
            allowed_tags: List of allowed tag names
            
        Returns:
            True if contact has additional tags beyond allowed set
        """
        contact_tags = set(contact.tags)
        allowed_set = set(allowed_tags)
        
        # Check if there are any tags not in the allowed set
        extra_tags = contact_tags - allowed_set
        return len(extra_tags) > 0
    
    def get_analysis_summary(self, analysis: AnalysisResults, 
                           contacts_to_archive: List[ContactRecord]) -> Dict[str, any]:
        """
        Generate comprehensive analysis summary.
        
        Args:
            analysis: AnalysisResults from analysis
            contacts_to_archive: List of contacts identified for archiving
            
        Returns:
            Dictionary with detailed analysis summary
        """
        stats = analysis.get_stats()
        
        return {
            'total_contacts_analyzed': stats['total_contacts'],
            'mass_email_contacts_found': stats['mass_email_count'],
            'real_contacts_preserved': stats['real_contacts_count'],
            'contacts_to_archive': len(contacts_to_archive),
            'email_conflicts_detected': stats['email_conflicts'],
            'archive_percentage': (len(contacts_to_archive) / max(stats['total_contacts'], 1)) * 100,
            'conflict_details': [
                {
                    'email': email,
                    'existing_contact': f"{contact.first_name} {contact.last_name}",
                    'contact_id': contact.contact_id
                }
                for email, contact in analysis.email_conflicts.items()
            ]
        }


def validate_placeholder_name_pattern(first_name: str, last_name: str) -> bool:
    """
    Validate that names follow the expected placeholder pattern.
    
    This is a standalone utility function for external validation.
    
    Args:
        first_name: First name to validate
        last_name: Last name to validate
        
    Returns:
        True if names match placeholder pattern
    """
    placeholder_pattern = r'^[FS]\.\d{2}\.\d+$'
    last_name_pattern = r'^L\.\d{2}\.\d+$'
    
    first_match = bool(re.match(placeholder_pattern, first_name or ''))
    last_match = bool(re.match(last_name_pattern, last_name or ''))
    
    return first_match and last_match
