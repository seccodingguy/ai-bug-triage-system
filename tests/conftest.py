"""
Comprehensive test configuration and utilities for the bug triage system
"""
import os
import sys
import asyncio
import json
import time
import logging
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager
from unittest.mock import Mock, AsyncMock, patch

# Configure test logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TestEnvironment:
    """Manages test environment setup and teardown"""
    
    def __init__(self):
        self.redis_mock = None
        self.ollama_mock = None
        self.chromadb_mock = None
        self.test_data_dir = "/tmp/bug_triage_tests"
        
    async def setup(self):
        """Set up test environment"""
        logger.info("Setting up test environment...")
        
        # Create test data directory
        os.makedirs(self.test_data_dir, exist_ok=True)
        
        # Set test environment variables
        os.environ['REDIS_URL'] = 'redis://localhost:6379/15'  # Test database
        os.environ['OLLAMA_HOST'] = 'http://localhost:11434'
        os.environ['CHROMADB_PATH'] = f"{self.test_data_dir}/chromadb"
        os.environ['TEST_MODE'] = 'true'
        
        # Initialize mocks
        self.setup_mocks()
        
        logger.info("Test environment setup complete")
    
    def setup_mocks(self):
        """Set up mock objects for external services"""
        # Redis mock
        self.redis_mock = Mock()
        self.redis_mock.ping.return_value = True
        self.redis_mock.xadd.return_value = b'test-id-123'
        self.redis_mock.xread.return_value = {}
        
        # Ollama mock
        self.ollama_mock = AsyncMock()
        self.ollama_mock.chat.return_value = {
            'message': {'content': '{"result": "test_response"}'}
        }
        
        # ChromaDB mock
        self.chromadb_mock = Mock()
        self.chromadb_mock.get_or_create_collection.return_value = Mock()
    
    async def teardown(self):
        """Clean up test environment"""
        logger.info("Tearing down test environment...")
        
        # Clean up test data
        import shutil
        if os.path.exists(self.test_data_dir):
            shutil.rmtree(self.test_data_dir)
        
        # Clear environment variables
        test_vars = ['REDIS_URL', 'OLLAMA_HOST', 'CHROMADB_PATH', 'TEST_MODE']
        for var in test_vars:
            os.environ.pop(var, None)
        
        logger.info("Test environment teardown complete")


class MockDataGenerator:
    """Generates mock data for testing"""
    
    @staticmethod
    def bug_report(severity='medium', category='general') -> Dict[str, Any]:
        """Generate mock bug report"""
        return {
            'id': f'BUG-{int(time.time())}',
            'title': f'Test bug report - {severity}',
            'description': f'This is a {severity} severity bug in {category} category',
            'reporter': 'test@example.com',
            'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ'),
            'severity': severity,
            'category': category,
            'tags': [severity, category, 'test']
        }
    
    @staticmethod
    def processed_data() -> Dict[str, Any]:
        """Generate mock processed data"""
        return {
            'title': 'Database connection timeout',
            'description': 'Connection to database fails after 30 seconds',
            'category': 'database',
            'priority': 'high',
            'tags': ['database', 'timeout', 'connection']
        }
    
    @staticmethod
    def extracted_features() -> Dict[str, Any]:
        """Generate mock extracted features"""
        return {
            'technical_features': ['database', 'timeout', 'connection'],
            'complexity_score': 0.7,
            'component_affected': 'database',
            'error_patterns': ['timeout', 'connection_error'],
            'dependencies': ['mysql', 'redis']
        }
    
    @staticmethod
    def severity_prediction() -> Dict[str, Any]:
        """Generate mock severity prediction"""
        return {
            'severity': 'high',
            'confidence': 0.85,
            'reasoning': 'Database timeout affects core functionality',
            'sla_priority': 'P1',
            'estimated_resolution_time': '4 hours'
        }
    
    @staticmethod
    def engineer_assignment() -> Dict[str, Any]:
        """Generate mock engineer assignment"""
        return {
            'assigned_engineer': 'database_team@company.com',
            'engineer_type': 'database_specialist',
            'match_confidence': 0.92,
            'escalation_path': ['db_lead@company.com'],
            'estimated_resolution_time': '2 hours'
        }
    
    @staticmethod
    def feedback_data() -> Dict[str, Any]:
        """Generate mock feedback data"""
        return {
            'feedback_summary': 'Bug resolved successfully',
            'satisfaction_score': 0.9,
            'resolution_time': '1.5 hours',
            'learning_points': ['Good assignment match'],
            'improvement_suggestions': []
        }


