"""
Input Validation Utilities for Bug Triage System
Provides sanitization and validation for user inputs to prevent security vulnerabilities
"""

import re
import html
from typing import Any, Optional, Dict, List
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class InputValidator:
    """Validates and sanitizes user inputs"""
    
    # Regex patterns for validation
    EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    URL_PATTERN = re.compile(r'^https?://[^\s<>"{}|\\^`\[\]]+$')
    ALPHANUMERIC_PATTERN = re.compile(r'^[a-zA-Z0-9_-]+$')
    SAFE_FILENAME_PATTERN = re.compile(r'^[a-zA-Z0-9._-]+$')
    
    # Maximum lengths
    MAX_TEXT_LENGTH = 10000
    MAX_TITLE_LENGTH = 500
    MAX_DESCRIPTION_LENGTH = 50000
    MAX_TAG_LENGTH = 50
    
    @staticmethod
    def sanitize_html(text: str) -> str:
        """Escape HTML special characters to prevent XSS"""
        if not isinstance(text, str):
            return ""
        return html.escape(text, quote=True)
    
    @staticmethod
    def sanitize_sql(text: str) -> str:
        """Basic SQL injection prevention (use parameterized queries instead)"""
        if not isinstance(text, str):
            return ""
        # Remove common SQL injection patterns
        dangerous_patterns = [
            r"('|(\\')|(--)|(\\/\\*)|(\\/\\*.*\\*\\/))",
            r"(;)|(\\|\\|)|(&&)|(OR\\s+\\d+\\s*=\\s*\\d+)",
            r"(UNION|SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|EXECUTE)"
        ]
        cleaned = text
        for pattern in dangerous_patterns:
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
        return cleaned.strip()
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format"""
        if not email or not isinstance(email, str):
            return False
        return bool(InputValidator.EMAIL_PATTERN.match(email))
    
    @staticmethod
    def validate_url(url: str) -> bool:
        """Validate URL format"""
        if not url or not isinstance(url, str):
            return False
        return bool(InputValidator.URL_PATTERN.match(url))
    
    @staticmethod
    def validate_length(text: str, max_length: int) -> bool:
        """Check if text length is within limit"""
        if not isinstance(text, str):
            return False
        return len(text) <= max_length
    
    @staticmethod
    def validate_filename(filename: str) -> bool:
        """Validate filename to prevent path traversal"""
        if not filename or not isinstance(filename, str):
            return False
        
        # Check for path traversal attempts
        if '..' in filename or '/' in filename or '\\\\' in filename:
            return False
        
        # Check against safe pattern
        return bool(InputValidator.SAFE_FILENAME_PATTERN.match(filename))
    
    @staticmethod
    def validate_path(path: str, allowed_base: Optional[str] = None) -> bool:
        """Validate file path to prevent directory traversal"""
        if not path or not isinstance(path, str):
            return False
        
        try:
            path_obj = Path(path).resolve()
            
            # If base path is specified, ensure the path is within it
            if allowed_base:
                base_obj = Path(allowed_base).resolve()
                return path_obj.is_relative_to(base_obj)
            
            return True
        except (ValueError, OSError):
            return False
    
    @staticmethod
    def sanitize_bug_report(bug_report: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize bug report fields"""
        if not isinstance(bug_report, dict):
            raise ValueError("Bug report must be a dictionary")
        
        sanitized = {}
        
        # Sanitize title
        if 'title' in bug_report:
            title = str(bug_report['title'])[:InputValidator.MAX_TITLE_LENGTH]
            sanitized['title'] = InputValidator.sanitize_html(title)
        
        # Sanitize description
        if 'description' in bug_report:
            desc = str(bug_report['description'])[:InputValidator.MAX_DESCRIPTION_LENGTH]
            sanitized['description'] = InputValidator.sanitize_html(desc)
        
        # Sanitize tags
        if 'tags' in bug_report:
            tags = bug_report['tags']
            if isinstance(tags, list):
                sanitized['tags'] = [
                    InputValidator.sanitize_html(str(tag))[:InputValidator.MAX_TAG_LENGTH]
                    for tag in tags[:20]  # Limit to 20 tags
                ]
        
        # Validate and sanitize reporter email
        if 'reporter' in bug_report:
            reporter = bug_report['reporter']
            if InputValidator.validate_email(reporter):
                sanitized['reporter'] = reporter
        
        # Copy other safe fields
        safe_fields = ['severity', 'priority', 'category', 'environment', 'timestamp']
        for field in safe_fields:
            if field in bug_report:
                sanitized[field] = bug_report[field]
        
        return sanitized
    
    @staticmethod
    def validate_severity(severity: str) -> bool:
        """Validate severity value"""
        valid_severities = ['critical', 'high', 'medium', 'low']
        return severity and severity.lower() in valid_severities
    
    @staticmethod
    def validate_priority(priority: str) -> bool:
        """Validate priority value"""
        valid_priorities = ['P0', 'P1', 'P2', 'P3']
        return priority and priority.upper() in valid_priorities
    
    @staticmethod
    def sanitize_search_query(query: str) -> str:
        """Sanitize search query to prevent injection attacks"""
        if not isinstance(query, str):
            return ""
        
        # Limit length
        query = query[:InputValidator.MAX_TEXT_LENGTH]
        
        # Remove potentially dangerous characters
        query = re.sub(r'[<>"\';\\\\]', '', query)
        
        return query.strip()


def validate_request_rate(client_id: str, max_requests: int = 100, window_seconds: int = 60) -> bool:
    """
    Simple rate limiting check (requires Redis or in-memory cache in production)
    This is a placeholder - implement with Redis in production
    """
    # TODO: Implement with Redis INCR and EXPIRE commands
    logger.info(f"Rate limit check for client {client_id}")
    return True


def log_validation_failure(field: str, value: Any, reason: str) -> None:
    """Log validation failures for security monitoring"""
    logger.warning(
        f"Input validation failed - Field: {field}, "
        f"Value length: {len(str(value)) if value else 0}, "
        f"Reason: {reason}"
    )
