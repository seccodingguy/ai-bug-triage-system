#!/usr/bin/env python3
"""
Test script to verify service status reporting functionality
"""

import sys
import asyncio
import logging
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from web_ui.config.app_config import WebUIConfig
from web_ui.services.mcp_service import MCPService
from web_ui.services.ollama_service import OllamaService
from web_ui.services.jira_service import JiraService
from web_ui.ui.components.sidebar import Sidebar

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_service_status():
    """Test the service status reporting functionality"""
    
    print("🧪 Testing Service Status Reporting")
    print("=" * 50)
    
    # Initialize configuration
    config = WebUIConfig()
    print(f"✅ Configuration loaded")
    
    # Initialize services
    services = {
        'mcp': MCPService(config),
        'ollama': OllamaService(config),
        'jira': JiraService(config)
    }
    print(f"✅ Services initialized")
    
    # Test service connections
    print("\n📡 Testing Service Connections:")
    connection_results = {}
    
    for service_name, service in services.items():
        try:
            connected = await service.connect()
            connection_results[service_name] = connected
            status = "✅ Connected" if connected else "❌ Failed"
            print(f"   {service_name.upper()}: {status}")
            
            # Test service status methods
            if hasattr(service, 'get_status'):
                status_info = service.get_status()
                print(f"      Status: {status_info}")
            
            if hasattr(service, 'health_check'):
                health_info = await service.health_check()
                print(f"      Health: {health_info}")
                
        except Exception as e:
            connection_results[service_name] = False
            print(f"   {service_name.upper()}: ❌ Error - {e}")
    
    # Test sidebar status checking
    print("\n🔍 Testing Sidebar Status Logic:")
    sidebar = Sidebar(config, services)
    
    for service_name in ['mcp', 'ollama', 'jira']:
        try:
            status = sidebar._get_service_status(service_name)
            health_icon = "✅" if status["healthy"] else "❌"
            print(f"   {service_name.upper()}: {health_icon} {status['status']}")
        except Exception as e:
            print(f"   {service_name.upper()}: ❌ Status check error - {e}")
    
    # Summary
    print("\n📊 Summary:")
    successful_connections = sum(1 for connected in connection_results.values() if connected)
    total_services = len(connection_results)
    
    print(f"   Connected Services: {successful_connections}/{total_services}")
    print(f"   MCP Server: {'✅' if connection_results.get('mcp', False) else '❌'}")
    print(f"   Ollama AI: {'✅' if connection_results.get('ollama', False) else '❌'}")
    print(f"   Jira Integration: {'✅' if connection_results.get('jira', False) else '❌'}")
    
    if successful_connections >= 2:  # MCP and Ollama are essential
        print("   Overall Status: ✅ System Operational")
    elif successful_connections >= 1:
        print("   Overall Status: ⚠️ System Degraded")
    else:
        print("   Overall Status: ❌ System Critical")
    
    # Cleanup
    for service in services.values():
        if hasattr(service, 'disconnect'):
            await service.disconnect()
    
    print("\n✅ Status reporting test completed!")


if __name__ == "__main__":
    asyncio.run(test_service_status())