#!/usr/bin/env python3
"""
Test Chroma DB Integration
Comprehensive test suite for the new Chroma-based log monitoring system
"""

import os
import sys
import asyncio
import logging
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
import time

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from web_ui.models.chroma_datastore import ChromaDataStore, DraftIssue, ErrorContext, RootCauseAnalysis
from web_ui.models.chroma_datastore import IssuePriority, IssueSeverity, IssueStatus
from web_ui.services.chroma_log_monitor_service import ChromaLogMonitorService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ChromaDBTestSuite:
    """Test suite for Chroma DB integration"""
    
    def __init__(self):
        self.test_dir = None
        self.chroma_store = None
        self.test_results = []
        
    def setup_test_environment(self):
        """Set up temporary test environment"""
        self.test_dir = tempfile.mkdtemp(prefix="chroma_test_")
        logger.info(f"Created test directory: {self.test_dir}")
        
        # Initialize Chroma store in test directory
        self.chroma_store = ChromaDataStore(os.path.join(self.test_dir, "chroma_data"))
        
        return True
    
    def teardown_test_environment(self):
        """Clean up test environment"""
        if self.test_dir and os.path.exists(self.test_dir):
            try:
                shutil.rmtree(self.test_dir)
                logger.info(f"Cleaned up test directory: {self.test_dir}")
            except Exception as e:
                logger.warning(f"Failed to clean up test directory: {e}")
    
    def run_test(self, test_name: str, test_func):
        """Run a single test and record results"""
        logger.info(f"Running test: {test_name}")
        start_time = time.time()
        
        try:
            result = test_func()
            duration = time.time() - start_time
            
            if result:
                self.test_results.append({"name": test_name, "status": "PASSED", "duration": duration, "error": None})
                logger.info(f"✅ {test_name} - PASSED ({duration:.3f}s)")
            else:
                self.test_results.append({"name": test_name, "status": "FAILED", "duration": duration, "error": "Test returned False"})
                logger.error(f"❌ {test_name} - FAILED ({duration:.3f}s)")
            
            return result
            
        except Exception as e:
            duration = time.time() - start_time
            self.test_results.append({"name": test_name, "status": "ERROR", "duration": duration, "error": str(e)})
            logger.error(f"💥 {test_name} - ERROR ({duration:.3f}s): {e}")
            return False
    
    def test_basic_operations(self):
        """Test basic CRUD operations"""
        try:
            # Create test issue
            error_context = ErrorContext(
                timestamp=datetime.now().isoformat(),
                log_file="/test/app.log",
                line_number=123,
                log_level="ERROR",
                message="Database connection failed"
            )
            
            rca = RootCauseAnalysis(
                likely_cause="Database service unavailable",
                confidence_score=0.8,
                suggested_fix="Check database service status",
                affected_components=["database", "api"],
                similar_issues=[]
            )
            
            issue = DraftIssue(
                error_hash="test_hash_123",
                title="Test Database Error",
                description="Test issue for database connection failure",
                priority=IssuePriority.HIGH,
                severity=IssueSeverity.MAJOR,
                error_context=error_context,
                root_cause_analysis=rca
            )
            
            # Test create
            issue_id = self.chroma_store.create_draft_issue(issue)
            if not issue_id:
                return False
            
            # Test read
            retrieved_issue = self.chroma_store.get_draft_issue(issue_id)
            if not retrieved_issue or retrieved_issue.title != issue.title:
                return False
            
            # Test update
            updates = {"status": IssueStatus.REVIEWED.value}
            if not self.chroma_store.update_draft_issue(issue_id, updates):
                return False
            
            # Verify update
            updated_issue = self.chroma_store.get_draft_issue(issue_id)
            if updated_issue.status != IssueStatus.REVIEWED:
                return False
            
            # Test delete
            if not self.chroma_store.delete_draft_issue(issue_id):
                return False
            
            # Verify deletion
            deleted_issue = self.chroma_store.get_draft_issue(issue_id)
            if deleted_issue is not None:
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Basic operations test failed: {e}")
            return False
    
    def test_semantic_search(self):
        """Test semantic search functionality"""
        try:
            # Create test issues with different error types
            test_issues = [
                {
                    "title": "Database Connection Timeout",
                    "description": "Connection to MySQL database timed out after 30 seconds",
                    "error_message": "Connection timeout to database server",
                    "hash": "db_timeout_001"
                },
                {
                    "title": "API Rate Limit Exceeded",
                    "description": "Too many requests to external API service",
                    "error_message": "Rate limit exceeded for API endpoint",
                    "hash": "api_ratelimit_001"
                },
                {
                    "title": "Database Connection Refused",
                    "description": "Database server refused connection attempt",
                    "error_message": "Connection refused by database server",
                    "hash": "db_refused_001"
                }
            ]
            
            # Create issues
            created_ids = []
            for issue_data in test_issues:
                error_context = ErrorContext(
                    timestamp=datetime.now().isoformat(),
                    log_file="/test/app.log",
                    line_number=100,
                    log_level="ERROR",
                    message=issue_data["error_message"]
                )
                
                issue = DraftIssue(
                    error_hash=issue_data["hash"],
                    title=issue_data["title"],
                    description=issue_data["description"],
                    error_context=error_context
                )
                
                issue_id = self.chroma_store.create_draft_issue(issue)
                created_ids.append(issue_id)
            
            # Test semantic search for database-related issues
            search_results = self.chroma_store.search_draft_issues("database connection problem", limit=5)
            
            # Should find database-related issues with high similarity
            if len(search_results) < 2:
                logger.error(f"Expected at least 2 database-related results, got {len(search_results)}")
                return False
            
            # Check that database issues are ranked higher
            for issue, similarity_score in search_results[:2]:
                if "database" not in issue.title.lower():
                    logger.error(f"Expected database-related issue, got: {issue.title}")
                    return False
                
                if similarity_score < 0.3:  # Minimum similarity threshold
                    logger.error(f"Similarity score too low: {similarity_score}")
                    return False
            
            logger.info(f"Semantic search returned {len(search_results)} results")
            for issue, score in search_results[:3]:
                logger.info(f"  - {issue.title} (similarity: {score:.3f})")
            
            return True
            
        except Exception as e:
            logger.error(f"Semantic search test failed: {e}")
            return False
    
    def test_similarity_detection(self):
        """Test error similarity detection"""
        try:
            # Create original error
            original_error = ErrorContext(
                timestamp=datetime.now().isoformat(),
                log_file="/test/app.log",
                line_number=200,
                log_level="ERROR",
                message="Failed to connect to PostgreSQL database on localhost:5432"
            )
            
            original_issue = DraftIssue(
                error_hash="original_db_error",
                title="PostgreSQL Connection Error", 
                description="Database connection failure",
                error_context=original_error
            )
            
            original_id = self.chroma_store.create_draft_issue(original_issue)
            
            # Test finding similar errors
            similar_error = ErrorContext(
                timestamp=datetime.now().isoformat(),
                log_file="/test/app.log",
                line_number=201,
                log_level="ERROR",
                message="Cannot connect to PostgreSQL server on localhost port 5432"
            )
            
            # Find similar errors
            similar_errors = self.chroma_store.find_similar_errors(similar_error, limit=5)
            
            if not similar_errors:
                logger.error("No similar errors found")
                return False
            
            # Check that the original error is found with high similarity
            found_original = False
            for issue_id, similarity_score in similar_errors:
                if issue_id == original_id and similarity_score > 0.7:
                    found_original = True
                    logger.info(f"Found similar error with score: {similarity_score:.3f}")
                    break
            
            if not found_original:
                logger.error("Original error not found as similar with high score")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Similarity detection test failed: {e}")
            return False
    
    def test_root_cause_suggestions(self):
        """Test root cause analysis suggestions"""
        try:
            # Create issue with detailed RCA
            rca = RootCauseAnalysis(
                likely_cause="Network connectivity issue between application and database",
                confidence_score=0.9,
                suggested_fix="Check network configuration and firewall rules",
                affected_components=["database", "network"],
                similar_issues=[]
            )
            
            issue = DraftIssue(
                error_hash="network_issue_001",
                title="Network Database Error",
                description="Database connection failed due to network issues",
                root_cause_analysis=rca
            )
            
            self.chroma_store.create_draft_issue(issue)
            
            # Test getting RCA suggestions for similar error
            suggestions = self.chroma_store.get_root_cause_suggestions(
                "Database connection timeout network problem", 
                limit=3
            )
            
            if not suggestions:
                logger.error("No RCA suggestions found")
                return False
            
            # Check that we get relevant suggestions
            found_relevant = False
            for rca_suggestion, similarity_score in suggestions:
                if similarity_score > 0.5 and "network" in rca_suggestion.likely_cause.lower():
                    found_relevant = True
                    logger.info(f"Found relevant RCA suggestion: {rca_suggestion.likely_cause} (score: {similarity_score:.3f})")
                    break
            
            if not found_relevant:
                logger.error("No relevant RCA suggestions found")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"RCA suggestions test failed: {e}")
            return False
    
    def test_statistics(self):
        """Test statistics functionality"""
        try:
            # Create test issues with different statuses
            for i in range(5):
                issue = DraftIssue(
                    error_hash=f"stats_test_{i}",
                    title=f"Test Issue {i}",
                    description=f"Test issue {i} for statistics",
                    status=IssueStatus.DRAFT if i < 3 else IssueStatus.REVIEWED
                )
                self.chroma_store.create_draft_issue(issue)
            
            # Get statistics
            stats = self.chroma_store.get_statistics()
            
            # Verify statistics
            if stats.get("total_issues", 0) < 5:
                logger.error(f"Expected at least 5 issues, got {stats.get('total_issues', 0)}")
                return False
            
            if "by_status" not in stats:
                logger.error("Missing 'by_status' in statistics")
                return False
            
            logger.info(f"Statistics: {stats}")
            return True
            
        except Exception as e:
            logger.error(f"Statistics test failed: {e}")
            return False
    
    async def test_log_monitor_service(self):
        """Test the enhanced log monitor service"""
        try:
            # Create test log directory
            test_log_dir = os.path.join(self.test_dir, "test_logs")
            os.makedirs(test_log_dir, exist_ok=True)
            
            # Initialize log monitor with test directory
            log_monitor = ChromaLogMonitorService(chroma_db_path=os.path.join(self.test_dir, "monitor_chroma"))
            log_monitor.config.log_directories = [test_log_dir]
            log_monitor.config.log_patterns = ["*.log"]
            
            # Create test log file
            test_log_file = os.path.join(test_log_dir, "test.log")
            with open(test_log_file, 'w') as f:
                f.write("2025-01-01 10:00:00 INFO Application started\\n")
                f.write("2025-01-01 10:00:01 ERROR Database connection failed: timeout\\n")
                f.write("2025-01-01 10:00:02 ERROR API request failed: rate limit exceeded\\n")
            
            # Test log parsing
            with open(test_log_file, 'r') as f:
                content = f.read()
            
            # Process log content manually (simulating file monitoring)
            await log_monitor._process_log_content(test_log_file, content)
            
            # Check if issues were created
            stats = log_monitor.datastore.get_statistics()
            if stats.get("total_issues", 0) < 2:
                logger.error(f"Expected at least 2 issues from test logs, got {stats.get('total_issues', 0)}")
                return False
            
            # Test service status
            status = log_monitor.get_service_status()
            if not status.get("vector_search_enabled"):
                logger.error("Vector search not enabled in service status")
                return False
            
            logger.info(f"Log monitor created {stats.get('total_issues', 0)} issues from test logs")
            return True
            
        except Exception as e:
            logger.error(f"Log monitor service test failed: {e}")
            return False
    
    def run_all_tests(self):
        """Run all tests and report results"""
        logger.info("Starting Chroma DB Integration Test Suite")
        logger.info("=" * 50)
        
        try:
            # Setup test environment
            if not self.setup_test_environment():
                logger.error("Failed to setup test environment")
                return False
            
            # Run tests
            tests = [
                ("Basic CRUD Operations", self.test_basic_operations),
                ("Semantic Search", self.test_semantic_search),
                ("Similarity Detection", self.test_similarity_detection),
                ("Root Cause Suggestions", self.test_root_cause_suggestions),
                ("Statistics", self.test_statistics),
            ]
            
            for test_name, test_func in tests:
                self.run_test(test_name, test_func)
            
            # Run async test
            self.run_test("Log Monitor Service", lambda: asyncio.run(self.test_log_monitor_service()))
            
            # Report results
            self.report_results()
            
            return all(result["status"] == "PASSED" for result in self.test_results)
            
        finally:
            self.teardown_test_environment()
    
    def report_results(self):
        """Report test results"""
        logger.info("=" * 50)
        logger.info("TEST RESULTS")
        logger.info("=" * 50)
        
        passed = sum(1 for r in self.test_results if r["status"] == "PASSED")
        failed = sum(1 for r in self.test_results if r["status"] != "PASSED")
        total_duration = sum(r["duration"] for r in self.test_results)
        
        for result in self.test_results:
            status_icon = "✅" if result["status"] == "PASSED" else "❌"
            logger.info(f"{status_icon} {result['name']}: {result['status']} ({result['duration']:.3f}s)")
            if result["error"]:
                logger.info(f"   Error: {result['error']}")
        
        logger.info("=" * 50)
        logger.info(f"SUMMARY: {passed} passed, {failed} failed ({total_duration:.3f}s total)")
        
        if failed == 0:
            logger.info("🎉 ALL TESTS PASSED - Chroma DB integration is working correctly!")
        else:
            logger.error(f"⚠️ {failed} TESTS FAILED - Check logs for details")


def main():
    """Main test function"""
    try:
        test_suite = ChromaDBTestSuite()
        success = test_suite.run_all_tests()
        return success
    except Exception as e:
        logger.error(f"Test suite failed: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)