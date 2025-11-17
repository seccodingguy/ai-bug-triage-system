"""
Database Models for Log Monitoring and Draft Issues
Now uses Chroma vector database for enhanced semantic search capabilities
Falls back to JSON datastore if Chroma is not available
"""

try:
    # Try to import Chroma datastore first
    from .chroma_datastore import (
        serialize_for_json,
        IssuePriority,
        IssueSeverity, 
        IssueStatus,
        ErrorContext,
        RootCauseAnalysis,
        DraftIssue,
        AuditLog,
        ChromaDataStore as DraftIssueDatabase
    )
    CHROMA_AVAILABLE = True
except ImportError as e:
    # Fallback to JSON datastore
    from .json_datastore import (
        serialize_for_json,
        IssuePriority,
        IssueSeverity, 
        IssueStatus,
        ErrorContext,
        RootCauseAnalysis,
        DraftIssue,
        AuditLog,
        JSONDataStore as DraftIssueDatabase
    )
    CHROMA_AVAILABLE = False

# Re-export for backward compatibility
__all__ = [
    'serialize_for_json',
    'IssuePriority',
    'IssueSeverity',
    'IssueStatus', 
    'ErrorContext',
    'RootCauseAnalysis',
    'DraftIssue',
    'AuditLog',
    'DraftIssueDatabase',
    'CHROMA_AVAILABLE'
]