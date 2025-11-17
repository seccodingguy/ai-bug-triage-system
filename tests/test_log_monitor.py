#!/usr/bin/env python3
"""
Test Log Monitor Service
Quick test to verify the log monitoring service works correctly
"""

import os
import sys
import asyncio
import logging
import time
from pathlib import Path

# Add the project root to Python path
sys.path.insert(0, '/home/mwireman/playground/bug_triage')

from web_ui.services.log_monitor_service import get_log_monitor_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def test_log_monitor():
    """Test the log monitor service"""
    print("Testing Log Monitor Service...")
    
    # Get service instance
    service = get_log_monitor_service()
    
    # Check service status before starting
    status = service.get_service_status()
    print(f"Initial status: {status}")
    
    # Start the service
    print("Starting log monitor service...")
    service.start()
    
    # Wait a moment for service to initialize
    await asyncio.sleep(2)
    
    # Check service status after starting
    status = service.get_service_status()
    print(f"Status after start: {status}")
    
    # Create a test log file with an error
    test_log_dir = Path("test_logs")
    test_log_dir.mkdir(exist_ok=True)
    
    test_log_file = test_log_dir / "test_error.log"
    
    print(f"Creating test log file: {test_log_file}")
    with open(test_log_file, 'w') as f:
        f.write("2024-01-01 10:00:00 INFO Application started\n")
        f.write("2024-01-01 10:01:00 INFO Processing data\n")
    
    # Wait for initial monitoring to pick up file
    await asyncio.sleep(1)
    
    # Add an error to the log file
    print("Adding error to log file...")
    with open(test_log_file, 'a') as f:
        f.write("2024-01-01 10:02:00 ERROR Database connection failed: Connection refused\n")
        f.write("2024-01-01 10:02:01 ERROR Traceback (most recent call last):\n")
        f.write("  File \"/app/database.py\", line 45, in connect\n")
        f.write("    raise ConnectionError(\"Cannot connect to database\")\n")
        f.write("ConnectionError: Cannot connect to database\n")
    
    print("Waiting for log monitor to process error...")
    await asyncio.sleep(5)
    
    # Check database for created issues
    try:
        issues = service.database.get_draft_issues()
        print(f"Found {len(issues)} draft issues in database")
        
        if issues:
            for issue in issues:
                print(f"Issue ID: {issue.id}")
                print(f"Title: {issue.title}")
                print(f"Priority: {issue.priority.value}")
                print(f"Severity: {issue.severity.value}")
                print(f"Status: {issue.status.value}")
                print("---")
        else:
            print("No issues found - checking service logs for errors")
    except Exception as e:
        print(f"Error checking database: {e}")
    
    # Get final service status
    status = service.get_service_status()
    print(f"Final status: {status}")
    
    # Stop the service
    print("Stopping log monitor service...")
    service.stop()
    
    # Cleanup test files
    try:
        test_log_file.unlink()
        test_log_dir.rmdir()
        print("Cleaned up test files")
    except:
        pass
    
    print("Test complete!")

if __name__ == "__main__":
    asyncio.run(test_log_monitor())