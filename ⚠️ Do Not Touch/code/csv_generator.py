"""
CSV Generation Engine - Create bulk upload files for Givebutter.

Generates properly formatted CSV files for Givebutter web bulk upload, with conflict
detection, name generation, and tag distribution for new semester contacts.
"""

import csv
import random
from typing import List, Set, Dict, Tuple, Optional
from dataclasses import dataclass
from pathlib import Path

from csv_processor import ContactRecord


@dataclass
class BulkUploadContact:
    """Contact data formatted for Givebutter bulk upload."""
    first_name: str
    last_name: str
    primary_email: str
    tags: str  # Comma-separated string
    email_subscription_status: int  # 1 for subscribed, 0 for unsubscribed
    

@dataclass
class GenerationResults:
    """Results from CSV generation process."""
    total_new_emails: int
    contacts_generated: int
    emails_skipped_due_to_conflicts: int
    generated_file_path: str
    conflicts_file_path: Optional[str] = None
    
    def get_stats(self) -> Dict[str, any]:
        """Get generation statistics."""
        return {
            'total_new_emails': self.total_new_emails,
            'contacts_generated': self.contacts_generated,
            'emails_skipped': self.emails_skipped_due_to_conflicts,
            'processing_rate': (self.contacts_generated / max(self.total_new_emails, 1)) * 100,
            'generated_file': self.generated_file_path
        }


