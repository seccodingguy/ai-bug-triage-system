#!/usr/bin/env python3
"""
Test Web UI Database Integration
Validates that the Web UI can properly access the Chroma database
"""

import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'web_ui'))

def test_web_ui_database():
    """Test Web UI database integration"""
    
    print("🔍 Testing Web UI Database Integration...")
    
    try:
        # Test importing the database models
        print("1. Testing database model imports...")
        from models.database import DraftIssueDatabase, CHROMA_AVAILABLE
        print(f"   ✅ CHROMA_AVAILABLE: {CHROMA_AVAILABLE}")
        
        # Test database initialization
        print("2. Testing database initialization...")
        if CHROMA_AVAILABLE:
            database = DraftIssueDatabase()  # ChromaDataStore
            print("   ✅ ChromaDataStore initialized successfully")
        else:
            database = DraftIssueDatabase("json_data")  # JSONDataStore
            print("   ✅ JSONDataStore initialized successfully")
        
        # Test basic operations
        print("3. Testing basic database operations...")
        issues = database.get_draft_issues(limit=10)
        print(f"   ✅ Retrieved {len(issues)} issues")
        
        if issues:
            first_issue = issues[0]
            print(f"   ✅ First issue: {first_issue.title[:50]}...")
            
            # Test getting a specific issue
            retrieved = database.get_draft_issue(first_issue.id)
            if retrieved:
                print(f"   ✅ Retrieved specific issue by ID: {retrieved.id}")
            else:
                print("   ⚠️  Could not retrieve issue by ID")
        
        # Test search functionality
        print("4. Testing search functionality...")
        if CHROMA_AVAILABLE:
            search_results = database.search_draft_issues("error", limit=5)
            if isinstance(search_results[0], tuple) if search_results else False:
                print(f"   ✅ Chroma search returned {len(search_results)} results with scores")
                # Extract just the issues for compatibility
                search_issues = [issue for issue, score in search_results]
                print(f"   ✅ Extracted {len(search_issues)} issues from search results")
            else:
                print(f"   ✅ Search returned {len(search_results)} issues")
        else:
            search_results = database.search_draft_issues("error", limit=5)
            print(f"   ✅ JSON search returned {len(search_results)} results")
        
        # Test statistics
        print("5. Testing statistics...")
        try:
            stats = database.get_statistics()
            print(f"   ✅ Statistics retrieved: {len(stats)} metrics")
        except Exception as e:
            print(f"   ⚠️  Statistics not available: {e}")
        
        print("\n🎉 Web UI Database Integration Test PASSED!")
        return True
        
    except Exception as e:
        print(f"\n❌ Web UI Database Integration Test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_draft_issues_page_logic():
    """Test the Draft Issues page logic specifically"""
    
    print("\n🔍 Testing Draft Issues Page Logic...")
    
    try:
        # Simulate the Draft Issues page initialization
        from models.database import DraftIssueDatabase, CHROMA_AVAILABLE
        
        # Test proper database initialization
        if CHROMA_AVAILABLE:
            database = DraftIssueDatabase()  # ChromaDataStore
        else:
            database = DraftIssueDatabase("json_data")  # JSONDataStore
        
        print("   ✅ Database initialized properly")
        
        # Test the search compatibility logic
        search_query = "connection error"
        search_results = database.search_draft_issues(search_query)
        
        # Handle different return types
        if search_results and isinstance(search_results[0], tuple):
            # ChromaDataStore returns List[Tuple[DraftIssue, float]]
            issues = [issue for issue, score in search_results]
            print(f"   ✅ Chroma search compatibility: extracted {len(issues)} issues from tuples")
        else:
            # JSONDataStore returns List[DraftIssue]
            issues = search_results
            print(f"   ✅ JSON search compatibility: got {len(issues)} issues directly")
        
        print("   ✅ Search compatibility logic working")
        
        print("\n🎉 Draft Issues Page Logic Test PASSED!")
        return True
        
    except Exception as e:
        print(f"\n❌ Draft Issues Page Logic Test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    
    print("=" * 70)
    print("🧪 WEB UI DATABASE INTEGRATION TESTS")
    print("=" * 70)
    
    test1_passed = test_web_ui_database()
    test2_passed = test_draft_issues_page_logic()
    
    print("\n" + "=" * 70)
    if test1_passed and test2_passed:
        print("✅ ALL TESTS PASSED - Web UI should work with Chroma DB!")
    else:
        print("❌ SOME TESTS FAILED - Issues need to be resolved")
        return 1
    print("=" * 70)
    
    return 0

if __name__ == "__main__":
    exit(main())