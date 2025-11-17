#!/usr/bin/env python3
"""
Test script to verify MetadataValue fixes in ChromaDataStore
"""

import sys
import os
from datetime import datetime

# Add the parent directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from web_ui.models.chroma_datastore import ChromaDataStore, serialize_for_chroma, serialize_dict_for_chroma
from web_ui.models.json_datastore import (
    ErrorContext, RootCauseAnalysis, DraftIssue,
    IssuePriority, IssueSeverity, IssueStatus
)


def test_serialize_for_chroma():
    """Test the serialize_for_chroma function"""
    print("Testing serialize_for_chroma...")
    
    # Test basic types
    assert serialize_for_chroma("test") == "test"
    assert serialize_for_chroma(123) == 123
    assert serialize_for_chroma(45.67) == 45.67
    assert serialize_for_chroma(True) is True
    assert serialize_for_chroma(None) is None
    
    # Test list (should be converted to JSON string)
    test_list = ["item1", "item2"]
    result = serialize_for_chroma(test_list)
    assert isinstance(result, str)
    print(f"  List serialized to: {result}")
    
    # Test dict (should be converted to JSON string)
    test_dict = {"key": "value", "num": 42}
    result = serialize_for_chroma(test_dict)
    assert isinstance(result, str)
    print(f"  Dict serialized to: {result}")
    
    # Test enum
    priority = IssuePriority.HIGH
    result = serialize_for_chroma(priority)
    assert result == "High"
    print(f"  Enum serialized to: {result}")
    
    print("✓ serialize_for_chroma tests passed\n")


def test_serialize_dict_for_chroma():
    """Test the serialize_dict_for_chroma function"""
    print("Testing serialize_dict_for_chroma...")
    
    test_data = {
        "string_field": "test",
        "int_field": 42,
        "float_field": 3.14,
        "bool_field": True,
        "none_field": None,
        "list_field": ["a", "b", "c"],
        "dict_field": {"nested": "value"},
        "enum_field": IssueSeverity.CRITICAL
    }
    
    result = serialize_dict_for_chroma(test_data)
    
    # Check that None fields are removed
    assert "none_field" not in result
    
    # Check that basic types are preserved
    assert result["string_field"] == "test"
    assert result["int_field"] == 42
    assert result["float_field"] == 3.14
    assert result["bool_field"] is True
    
    # Check that list is converted to JSON string
    assert isinstance(result["list_field"], str)
    
    # Check that dict is converted to JSON string
    assert isinstance(result["dict_field"], str)
    
    # Check that enum is converted to string value
    assert result["enum_field"] == "Critical"
    
    print(f"  Result: {result}")
    print("✓ serialize_dict_for_chroma tests passed\n")


def test_draft_issue_creation():
    """Test creating a draft issue with the fixed serialization"""
    print("Testing draft issue creation...")
    
    # Create test data
    error_context = ErrorContext(
        timestamp=datetime.now().isoformat(),
        log_file="/var/log/app.log",
        line_number=42,
        log_level="ERROR",
        message="Test error message",
        stack_trace="Test stack trace",
        preceding_lines=["log1", "log2"],  # This is a list that was causing issues
        following_lines=["log3", "log4"]  # This is a list that was causing issues
    )
    
    rca = RootCauseAnalysis(
        likely_cause="Test cause",
        confidence_score=0.85,
        suggested_fix="Test fix",
        affected_components=["component1", "component2"],  # List
        similar_issues=["issue1", "issue2"]  # List
    )
    
    draft_issue = DraftIssue(
        error_hash="test_hash_123",
        title="Test Issue",
        description="Test description",
        priority=IssuePriority.HIGH,
        severity=IssueSeverity.CRITICAL,
        status=IssueStatus.DRAFT,
        labels=["bug", "urgent"],  # List
        components=["backend", "api"],  # List
        error_context=error_context,
        root_cause_analysis=rca,
        occurrence_count=5
    )
    
    try:
        # Initialize ChromaDataStore with a test directory
        test_db_path = "test_chroma_data"
        datastore = ChromaDataStore(db_path=test_db_path)
        
        # Try to create the draft issue
        issue_id = datastore.create_draft_issue(draft_issue)
        
        if issue_id:
            print(f"  ✓ Successfully created draft issue with ID: {issue_id}")
            
            # Try to retrieve it
            retrieved = datastore.get_draft_issue(issue_id)
            if retrieved:
                print(f"  ✓ Successfully retrieved draft issue: {retrieved.title}")
            else:
                print("  ✗ Failed to retrieve draft issue")
                return False
            
            # Clean up
            import shutil
            if os.path.exists(test_db_path):
                shutil.rmtree(test_db_path)
            
            return True
        else:
            print("  ✗ Failed to create draft issue")
            return False
            
    except Exception as e:
        print(f"  ✗ Error during draft issue creation: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("MetadataValue Fix Verification Tests")
    print("=" * 60 + "\n")
    
    try:
        test_serialize_for_chroma()
        test_serialize_dict_for_chroma()
        
        success = test_draft_issue_creation()
        
        print("\n" + "=" * 60)
        if success:
            print("✓ ALL TESTS PASSED")
            print("=" * 60)
            return 0
        else:
            print("✗ SOME TESTS FAILED")
            print("=" * 60)
            return 1
            
    except Exception as e:
        print(f"\n✗ TEST SUITE FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
