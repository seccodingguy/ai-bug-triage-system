#!/usr/bin/env python3
"""
Test script to verify the log monitor handler works with real database calls
"""

import sys
import os
import asyncio

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from web_ui.services.chat_service import ChatService
from web_ui.config.app_config import WebUIConfig


async def test_log_monitor_handler():
    """Test the log monitor handler with database access"""
    print("\n" + "="*60)
    print("Testing Log Monitor Handler with Database")
    print("="*60 + "\n")
    
    config = WebUIConfig()
    
    # Create mock services dict
    mock_services = {
        'log_monitor': object(),  # Simulate service being available
        'ollama': None,
        'mcp': None,
        'jira': None
    }
    
    chat_service = ChatService(config, mock_services)
    session_id = "test_session"
    
    # Create a session
    chat_service.create_session(session_id)
    
    test_query = "Summarize the top issues identified by the Log Monitor"
    
    print(f"Processing query: '{test_query}'\n")
    
    try:
        result = await chat_service.process_user_input(session_id, test_query)
        
        print("✓ Response generated successfully!")
        print(f"\nIntent: {result['intent']}")
        print(f"Confidence: {result['confidence']:.2f}")
        print(f"\nResponse Content:\n{'-'*60}")
        print(result['response']['content'][:500])  # First 500 chars
        if len(result['response']['content']) > 500:
            print("...\n(truncated)")
        print(f"{'-'*60}\n")
        
        # Check metadata
        if 'metadata' in result['response']:
            metadata = result['response']['metadata']
            if 'total_issues' in metadata:
                print(f"✓ Found {metadata['total_issues']} issues in database")
            if 'severity_counts' in metadata:
                print(f"✓ Severity breakdown: {metadata['severity_counts']}")
            if 'status_counts' in metadata:
                print(f"✓ Status breakdown: {metadata['status_counts']}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error generating response: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run test"""
    print("\n" + "="*60)
    print("Log Monitor Database Integration Test")
    print("="*60)
    
    try:
        success = await test_log_monitor_handler()
        
        print("\n" + "="*60)
        if success:
            print("✅ TEST PASSED")
            print("="*60 + "\n")
            return 0
        else:
            print("✗ TEST FAILED")
            print("="*60 + "\n")
            return 1
            
    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
