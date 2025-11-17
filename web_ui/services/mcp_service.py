"""
MCP Service - Handles communication with the MCP server
Provides async interface for bug triage operations
"""

import asyncio
import json
import logging
import subprocess
import sys
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime
import os

logfilename = os.path.join("logs", "web_ui-mcp_service.log")

# Configure logging
logging.basicConfig(
    filename=logfilename,
    level=logging.INFO,  # Changed from DEBUG to INFO to prevent log spam
    filemode="a",
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
FileOutputHandler = logging.FileHandler(logfilename)

logger.addHandler(FileOutputHandler)



class MCPConnectionError(Exception):
    """Raised when MCP connection fails"""
    pass


class MCPService:
    """Service for communicating with the MCP bug triage server"""
    
    def __init__(self, config):
        self.config = config
        self.mcp_process = None
        self.request_id = 0
        self.is_connected = False
        self.available_tools = []
        self.external_server = False
        
    def next_id(self) -> int:
        """Get next request ID"""
        self.request_id += 1
        return self.request_id
    
    def _check_existing_server(self) -> bool:
        """Check if MCP server is already running"""
        try:
            import subprocess
            result = subprocess.run(['pgrep', '-f', 'mcp_server.py'], 
                                  capture_output=True, text=True)
            return result.returncode == 0
        except Exception:
            return False
    
    def _start_mcp_server(self) -> bool:
        """Start MCP server if not already running"""
        try:
            if self._check_existing_server():
                logger.info("MCP server already running")
                return True
            
            # Find the MCP server executable
            server_path = Path.cwd() / self.config.mcp.server_executable
            if not server_path.exists():
                logger.error(f"MCP server file not found: {server_path}")
                return False
            
            # Find the appropriate Python executable
            venv_python = None
            dot_venv_python = Path.cwd() / '.venv' / 'bin' / 'python'
            venv_python_path = Path.cwd() / 'venv' / 'bin' / 'python'
            
            if dot_venv_python.exists():
                venv_python = str(dot_venv_python)
            elif venv_python_path.exists():
                venv_python = str(venv_python_path)
            else:
                venv_python = sys.executable
            
            logger.info(f"Starting MCP server with: {venv_python} {server_path}")
            
            # Start MCP server process
            import subprocess
            process = subprocess.Popen(
                [venv_python, str(server_path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                cwd=str(Path.cwd())
            )
            
            # Give it time to start
            import time
            time.sleep(3)
            
            # Check if it started successfully
            if process.poll() is None and self._check_existing_server():
                logger.info("MCP server started successfully")
                return True
            else:
                stderr_output = process.stderr.read().decode() if process.stderr else "No error output"
                logger.error(f"MCP server failed to start: {stderr_output[:200]}")
                return False
                
        except Exception as e:
            logger.error(f"Error starting MCP server: {e}")
            return False
    
    async def connect(self) -> bool:
        """Connect to MCP server"""
        if not self.config.mcp.enabled:
            logger.info("MCP is disabled in configuration")
            return False
        
        try:
            # Check if server is already running, if not try to start it
            if not self._check_existing_server():
                logger.info("MCP server not running, attempting to start it...")
                if not self._start_mcp_server():
                    logger.error("Failed to start MCP server")
                    return False
                # Wait a bit more for the server to be ready
                await asyncio.sleep(1)
            
            logger.info("Connecting to MCP server...")
            self.external_server = True
            
            # Find the appropriate Python executable
            venv_python = None
            dot_venv_python = Path.cwd() / '.venv' / 'bin' / 'python'
            venv_python_path = Path.cwd() / 'venv' / 'bin' / 'python'
            
            if dot_venv_python.exists():
                venv_python = str(dot_venv_python)
            elif venv_python_path.exists():
                venv_python = str(venv_python_path)
            else:
                venv_python = sys.executable
            
            # Create subprocess to communicate with MCP server
            self.mcp_process = await asyncio.create_subprocess_exec(
                venv_python, self.config.mcp.server_executable,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=Path.cwd()
            )
            
            # Give server time to initialize
            await asyncio.sleep(2)
            
            # Initialize MCP protocol with retry
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    init_response = await self._send_request("initialize", {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "clientInfo": {"name": "bug-triage-web-ui", "version": "1.0.0"}
                    })
                    
                    if "result" not in init_response:
                        raise MCPConnectionError(f"MCP initialization failed: {init_response}")
                    
                    # Get available tools
                    tools_response = await self._send_request("tools/list")
                    if "result" in tools_response:
                        tools = tools_response["result"].get("tools", [])
                        self.available_tools = [tool["name"] for tool in tools]
                        logger.info(f"MCP server connected with {len(tools)} tools: {self.available_tools}")
                    
                    self.is_connected = True
                    return True
                    
                except Exception as e:
                    logger.warning(f"Connection attempt {attempt + 1} failed: {e}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(1)
                        continue
                    else:
                        raise
            
        except Exception as e:
            logger.error(f"Failed to connect to MCP server: {e}")
            logger.error(f"Server executable: {self.config.mcp.server_executable}")
            logger.error(f"Working directory: {Path.cwd()}")
            if self.mcp_process and self.mcp_process.stderr:
                try:
                    stderr_data = await self.mcp_process.stderr.read(1024)
                    if stderr_data:
                        logger.error(f"MCP server stderr: {stderr_data.decode()}")
                except Exception:
                    pass
            await self.disconnect()
            return False
    
    async def disconnect(self):
        """Disconnect from MCP server"""
        if self.mcp_process:
            try:
                if self.external_server:
                    # Don't terminate external server, just close our connection
                    self.mcp_process.terminate()
                    await asyncio.wait_for(self.mcp_process.wait(), timeout=2)
                else:
                    # We started the server, so we can terminate it
                    self.mcp_process.terminate()
                    await asyncio.wait_for(self.mcp_process.wait(), timeout=5)
            except asyncio.TimeoutError:
                if not self.external_server:
                    self.mcp_process.kill()
                    await self.mcp_process.wait()
            finally:
                self.mcp_process = None
        
        self.is_connected = False
        self.available_tools = []
        self.external_server = False
        logger.info("MCP server disconnected")
    
    async def _send_request(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Send request to MCP server"""
        if not self.mcp_process:
            raise MCPConnectionError("MCP server not running")
        
        request = {
            "jsonrpc": "2.0",
            "id": self.next_id(),
            "method": method,
            "params": params or {}
        }
        
        request_line = json.dumps(request) + "\n"
        
        try:
            # Send request
            if not self.mcp_process.stdin:
                raise MCPConnectionError("MCP server stdin not available")
            self.mcp_process.stdin.write(request_line.encode())
            await self.mcp_process.stdin.drain()
            
            # Read response with timeout
            if not self.mcp_process.stdout:
                raise MCPConnectionError("MCP server stdout not available")
            response_line = await asyncio.wait_for(
                self.mcp_process.stdout.readline(),
                timeout=self.config.mcp.timeout
            )
            
            if response_line:
                response = json.loads(response_line.decode().strip())
                if "error" in response:
                    raise MCPConnectionError(f"MCP error: {response['error']}")
                return response
            else:
                raise MCPConnectionError("No response from MCP server")
                
        except asyncio.TimeoutError:
            raise MCPConnectionError(f"MCP request timeout after {self.config.mcp.timeout}s")
    
    async def test_connection(self, message: str = "Web UI Test") -> Dict[str, Any]:
        """Test MCP server connection"""
        try:
            response = await self._send_request("tools/call", {
                "name": "test_connection",
                "arguments": {"message": message}
            })
            
            if "result" in response:
                result = json.loads(response["result"]["content"][0]["text"])
                return {
                    "success": True,
                    "data": result,
                    "timestamp": datetime.now().isoformat()
                }
            else:
                return {
                    "success": False,
                    "error": "Invalid response format",
                    "timestamp": datetime.now().isoformat()
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def preprocess_bug_report(self, bug_report: Dict[str, Any]) -> Dict[str, Any]:
        """Preprocess a bug report using MCP"""
        try:
            response = await self._send_request("tools/call", {
                "name": "preprocess_bug_report",
                "arguments": {"bug_report": bug_report}
            })
            
            if "result" in response:
                result = json.loads(response["result"]["content"][0]["text"])
                return {"success": True, "data": result}
            else:
                return {"success": False, "error": "Invalid response format"}
                
        except Exception as e:
            logger.error(f"Preprocessing failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def extract_features(self, processed_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract features from preprocessed data using MCP"""
        try:
            response = await self._send_request("tools/call", {
                "name": "extract_features",
                "arguments": {"processed_data": processed_data}
            })
            
            if "result" in response:
                result = json.loads(response["result"]["content"][0]["text"])
                return {"success": True, "data": result}
            else:
                return {"success": False, "error": "Invalid response format"}
                
        except Exception as e:
            logger.error(f"Feature extraction failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def predict_severity(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Predict bug severity using MCP"""
        try:
            response = await self._send_request("tools/call", {
                "name": "predict_severity",
                "arguments": {"features": features}
            })
            
            if "result" in response:
                result = json.loads(response["result"]["content"][0]["text"])
                return {"success": True, "data": result}
            else:
                return {"success": False, "error": "Invalid response format"}
                
        except Exception as e:
            logger.error(f"Severity prediction failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def match_engineer(self, severity_data: Dict[str, Any]) -> Dict[str, Any]:
        """Match engineer using MCP"""
        try:
            response = await self._send_request("tools/call", {
                "name": "match_engineer", 
                "arguments": {"severity_data": severity_data}
            })
            
            if "result" in response:
                result = json.loads(response["result"]["content"][0]["text"])
                return {"success": True, "data": result}
            else:
                return {"success": False, "error": "Invalid response format"}
                
        except Exception as e:
            logger.error(f"Engineer matching failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def process_bug_report_full(self, bug_report: Dict[str, Any]) -> Dict[str, Any]:
        """Process a complete bug report through the full pipeline"""
        try:
            # Step 1: Preprocess
            preprocess_result = await self.preprocess_bug_report(bug_report)
            if not preprocess_result["success"]:
                return preprocess_result
            
            processed_data = preprocess_result["data"]
            
            # Step 2: Extract features
            features_result = await self.extract_features(processed_data)
            if not features_result["success"]:
                return features_result
            
            features = features_result["data"]
            
            # Step 3: Predict severity
            severity_result = await self.predict_severity(features)
            if not severity_result["success"]:
                return severity_result
            
            severity_data = severity_result["data"]
            
            # Step 4: Match engineer
            engineer_result = await self.match_engineer(severity_data)
            if not engineer_result["success"]:
                return engineer_result
            
            engineer_data = engineer_result["data"]
            
            # Step 5: Compile final result
            bug_id = f"BUG-{abs(hash(bug_report.get('title', '')))}"
            
            final_result = {
                "bug_id": bug_id,
                "processing_method": "mcp_web_ui",
                "workflow_status": "completed", 
                "processed_data": processed_data,
                "features": features,
                "severity": severity_data,
                "assignment": engineer_data,
                "confidence": min(
                    processed_data.get("confidence", 1.0),
                    features.get("confidence", 1.0),
                    severity_data.get("confidence", 1.0),
                    engineer_data.get("match_confidence", 1.0)
                ),
                "processed_at": datetime.now().isoformat()
            }
            
            return {"success": True, "data": final_result}
            
        except Exception as e:
            logger.error(f"Full bug report processing failed: {e}")
            return {"success": False, "error": str(e)}
    
    def get_status(self) -> Dict[str, Any]:
        """Get current MCP service status"""
        return {
            "connected": self.is_connected,
            "enabled": self.config.mcp.enabled,
            "server_executable": self.config.mcp.server_executable,
            "available_tools": self.available_tools,
            "process_running": self.mcp_process is not None,
            "timestamp": datetime.now().isoformat()
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform comprehensive health check"""
        status = self.get_status()
        
        if not status["connected"]:
            # Try to reconnect
            logger.info("MCP not connected, attempting to reconnect...")
            reconnect_success = await self.connect()
            status = self.get_status()
            
            if not reconnect_success:
                return {**status, "healthy": False, "message": "Failed to connect to MCP server"}
        
        # Test connection
        test_result = await self.test_connection("Health Check")
        
        # If test fails but we think we're connected, try to reconnect
        if not test_result["success"] and status["connected"]:
            logger.info("MCP test failed, attempting to reconnect...")
            await self.disconnect()
            reconnect_success = await self.connect()
            if reconnect_success:
                test_result = await self.test_connection("Health Check After Reconnect")
        
        return {
            **status,
            "healthy": test_result["success"],
            "message": "OK" if test_result["success"] else test_result.get("error", "Unknown error"),
            "test_result": test_result
        }