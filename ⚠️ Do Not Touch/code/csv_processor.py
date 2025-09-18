"""
CSV Processing Engine - Handle Givebutter exports and email lists.

Processes large CSV files efficiently, extracting contact data, validating formats,
and preparing data structures for analysis and archiving operations.
"""

import csv
import re
from typing import Dict, List, Set, Optional, Iterator
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ContactRecord:
    """Structured contact data from Givebutter export."""
    contact_id: str
    first_name: str
    last_name: str
    primary_email: str
    tags: List[str]
    email_subscribed: bool
    created_at: str
    updated_at: str
    
    # Additional fields that might be useful
    additional_emails: str = ""
    primary_phone: str = ""
    notes: str = ""


class GivebutterExportProcessor:
    """Processes Givebutter full contact export CSV files."""
    
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.contacts: List[ContactRecord] = []
        self.total_rows = 0
        self.processed_rows = 0
        self.error_rows = 0
        
    def load_contacts(self, progress_callback: Optional[callable] = None) -> List[ContactRecord]:
        """
        Load and parse contacts from Givebutter export CSV.
        
        Args:
            progress_callback: Optional function to call with progress updates
            
        Returns:
            List of ContactRecord objects
        """
        if not self.file_path.exists():
            raise FileNotFoundError(f"Export file not found: {self.file_path}")
            
        # First pass: count total rows for progress tracking
        with open(self.file_path, 'r', encoding='utf-8') as f:
            self.total_rows = sum(1 for _ in f) - 1  # Subtract header row
            
        contacts = []
        
        with open(self.file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row_num, row in enumerate(reader, 1):
                try:
                    contact = self._parse_contact_row(row)
                    if contact:
                        contacts.append(contact)
                        
                    self.processed_rows += 1
                    
                    # Call progress callback if provided
                    if progress_callback and row_num % 1000 == 0:
                        progress_callback(row_num, self.total_rows)
                        
                except Exception as e:
                    self.error_rows += 1
                    # Log error but continue processing
                    print(f"Error processing row {row_num}: {e}")
                    
        self.contacts = contacts
        return contacts
        
    def _parse_contact_row(self, row: Dict[str, str]) -> Optional[ContactRecord]:
        """Parse a single CSV row into ContactRecord."""
        try:
            def get_field(fields: List[str]) -> str:
                for name in fields:
                    val = row.get(name)
                    if val is not None and str(val).strip() != "":
                        return str(val).strip()
                return ""

            # Dual-header support: prefer Givebutter's header, fallback to simpler variants
            contact_id = get_field(["Givebutter Contact ID", "Contact ID"])  # dual header
            primary_email = get_field(["Primary Email", "Email"]).lower()
            
            # Skip rows without essential data
            if not contact_id or not primary_email:
                return None
                
            # Parse name fields
            first_name = get_field(["First Name"])  # required name fields
            last_name = get_field(["Last Name"]) 
            
            # Parse tags - Givebutter exports tags as comma-separated string
            tags_raw = row.get("Tags", "")
            tags = self._parse_tags(tags_raw)
            
            # Parse subscription status
            email_subscribed = self._parse_boolean(row.get("Engage Email Subscribed", "FALSE"))
            
            return ContactRecord(
                contact_id=contact_id,
                first_name=first_name,
                last_name=last_name,
                primary_email=primary_email,
                tags=tags,
                email_subscribed=email_subscribed,
                created_at=row.get("Date Created (UTC)", ""),
                updated_at=row.get("Last Modified (UTC)", ""),
                additional_emails=row.get("Additional Emails", ""),
                primary_phone=row.get("Primary Phone", ""),
                notes=row.get("Notes", "")
            )
            
        except Exception as e:
            raise ValueError(f"Failed to parse contact row: {e}")
            
    def _parse_tags(self, tags_string: str) -> List[str]:
        """Parse comma-separated tags string into list."""
        if not tags_string or tags_string.strip() == "":
            return []
            
        # Split by comma and clean up each tag
        tags = [tag.strip() for tag in tags_string.split(",")]
        return [tag for tag in tags if tag]  # Remove empty strings
        
    def _parse_boolean(self, value: str) -> bool:
        """Parse boolean value from CSV string."""
        if isinstance(value, bool):
            return value
        return str(value).upper() in ['TRUE', '1', 'YES', 'Y']
        
    def get_processing_stats(self) -> Dict[str, int]:
        """Get processing statistics."""
        return {
            'total_rows': self.total_rows,
            'processed_rows': self.processed_rows,
            'error_rows': self.error_rows,
            'success_rate': (self.processed_rows / max(self.total_rows, 1)) * 100
        }


class EmailListProcessor:
    """Processes new semester email list CSV files."""
    
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.emails: Set[str] = set()
        self.total_emails = 0
        self.duplicate_count = 0
        self.invalid_count = 0
        
    def load_emails(self) -> Set[str]:
        """Load and validate emails from CSV file."""
        if not self.file_path.exists():
            raise FileNotFoundError(f"Email list file not found: {self.file_path}")
            
        emails = set()
        
        with open(self.file_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            
            # Skip header row if present
            first_row = next(reader, None)
            if first_row and self._looks_like_header(first_row[0]):
                pass  # Skip header
            else:
                # Process first row as data
                if first_row:
                    email = self._validate_email(first_row[0])
                    if email:
                        emails.add(email)
                        
            # Process remaining rows
            for row in reader:
                if row and len(row) > 0:
                    self.total_emails += 1
                    email = self._validate_email(row[0])
                    
                    if email:
                        if email in emails:
                            self.duplicate_count += 1
                        else:
                            emails.add(email)
                    else:
                        self.invalid_count += 1
                        
        self.emails = emails
        return emails
        
    def _looks_like_header(self, value: str) -> bool:
        """Determine if first row looks like a header."""
        header_keywords = ['email', 'address', 'contact', 'student']
        return any(keyword in value.lower() for keyword in header_keywords)
        
    def _validate_email(self, email_str: str) -> Optional[str]:
        """Validate and normalize email address."""
        if not email_str:
            return None
            
        email = email_str.strip().lower()
        
        # Basic email validation regex
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if re.match(email_pattern, email):
            return email
        return None
        
    def get_processing_stats(self) -> Dict[str, int]:
        """Get email processing statistics."""
        return {
            'total_emails': self.total_emails,
            'valid_emails': len(self.emails),
            'duplicate_count': self.duplicate_count,
            'invalid_count': self.invalid_count,
            'success_rate': (len(self.emails) / max(self.total_emails, 1)) * 100
        }


def detect_csv_format(file_path: str) -> str:
    """
    Detect whether CSV is a Givebutter export or email list.
    
    Returns:
        'givebutter_export', 'email_list', or 'unknown'
    """
    path = Path(file_path)
    if not path.exists():
        return 'unknown'
        
    try:
        with open(path, 'r', encoding='utf-8') as f:
            # Read first few lines to detect format
            first_line = f.readline().strip()
            
            # Check for Givebutter export headers
            givebutter_headers = [
                'Givebutter Contact ID',
                'Primary Email', 
                'First Name',
                'Last Name',
                'Tags'
            ]
            
            if any(header in first_line for header in givebutter_headers):
                return 'givebutter_export'
                
            # Check for simple email list format
            second_line = f.readline().strip()
            if '@' in first_line or '@' in second_line:
                return 'email_list'
                
        return 'unknown'
        
    except Exception:
        return 'unknown'


def validate_csv_file(file_path: str) -> Dict[str, any]:
    """
    Validate CSV file and return information about its contents.
    
    Returns:
        Dictionary with validation results and file information
    """
    path = Path(file_path)
    
    if not path.exists():
        return {
            'valid': False,
            'error': f'File not found: {file_path}',
            'format': 'unknown',
            'estimated_rows': 0
        }
        
    try:
        # Get basic file info
        file_size = path.stat().st_size
        format_type = detect_csv_format(file_path)
        
        # Count rows
        with open(path, 'r', encoding='utf-8') as f:
            row_count = sum(1 for _ in f) - 1  # Subtract header
            
        return {
            'valid': True,
            'format': format_type,
            'file_size_mb': file_size / (1024 * 1024),
            'estimated_rows': row_count,
            'file_path': str(path)
        }
        
    except Exception as e:
        return {
            'valid': False,
            'error': str(e),
            'format': 'unknown',
            'estimated_rows': 0
        }