class TestMetrics:
    """Collects and reports test metrics"""
    
    def __init__(self):
        self.metrics = {
            'tests_run': 0,
            'tests_passed': 0,
            'tests_failed': 0,
            'start_time': None,
            'end_time': None,
            'coverage': {},
            'performance': {}
        }
    
    def start_timer(self):
        """Start test timing"""
        self.metrics['start_time'] = time.time()
    
    def end_timer(self):
        """End test timing"""
        self.metrics['end_time'] = time.time()
    
    def record_test(self, test_name: str, passed: bool, duration: float):
        """Record test result"""
        self.metrics['tests_run'] += 1
        if passed:
            self.metrics['tests_passed'] += 1
        else:
            self.metrics['tests_failed'] += 1
        
        self.metrics['performance'][test_name] = duration
    
    def get_summary(self) -> Dict[str, Any]:
        """Get test summary"""
        total_time = 0
        if self.metrics['start_time'] and self.metrics['end_time']:
            total_time = self.metrics['end_time'] - self.metrics['start_time']
        
        return {
            'total_tests': self.metrics['tests_run'],
            'passed': self.metrics['tests_passed'],
            'failed': self.metrics['tests_failed'],
            'success_rate': (
                self.metrics['tests_passed'] / self.metrics['tests_run'] 
                if self.metrics['tests_run'] > 0 else 0
            ),
            'total_time': total_time,
            'average_test_time': (
                sum(self.metrics['performance'].values()) / len(self.metrics['performance'])
                if self.metrics['performance'] else 0
            )
        }


@asynccontextmanager
async def test_environment():
    """Context manager for test environment"""
    env = TestEnvironment()
    try:
        await env.setup()
        yield env
    finally:
        await env.teardown()


class AsyncTestCase:
    """Base class for async test cases"""
    
    def __init__(self):
        self.mock_data = MockDataGenerator()
        self.metrics = TestMetrics()
    
    async def setup_method(self):
        """Setup for each test method"""
        pass
    
    async def teardown_method(self):
        """Teardown for each test method"""
        pass
    
    def assert_valid_response(self, response: Dict[str, Any], required_fields: List[str]):
        """Assert response has required fields"""
        assert isinstance(response, dict), "Response must be a dictionary"
        for field in required_fields:
            assert field in response, f"Response missing required field: {field}"
    
    def assert_performance(self, duration: float, max_duration: float):
        """Assert performance meets requirements"""
        assert duration <= max_duration, f"Operation took {duration}s, expected <= {max_duration}s"


# Test fixtures and utilities
def pytest_configure(config):
    """Pytest configuration"""
    config.addinivalue_line(
        "markers", "unit: Unit tests for individual components"
    )
    config.addinivalue_line(
        "markers", "integration: Integration tests for component interactions"
    )
    config.addinivalue_line(
        "markers", "system: End-to-end system tests"
    )
    config.addinivalue_line(
        "markers", "slow: Tests that take longer than usual"
    )


def skip_if_no_redis():
    """Skip test if Redis is not available"""
    import pytest
    try:
        import redis
        r = redis.Redis(host='localhost', port=6379, db=15)
        r.ping()
        return False
    except:
        return pytest.mark.skip(reason="Redis not available")


def skip_if_no_ollama():
    """Skip test if Ollama is not available"""
    import pytest
    try:
        import requests
        response = requests.get('http://localhost:11434/api/version', timeout=5)
        return False
    except:
        return pytest.mark.skip(reason="Ollama not available")


# Export test utilities
__all__ = [
    'TestEnvironment',
    'MockDataGenerator', 
    'TestMetrics',
    'test_environment',
    'AsyncTestCase',
    'skip_if_no_redis',
    'skip_if_no_ollama'
]