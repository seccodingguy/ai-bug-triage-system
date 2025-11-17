#!/usr/bin/env python3
"""
Quick integration test to verify MetadataValue errors are fixed
"""

import sys
import os
import shutil
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from web_ui.models.chroma_datastore import ChromaDataStore
from web_ui.models.json_datastore import (
    ErrorContext, RootCauseAnalysis, DraftIssue,
    IssuePriority, IssueSeverity, IssueStatus
)


def main():
    print("\n" + "="*60)
    print("Testing MetadataValue Fix with Real Data")
    print("="*60 + "\n")
    
    test_db = "test_fix_chroma_data"
    
    try:
        # Clean up any existing test database
        if os.path.exists(test_db):
            shutil.rmtree(test_db)
        
        # Create datastore
        print("1. Creating ChromaDataStore...")
        ds = ChromaDataStore(db_path=test_db)
        print("   ✓ ChromaDataStore initialized\n")
        
        # Create a draft issue with lists (the problematic case)
        print("2. Creating draft issue with list fields...")
        issue = DraftIssue(
            error_hash="test_hash_fix",
            title="Test MetadataValue Fix",
            description="Testing that lists are properly serialized",
            priority=IssuePriority.HIGH,
            severity=IssueSeverity.CRITICAL,
            status=IssueStatus.DRAFT,
            labels=["test", "fix", "metadata"],  # This is a list
            components=["backend", "database"],  # This is a list
            error_context=ErrorContext(
                timestamp=datetime.now().isoformat(),
                log_file="/var/log/test.log",
                line_number=100,
                log_level="ERROR",
                message="Test error for metadata fix",
                stack_trace="Test stack trace",
                preceding_lines=["line1", "line2"],  # This is a list
                following_lines=["line3", "line4"]  # This is a list
            ),
            root_cause_analysis=RootCauseAnalysis(
                likely_cause="Testing metadata serialization",
                confidence_score=0.95,
                suggested_fix="Use serialize_dict_for_chroma",
                affected_components=["chroma", "metadata"],  # This is a list
                similar_issues=["issue1", "issue2"]  # This is a list
            )
        )
        
        issue_id = ds.create_draft_issue(issue)
        print(f"   ✓ Created issue ID: {issue_id}\n")
        
        # Retrieve the issue
        print("3. Retrieving draft issue...")
        retrieved = ds.get_draft_issue(issue_id)
        if retrieved:
            print(f"   ✓ Retrieved: {retrieved.title}")
            print(f"   ✓ Labels: {retrieved.labels}")
            print(f"   ✓ Components: {retrieved.components}\n")
        else:
            print("   ✗ Failed to retrieve issue\n")
            return False
        
        # Update the issue (triggers audit log)
        print("4. Updating issue (creates audit log)...")
        ds.update_draft_issue(issue_id, {"description": "Updated description"}, user="test_user")
        print("   ✓ Issue updated\n")
        
        # Get audit logs
        print("5. Retrieving audit logs...")
        logs = ds.get_audit_logs(issue_id)
        print(f"   ✓ Found {len(logs)} audit log entries")
        for log in logs:
            print(f"      - {log.action} by {log.user}\n")
        
        print("="*60)
        print("✅ ALL OPERATIONS SUCCESSFUL - NO METADATA ERRORS!")
        print("="*60 + "\n")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # Clean up
        if os.path.exists(test_db):
            shutil.rmtree(test_db)
            print("Test database cleaned up\n")


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
