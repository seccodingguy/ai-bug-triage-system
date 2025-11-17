#!/usr/bin/env python3
"""
Test script to verify audit log query fix in ChromaDataStore
"""

import sys
import os
import tempfile
import shutil

# Add the parent directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from web_ui.models.chroma_datastore import ChromaDataStore
from web_ui.models.json_datastore import (
    DraftIssue, IssuePriority, IssueSeverity, IssueStatus
)


def test_audit_log_query():
    """Test that audit log queries work with the fixed where clause"""
    print("Testing audit log query fix...")
    
    # Create temporary directory for test
    test_dir = tempfile.mkdtemp(prefix="audit_test_")
    
    try:
        # Initialize ChromaDataStore
        db = ChromaDataStore(db_path=test_dir)
        print("✓ ChromaDataStore initialized")
        
        # Create a test issue
        issue = DraftIssue(
            title="Test Issue for Audit Logs",
            description="Testing audit log query fixes",
            priority=IssuePriority.HIGH,
            severity=IssueSeverity.MAJOR,
            status=IssueStatus.DRAFT,
            error_hash="test_audit_hash"
        )
        
        issue_id = db.create_draft_issue(issue)
        print(f"✓ Created test issue with ID: {issue_id}")
        
        # Update the issue to create audit log entries
        updates = {'status': IssueStatus.APPROVED}
        success = db.update_draft_issue(issue_id, updates, user="test_user")
        print(f"✓ Updated issue status (created audit log): {success}")
        
        # Try to get audit logs - this should not raise an error
        audit_logs = db.get_audit_logs(issue_id)
        print(f"✓ Retrieved audit logs: {len(audit_logs)} entries")
        
        if audit_logs:
            for log in audit_logs:
                print(f"  - Action: {log.action}, User: {log.user}")
        
        # Test get_draft_issues with multiple filters
        print("\nTesting get_draft_issues with filters...")
        issues = db.get_draft_issues(status=IssueStatus.APPROVED, priority=IssuePriority.HIGH)
        print(f"✓ Retrieved {len(issues)} issues with status=APPROVED and priority=HIGH")
        
        print("\n✅ All tests passed!")
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # Clean up
        if os.path.exists(test_dir):
            shutil.rmtree(test_dir)
            print(f"\n✓ Cleaned up test directory: {test_dir}")


if __name__ == "__main__":
    success = test_audit_log_query()
    sys.exit(0 if success else 1)
