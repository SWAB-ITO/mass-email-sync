"""
Clean Givebutter API Client - Essential functions only.

Focused API client with single-purpose functions for archive-first workflow.
Handles authentication, rate limiting, and error recovery efficiently.
"""

import requests
import time
import logging
from typing import Dict, Optional, List
from dataclasses import dataclass


@dataclass
class APIResponse:
    """Structured API response data."""
    success: bool
    data: Optional[Dict] = None
    error: Optional[str] = None
    status_code: Optional[int] = None


class APIError(Exception):
    """Base exception for API errors."""
    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class GivebutterAPIClient:
    """Clean, focused Givebutter API client for archive operations."""
    
    def __init__(self, api_key: str, base_url: str = "https://api.givebutter.com/v1"):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
        
        # Performance and rate limiting settings
        self.request_delay = 0.01  # 10ms between requests (much faster than old 100ms)
        self.max_retries = 3
        self.retry_delays = [1, 2, 4]  # Exponential backoff
        
        # Statistics tracking
        self.requests_made = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.rate_limit_hits = 0
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> APIResponse:
        """
        Make HTTP request to Givebutter API with error handling.
        
        Args:
            method: HTTP method (GET, POST, DELETE, etc.)
            endpoint: API endpoint path
            data: Optional request payload
            
        Returns:
            APIResponse object with success/failure status and data
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        for attempt in range(self.max_retries + 1):
            try:
                # Add delay between requests for rate limiting
                if attempt > 0:
                    retry_delay = self.retry_delays[min(attempt - 1, len(self.retry_delays) - 1)]
                    self.logger.warning(f"Retrying request in {retry_delay}s (attempt {attempt + 1})")
                    time.sleep(retry_delay)
                else:
                    time.sleep(self.request_delay)
                
                # Make the request
                self.requests_made += 1
                
                if method.upper() == "GET":
                    response = requests.get(url, headers=self.headers, timeout=30)
                elif method.upper() == "POST":
                    response = requests.post(url, headers=self.headers, json=data, timeout=30)
                elif method.upper() == "DELETE":
                    response = requests.delete(url, headers=self.headers, timeout=30)
                elif method.upper() == "PATCH":
                    response = requests.patch(url, headers=self.headers, json=data, timeout=30)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")
                
                # Handle rate limiting (429)
                if response.status_code == 429:
                    self.rate_limit_hits += 1
                    retry_after = int(response.headers.get('Retry-After', 60))
                    self.logger.warning(f"Rate limited. Waiting {retry_after}s")
                    time.sleep(retry_after)
                    continue
                
                # Handle successful responses
                if response.status_code < 400:
                    self.successful_requests += 1
                    response_data = response.json() if response.content else {}
                    return APIResponse(success=True, data=response_data, status_code=response.status_code)
                
                # Handle client/server errors
                self.failed_requests += 1
                error_message = self._parse_error_response(response)
                
                # Don't retry on certain error types
                if response.status_code in [401, 403, 404]:  # Auth, forbidden, not found
                    return APIResponse(
                        success=False, 
                        error=error_message, 
                        status_code=response.status_code
                    )
                
                # Retry on server errors and other issues
                if attempt == self.max_retries:
                    return APIResponse(
                        success=False, 
                        error=error_message, 
                        status_code=response.status_code
                    )
                    
            except requests.exceptions.Timeout:
                error = f"Request timeout (attempt {attempt + 1})"
                self.logger.warning(error)
                if attempt == self.max_retries:
                    self.failed_requests += 1
                    return APIResponse(success=False, error=error)
                    
            except requests.exceptions.ConnectionError:
                error = f"Connection error (attempt {attempt + 1})"
                self.logger.warning(error)
                if attempt == self.max_retries:
                    self.failed_requests += 1
                    return APIResponse(success=False, error=error)
                    
            except Exception as e:
                error = f"Unexpected error: {str(e)}"
                self.logger.error(error)
                self.failed_requests += 1
                return APIResponse(success=False, error=error)
        
        # Should not reach here, but safety fallback
        return APIResponse(success=False, error="Max retries exceeded")
        
    def _parse_error_response(self, response: requests.Response) -> str:
        """Parse error message from API response."""
        try:
            error_data = response.json()
            if isinstance(error_data, dict):
                # Common error message fields
                for field in ['message', 'error', 'detail']:
                    if field in error_data:
                        return str(error_data[field])
            return f"HTTP {response.status_code}: {response.text[:200]}"
        except:
            return f"HTTP {response.status_code}: {response.text[:200]}"
    
    # ============================================================================
    # CORE API OPERATIONS
    # ============================================================================
    
    def test_connection(self) -> bool:
        """Test API connectivity and authentication."""
        response = self._make_request("GET", "contacts", data={"per_page": 1})
        
        if not response.success:
            self.logger.error(f"API connection test failed: {response.error}")
            return False
            
        self.logger.info("API connection test successful")
        return True
        
    def get_contact_by_id(self, contact_id: str) -> Optional[Dict]:
        """
        Get single contact by ID.
        
        Args:
            contact_id: Givebutter contact ID
            
        Returns:
            Contact data dictionary or None if not found
        """
        response = self._make_request("GET", f"contacts/{contact_id}")
        
        if response.success:
            return response.data
        elif response.status_code == 404:
            return None  # Contact not found
        else:
            self.logger.error(f"Failed to get contact {contact_id}: {response.error}")
            return None
            
    def archive_contact(self, contact_id: str) -> bool:
        """
        Archive (delete) a single contact.
        
        Args:
            contact_id: Givebutter contact ID to archive
            
        Returns:
            True if successfully archived, False otherwise
        """
        response = self._make_request("DELETE", f"contacts/{contact_id}")
        
        if response.success:
            self.logger.debug(f"Successfully archived contact {contact_id}")
            return True
        else:
            self.logger.error(f"Failed to archive contact {contact_id}: {response.error}")
            return False
            
    def create_contact(self, contact_data: Dict) -> Optional[Dict]:
        """
        Create a new contact.
        
        Args:
            contact_data: Contact information dictionary
            
        Returns:
            Created contact data or None if failed
        """
        response = self._make_request("POST", "contacts", data=contact_data)
        
        if response.success:
            self.logger.debug(f"Successfully created contact: {contact_data.get('emails', [{}])[0].get('value', 'unknown')}")
            return response.data
        else:
            self.logger.error(f"Failed to create contact: {response.error}")
            return None
            
    # ============================================================================
    # UTILITY METHODS  
    # ============================================================================
    
    def get_performance_stats(self) -> Dict[str, any]:
        """Get API client performance statistics."""
        total_requests = max(self.requests_made, 1)
        
        return {
            'requests_made': self.requests_made,
            'successful_requests': self.successful_requests,
            'failed_requests': self.failed_requests,
            'success_rate': (self.successful_requests / total_requests) * 100,
            'rate_limit_hits': self.rate_limit_hits,
            'current_delay': self.request_delay
        }
        
    def reset_stats(self) -> None:
        """Reset performance statistics."""
        self.requests_made = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.rate_limit_hits = 0
        
    def adjust_rate_limit(self, new_delay: float) -> None:
        """Adjust request delay for rate limiting."""
        self.request_delay = max(0.001, new_delay)  # Minimum 1ms delay
        self.logger.info(f"Adjusted request delay to {self.request_delay}s")
