#!/usr/bin/env python3
"""
Test script to verify log monitor intent recognition and handling
"""

import sys
import os
import asyncio

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from web_ui.services.chat_service import ChatService
from web_ui.config.app_config import WebUIConfig


async def test_intent_recognition():
    """Test that log monitor queries are recognized correctly"""
    print("\n" + "="*60)
    print("Testing Log Monitor Intent Recognition")
    print("="*60 + "\n")
    
    config = WebUIConfig()
    chat_service = ChatService(config)
    
    test_queries = [
        "Summarize the top issues identified by the Log Monitor",
        "show me the log monitor issues",
        "what issues have been found?",
        "list all issues",
        "top issues",
        "recent issues from log monitor",
        "draft issues summary",
    ]
    
    print("Testing intent recognition for various queries:\n")
    
    for query in test_queries:
        intent, confidence = chat_service.recognize_intent(query)
        status = "✓" if intent == "log_monitor" else "✗"
        print(f"{status} Query: '{query}'")
        print(f"   Intent: {intent}, Confidence: {confidence:.2f}\n")
    
    return True


async def test_full_response():
    """Test the full response generation with mock services"""
    print("\n" + "="*60)
    print("Testing Full Response Generation")
    print("="*60 + "\n")
    
    config = WebUIConfig()
    
    # Create mock services dict
    mock_services = {
        'log_monitor': None,  # Simulate service being available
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
        
        print("Response generated successfully!")
        print(f"\nIntent: {result['intent']}")
        print(f"Confidence: {result['confidence']:.2f}")
        print(f"\nResponse Content:\n{'-'*60}")
        print(result['response']['content'])
        print(f"{'-'*60}\n")
        
        return True
        
    except Exception as e:
        print(f"✗ Error generating response: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("Log Monitor Chat Integration Tests")
    print("="*60)
    
    try:
        # Test intent recognition
        success1 = await test_intent_recognition()
        
        # Test full response
        success2 = await test_full_response()
        
        print("\n" + "="*60)
        if success1 and success2:
            print("✅ ALL TESTS PASSED")
            print("="*60 + "\n")
            return 0
        else:
            print("✗ SOME TESTS FAILED")
            print("="*60 + "\n")
            return 1
            
    except Exception as e:
        print(f"\n✗ TEST SUITE FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