class CSVGenerator:
    """Generates CSV files for Givebutter bulk contact upload."""
    
    def __init__(self, semester: str, new_tag: str, batch_tags: List[str]):
        """
        Initialize CSV generator.
        
        Args:
            semester: Semester identifier (e.g., "F2025")
            new_tag: Main semester tag (e.g., "UGA Students F2025")
            batch_tags: List of batch tags for distribution (e.g., ["UGA.S.1", "UGA.S.2", ...])
        """
        self.semester = semester
        self.new_tag = new_tag
        self.batch_tags = batch_tags
        self.name_counter = 1
        
    def generate_bulk_upload_csv(self, new_emails: Set[str], 
                                real_contacts: List[ContactRecord],
                                output_path: str) -> GenerationResults:
        """
        Generate CSV file for Givebutter bulk upload.
        
        Args:
            new_emails: Set of new email addresses to add
            real_contacts: List of existing real contacts (for conflict detection)
            output_path: Path where CSV file should be saved
            
        Returns:
            GenerationResults with statistics and file paths
        """
        # Detect email conflicts with existing real contacts
        real_emails = {contact.primary_email for contact in real_contacts}
        conflicting_emails = new_emails.intersection(real_emails)
        clean_emails = new_emails - conflicting_emails
        
        # Generate contact records for clean emails
        bulk_contacts = []
        for email in clean_emails:
            contact = self._generate_contact_for_email(email)
            bulk_contacts.append(contact)
            
        # Save bulk upload CSV
        output_file = Path(output_path)
        self._write_bulk_upload_csv(bulk_contacts, output_file)
        
        # Note: Conflicts CSV generation removed - user found it confusing
        # Conflicts are logged but no separate file is generated
        
        return GenerationResults(
            total_new_emails=len(new_emails),
            contacts_generated=len(bulk_contacts),
            emails_skipped_due_to_conflicts=len(conflicting_emails),
            generated_file_path=str(output_file),
            conflicts_file_path=None  # No conflicts file generated
        )
        
    def _generate_contact_for_email(self, email: str) -> BulkUploadContact:
        """Generate a bulk upload contact for an email address."""
        # Generate placeholder names
        first_name, last_name = self._generate_placeholder_names()
        
        # Create tag list
        tags = [self.new_tag]
        
        # Add batch tag for distribution
        if self.batch_tags:
            batch_tag = self._select_batch_tag()
            tags.append(batch_tag)
            
        # Join tags as comma-separated string
        tags_string = ", ".join(tags)
        
        return BulkUploadContact(
            first_name=first_name,
            last_name=last_name,
            primary_email=email,
            tags=tags_string,
            email_subscription_status=1  # Default to subscribed
        )
        
    def _generate_placeholder_names(self) -> Tuple[str, str]:
        """
        Generate placeholder names based on semester.
        
        Returns:
            Tuple of (first_name, last_name)
        """
        # Extract year suffix from semester (F2025 -> 26)
        if len(self.semester) >= 4:
            year_str = self.semester[1:]  # Remove F/S prefix
            try:
                year = int(year_str)
                year_suffix = str(year)[-2:]  # Last 2 digits
            except ValueError:
                year_suffix = "25"  # Default fallback
        else:
            year_suffix = "25"
            
        # Generate names: F.26.1, L.26.1, F.26.2, L.26.2, etc.
        first_name = f"{self.semester[0]}.{year_suffix}.{self.name_counter}"
        last_name = f"L.{year_suffix}.{self.name_counter}"
        
        self.name_counter += 1
        
        return first_name, last_name
        
    def _select_batch_tag(self) -> str:
        """Select batch tag for even distribution."""
        if not self.batch_tags:
            return ""
            
        # Use modulo for even distribution
        index = (self.name_counter - 1) % len(self.batch_tags)
        return self.batch_tags[index]
        
    def _write_bulk_upload_csv(self, contacts: List[BulkUploadContact], output_file: Path) -> None:
        """Write contacts to Givebutter bulk upload CSV format."""
        # Ensure output directory exists
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write header row (Givebutter bulk upload format)
            writer.writerow([
                'First Name',
                'Last Name', 
                'Primary Email',
                'Tags',
                'Email Subscription Status'
            ])
            
            # Write contact rows
            for contact in contacts:
                writer.writerow([
                    contact.first_name,
                    contact.last_name,
                    contact.primary_email,
                    contact.tags,
                    contact.email_subscription_status
                ])
                
    def _write_conflicts_report(self, conflicting_emails: Set[str], 
                               real_contacts: List[ContactRecord],
                               output_file: Path) -> None:
        """Write conflicts report showing emails that couldn't be added."""
        # Create lookup for real contacts
        contact_lookup = {contact.primary_email: contact for contact in real_contacts}
        
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow([
                'Conflicting Email',
                'Existing Contact Name',
                'Existing Contact ID',
                'Existing Tags',
                'Reason Skipped'
            ])
            
            # Write conflict rows
            for email in conflicting_emails:
                existing_contact = contact_lookup.get(email)
                if existing_contact:
                    writer.writerow([
                        email,
                        f"{existing_contact.first_name} {existing_contact.last_name}",
                        existing_contact.contact_id,
                        ", ".join(existing_contact.tags),
                        "Email already used by real contact"
                    ])
                else:
                    writer.writerow([
                        email,
                        "Unknown",
                        "Unknown",
                        "",
                        "Contact lookup failed"
                    ])
    
    def generate_archived_contacts_csv(self, archived_contacts: List[ContactRecord],
                                     output_path: str) -> str:
        """
        Generate CSV report of contacts that were archived.
        
        Args:
            archived_contacts: List of contacts that were archived
            output_path: Path where CSV should be saved
            
        Returns:
            Path to generated CSV file
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow([
                'Contact ID',
                'First Name',
                'Last Name',
                'Email',
                'Tags',
                'Created Date',
                'Archive Reason'
            ])
            
            # Write archived contact rows
            for contact in archived_contacts:
                writer.writerow([
                    contact.contact_id,
                    contact.first_name,
                    contact.last_name,
                    contact.primary_email,
                    ", ".join(contact.tags),
                    contact.created_at,
                    "Mass email contact with old semester tags"
                ])
        
        return str(output_file)
        
    def generate_real_contacts_csv(self, real_contacts: List[ContactRecord],
                                  output_path: str) -> str:
        """
        Generate CSV report of real contacts that were preserved.
        
        Args:
            real_contacts: List of real contacts that were preserved
            output_path: Path where CSV should be saved
            
        Returns:
            Path to generated CSV file
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow([
                'Contact ID',
                'First Name',
                'Last Name',
                'Email',
                'Tags',
                'Phone',
                'Created Date',
                'Preservation Reason'
            ])
            
            # Write real contact rows
            for contact in real_contacts:
                writer.writerow([
                    contact.contact_id,
                    contact.first_name,
                    contact.last_name,
                    contact.primary_email,
                    ", ".join(contact.tags),
                    contact.primary_phone,
                    contact.created_at,
                    "Real contact with human name - preserved"
                ])
        
        return str(output_file)
    
    def validate_generated_csv(self, csv_path: str) -> Dict[str, any]:
        """
        Validate that generated CSV meets Givebutter requirements.
        
        Args:
            csv_path: Path to CSV file to validate
            
        Returns:
            Dictionary with validation results
        """
        issues = []
        contact_count = 0
        
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                # Check header format
                expected_headers = {'First Name', 'Last Name', 'Primary Email', 'Tags', 'Email Subscription Status'}
                actual_headers = set(reader.fieldnames or [])
                
                if expected_headers != actual_headers:
                    missing = expected_headers - actual_headers
                    extra = actual_headers - expected_headers
                    if missing:
                        issues.append(f"Missing headers: {missing}")
                    if extra:
                        issues.append(f"Extra headers: {extra}")
                
                # Check data rows
                emails_seen = set()
                for row_num, row in enumerate(reader, 2):  # Start at 2 (after header)
                    contact_count += 1
                    
                    # Check required fields
                    if not row.get('Primary Email'):
                        issues.append(f"Row {row_num}: Missing email")
                    elif row['Primary Email'] in emails_seen:
                        issues.append(f"Row {row_num}: Duplicate email {row['Primary Email']}")
                    else:
                        emails_seen.add(row['Primary Email'])
                    
                    if not row.get('First Name'):
                        issues.append(f"Row {row_num}: Missing first name")
                    
                    if not row.get('Last Name'):
                        issues.append(f"Row {row_num}: Missing last name")
                        
                    # Check email subscription status
                    subscription = row.get('Email Subscription Status', '')
                    if subscription not in ['0', '1']:
                        issues.append(f"Row {row_num}: Invalid subscription status '{subscription}' (must be 0 or 1)")
        
        except Exception as e:
            issues.append(f"File reading error: {str(e)}")
        
        return {
            'valid': len(issues) == 0,
            'contact_count': contact_count,
            'issues': issues,
            'file_path': csv_path
        }
