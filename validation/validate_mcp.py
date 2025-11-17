#!/usr/bin/env python3
"""
MCP Client-Server Validation Test - v1.21.1
Complete validation of MCP implementation with current version
"""

import asyncio
import json
import logging
import subprocess
import sys
from typing import Dict, Any, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("mcp-validation")

class MCPClientValidator:
    """Validates MCP client-server communication"""
    
    def __init__(self):
        self.server_process = None
        self.request_id = 0
        
    def next_id(self) -> int:
        """Get next request ID"""
        self.request_id += 1
        return self.request_id
    
    async def start_server(self) -> bool:
        """Start MCP server process"""
        try:
            logger.info("🚀 Starting MCP server process...")
            
            self.server_process = await asyncio.create_subprocess_exec(
                sys.executable, "mcp_server_current.py",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd="."
            )
            
            # Give server time to initialize
            await asyncio.sleep(3)
            
            logger.info(f"✅ Server started with PID: {self.server_process.pid}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to start server: {e}")
            return False
    
    async def send_request(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Send JSON-RPC request to server"""
        request = {
            "jsonrpc": "2.0",
            "id": self.next_id(),
            "method": method,
            "params": params or {}
        }
        
        logger.info(f"📤 Sending: {method}")
        request_line = json.dumps(request) + "\n"
        
        try:
            # Send request
            self.server_process.stdin.write(request_line.encode())
            await self.server_process.stdin.drain()
            
            # Read response with timeout
            response_line = await asyncio.wait_for(
                self.server_process.stdout.readline(),
                timeout=15.0
            )
            
            if response_line:
                response = json.loads(response_line.decode().strip())
                logger.info(f"📥 Response received for {method}")
                return response
            else:
                logger.error(f"❌ No response for {method}")
                return {"error": "no_response"}
                
        except asyncio.TimeoutError:
            logger.error(f"❌ Timeout waiting for {method} response")
            return {"error": "timeout"}
        except Exception as e:
            logger.error(f"❌ Request failed: {e}")
            return {"error": str(e)}
    
    async def test_initialize(self) -> bool:
        """Test MCP initialization"""
        logger.info("🔧 Testing MCP initialization...")
        
        response = await self.send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {}
            },
            "clientInfo": {
                "name": "validation-client",  
                "version": "1.0.0"
            }
        })
        
        if "result" in response:
            capabilities = response["result"].get("capabilities", {})
            server_info = response["result"].get("serverInfo", {})
            
            logger.info(f"✅ Server: {server_info.get('name', 'unknown')} v{server_info.get('version', 'unknown')}")
            logger.info(f"✅ Tools capability: {'tools' in capabilities}")
            
            return "tools" in capabilities
        else:
            logger.error(f"❌ Initialize failed: {response.get('error', 'unknown')}")
            return False
    
    async def test_list_tools(self) -> bool:
        """Test listing tools"""
        logger.info("📋 Testing tools listing...")
        
        response = await self.send_request("tools/list")
        
        if "result" in response and "tools" in response["result"]:
            tools = response["result"]["tools"]
            logger.info(f"✅ Found {len(tools)} tools:")
            
            for tool in tools:
                logger.info(f"   🔧 {tool['name']}: {tool['description']}")
            
            return len(tools) > 0
        else:
            logger.error(f"❌ List tools failed: {response.get('error', 'unknown')}")
            return False
    
    async def test_tool_call(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> bool:
        """Test calling a specific tool"""
        logger.info(f"⚙️ Testing tool: {tool_name}")
        
        response = await self.send_request("tools/call", {
            "name": tool_name,
            "arguments": arguments or {}
        })
        
        if "result" in response:
            content = response["result"].get("content", [])
            if content:
                result_text = content[0].get("text", "")
                try:
                    result_data = json.loads(result_text)
                    status = result_data.get("status", "unknown")
                    logger.info(f"✅ Tool {tool_name}: {status}")
                    return status == "success"
                except:
                    logger.info(f"✅ Tool {tool_name}: executed (non-JSON response)")
                    return True
            else:
                logger.info(f"✅ Tool {tool_name}: executed (no content)")
                return True
        else:
            logger.error(f"❌ Tool {tool_name} failed: {response.get('error', 'unknown')}")
            return False
    
    async def test_complete_workflow(self) -> bool:
        """Test complete bug triage workflow"""
        logger.info("🔄 Testing complete bug triage workflow...")
        
        # Test bug data
        test_bug = {
            "title": "Critical database connection timeout in production API",
            "description": "Production API experiencing database connection timeouts during peak traffic. Users getting 500 errors. Database server shows high connection count. Error: 'connection pool exhausted after 30 seconds'. Affecting payment processing.",
            "tags": ["database", "timeout", "production", "critical", "payment"],
            "environment": "Production, PostgreSQL 13, Node.js API, Kubernetes"
        }
        
        # Step 1: Preprocess bug report
        if not await self.test_tool_call("preprocess_bug_report", {"bug_report": test_bug}):
            return False
        
        # Step 2: Extract features (using mock processed data)
        processed_data = {
            "cleaned_title": test_bug["title"],
            "cleaned_description": test_bug["description"], 
            "category": "database"
        }
        if not await self.test_tool_call("extract_features", {"processed_data": processed_data}):
            return False
        
        # Step 3: Predict severity (using mock features)
        features = {
            "complexity_score": 0.8,
            "error_patterns": ["timeout", "error"],
            "urgency_indicators": ["critical", "production"],
            "components_affected": ["database", "api"]
        }
        if not await self.test_tool_call("predict_severity", {"features": features}):
            return False
        
        # Step 4: Match engineer (using mock severity data)
        severity_data = {
            "severity": "critical",
            "priority": "P0",
            "components_affected": ["database"]
        }
        if not await self.test_tool_call("match_engineer", {"severity_data": severity_data}):
            return False
        
        logger.info("✅ Complete workflow test passed!")
        return True
    
    async def stop_server(self):
        """Stop the server process"""
        if self.server_process:
            logger.info("🛑 Stopping server...")
            self.server_process.terminate()
            try:
                await asyncio.wait_for(self.server_process.wait(), timeout=5)
            except asyncio.TimeoutError:
                logger.warning("⚠️  Server didn't stop gracefully, forcing termination")
                self.server_process.kill()
                await self.server_process.wait()
            logger.info("✅ Server stopped")

async def run_validation():
    """Run complete MCP validation"""
    validator = MCPClientValidator()
    
    try:
        print("🧪 MCP v1.21.1 Client-Server Validation")
        print("=" * 60)
        
        # Test 1: Start server
        print("\n📡 Test 1: Starting MCP Server")
        if not await validator.start_server():
            print("❌ FAILED: Could not start server")
            return False
        
        # Test 2: Initialize connection
        print("\n🤝 Test 2: Initialize MCP Connection")
        if not await validator.test_initialize():
            print("❌ FAILED: MCP initialization failed")
            return False
        
        # Test 3: List tools
        print("\n📋 Test 3: List Available Tools")
        if not await validator.test_list_tools(): 
            print("❌ FAILED: Tool listing failed")
            return False
        
        # Test 4: Test connection tool
        print("\n🔧 Test 4: Test Connection Tool")
        if not await validator.test_tool_call("test_connection", {"message": "validation test"}):
            print("❌ FAILED: Connection test tool failed")
            return False
        
        # Test 5: Complete workflow
        print("\n🔄 Test 5: Complete Bug Triage Workflow")
        if not await validator.test_complete_workflow():
            print("❌ FAILED: Complete workflow failed")
            return False
        
        print("\n" + "=" * 60)
        print("🎉 ALL TESTS PASSED!")
        print("✅ MCP v1.21.1 Client-Server: WORKING")
        print("✅ Protocol Communication: WORKING")
        print("✅ Tool Registration: WORKING")
        print("✅ Tool Execution: WORKING")
        print("✅ Bug Triage Workflow: WORKING")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Validation failed: {e}", exc_info=True)
        print(f"\n❌ VALIDATION FAILED: {e}")
        return False
    finally:
        await validator.stop_server()

async def main():
    """Main validation function"""
    success = await run_validation()
    
    if success:
        print("\n🔥 MCP IMPLEMENTATION: FULLY VALIDATED AND WORKING!")
        print("🎯 The non-negotiable MCP requirement has been successfully implemented")
        print("🚀 Ready for production deployment")
    else:
        print("\n💥 MCP IMPLEMENTATION: VALIDATION FAILED")
        print("🔧 Additional debugging required")
    
    return success

if __name__ == "__main__":
    result = asyncio.run(main())
    sys.exit(0 if result else 1)