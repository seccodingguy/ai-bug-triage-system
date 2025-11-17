#!/usr/bin/env python3
"""
MCP Connection Test - Verify MCP server connectivity
"""

import asyncio
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from web_ui.config.app_config import WebUIConfig
from web_ui.services.mcp_service import MCPService

async def test_mcp_connection():
    """Test MCP server connection"""
    print("🔧 Testing MCP Server Connection")
    print("=" * 40)
    
    # Load default configuration
    config = WebUIConfig()
    
    # Create MCP service
    mcp_service = MCPService(config)
    
    try:
        print("📡 Attempting to connect to MCP server...")
        success = await mcp_service.connect()
        
        if success:
            print("✅ Successfully connected to MCP server!")
            print(f"📋 Available tools: {', '.join(mcp_service.available_tools)}")
            
            # Test a simple operation
            print("\n🧪 Testing connection...")
            result = await mcp_service.test_connection("Connection test from diagnostics")
            print(f"✅ Test result: {result}")
            
        else:
            print("❌ Failed to connect to MCP server")
            print("🔍 Troubleshooting tips:")
            print("   • Ensure MCP server is running: python mcp_server.py")
            print("   • Check that virtual environment is activated")
            print("   • Verify mcp_server.py exists in current directory")
            
    except Exception as e:
        print(f"❌ Connection test failed with error: {e}")
        print("🔍 This might be due to:")
        print("   • MCP server not running")
        print("   • Missing dependencies")
        print("   • Configuration issues")
        
    finally:
        await mcp_service.disconnect()
        print("\n👋 Connection test complete")

if __name__ == "__main__":
    asyncio.run(test_mcp_connection())