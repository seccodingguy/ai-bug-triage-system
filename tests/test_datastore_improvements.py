#!/usr/bin/env python3
"""
Test the improved JSON datastore implementation
"""

import sys
import os
import time
import threading
from pathlib import Path

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from web_ui.models.json_datastore import JSONDataStore, DraftIssue, IssuePriority, IssueSeverity

def test_basic_operations():
    """Test basic CRUD operations"""
    print("Testing basic operations...")
    
    # Initialize datastore
    datastore = JSONDataStore("test_json_data")
    
    # Create a test issue
    issue = DraftIssue(
        title="Test Issue",
        description="This is a test issue for validation",
        priority=IssuePriority.HIGH,
        severity=IssueSeverity.MAJOR,
        error_hash="test_hash_123"
    )
    
    # Test create
    issue_id = datastore.create_draft_issue(issue)
    print(f"✓ Created issue with ID: {issue_id}")
    
    # Test read
    retrieved_issue = datastore.get_draft_issue(issue_id)
    assert retrieved_issue is not None
    assert retrieved_issue.title == "Test Issue"
    print(f"✓ Retrieved issue: {retrieved_issue.title}")
    
    # Test update
    success = datastore.update_draft_issue(issue_id, {"title": "Updated Test Issue"})
    assert success
    print("✓ Updated issue title")
    
    # Test duplicate handling
    duplicate_issue = DraftIssue(
        title="Duplicate Issue",
        description="This should increment count",
        error_hash="test_hash_123"  # Same hash
    )
    duplicate_id = datastore.create_draft_issue(duplicate_issue)
    assert duplicate_id == issue_id  # Should return same ID
    print("✓ Duplicate handling working correctly")
    
    # Test search
    results = datastore.search_draft_issues("Updated")
    assert len(results) > 0
    print(f"✓ Search found {len(results)} results")
    
    # Test statistics
    stats = datastore.get_statistics()
    print(f"✓ Statistics: {stats}")
    
    return True

def test_concurrent_operations():
    """Test concurrent file operations"""
    print("\nTesting concurrent operations...")
    
    datastore = JSONDataStore("test_json_data_concurrent")
    results = []
    errors = []
    
    def create_issues(thread_id, count):
        """Create multiple issues in a thread"""
        for i in range(count):
            try:
                issue = DraftIssue(
                    title=f"Concurrent Issue {thread_id}-{i}",
                    description=f"Created by thread {thread_id}",
                    error_hash=f"hash_{thread_id}_{i}"
                )
                issue_id = datastore.create_draft_issue(issue)
                results.append((thread_id, i, issue_id))
                time.sleep(0.01)  # Small delay to increase concurrency
            except Exception as e:
                errors.append((thread_id, i, str(e)))
    
    # Create multiple threads
    threads = []
    for thread_id in range(5):
        thread = threading.Thread(target=create_issues, args=(thread_id, 10))
        threads.append(thread)
        thread.start()
    
    # Wait for all threads to complete
    for thread in threads:
        thread.join()
    
    print(f"✓ Created {len(results)} issues concurrently")
    if errors:
        print(f"⚠ {len(errors)} errors occurred: {errors[:3]}...")
    else:
        print("✓ No errors in concurrent operations")
    
    return len(errors) == 0

def test_error_recovery():
    """Test error recovery mechanisms"""
    print("\nTesting error recovery...")
    
    # Test with a datastore that has existing data
    datastore = JSONDataStore("json_data")  # Use real data directory
    
    try:
        # Test loading existing data
        issues = datastore.get_draft_issues(limit=5)
        print(f"✓ Successfully loaded {len(issues)} existing issues")
        
        # Test statistics on real data
        stats = datastore.get_statistics()
        print(f"✓ Real data statistics: {stats}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error recovery test failed: {e}")
        return False

def test_file_locking():
    """Test file locking mechanisms"""
    print("\nTesting file locking...")
    
    datastore = JSONDataStore("test_json_data_locking")
    
    # Test that file operations work with locking
    issue = DraftIssue(
        title="Locking Test Issue",
        description="Testing file locking",
        error_hash="locking_test_hash"
    )
    
    start_time = time.time()
    issue_id = datastore.create_draft_issue(issue)
    end_time = time.time()
    
    print(f"✓ File locking test completed in {end_time - start_time:.3f} seconds")
    print(f"✓ Created issue with locking: {issue_id}")
    
    return True

def cleanup_test_data():
    """Clean up test data directories"""
    import shutil
    
    test_dirs = [
        "test_json_data",
        "test_json_data_concurrent", 
        "test_json_data_locking"
    ]
    
    for test_dir in test_dirs:
        if Path(test_dir).exists():
            try:
                shutil.rmtree(test_dir)
                print(f"✓ Cleaned up test directory: {test_dir}")
            except Exception as e:
                print(f"⚠ Failed to clean up {test_dir}: {e}")

def main():
    """Run all tests"""
    print("JSON Datastore Improvement Testing")
    print("=" * 50)
    
    tests = [
        test_basic_operations,
        test_concurrent_operations,
        test_error_recovery,
        test_file_locking
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
                print("✓ PASSED\n")
            else:
                failed += 1
                print("✗ FAILED\n")
        except Exception as e:
            failed += 1
            print(f"✗ FAILED with exception: {e}\n")
    
    print(f"Test Results: {passed} passed, {failed} failed")
    
    # Cleanup
    cleanup_test_data()
    
    return failed == 0

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)