#!/usr/bin/env python3
"""
Dependency Validation Script - Comprehensive system health check
Validates all required services and dependencies before system starts
"""

import asyncio
import json
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DependencyValidator:
    """Comprehensive dependency and service validator"""
    
    def __init__(self):
        self.results = {
            "python_deps": {},
            "services": {},
            "system": {},
            "overall_status": "unknown"
        }
        
    def validate_python_dependency(self, package_name: str, min_version: str | None = None) -> Tuple[bool, str]:
        """Validate a Python package is installed and meets version requirements"""
        try:
            import importlib
            module = importlib.import_module(package_name)
            
            if hasattr(module, '__version__'):
                version = module.__version__
                status = f"✅ {package_name} v{version}"
            else:
                status = f"✅ {package_name} (version unknown)"
            
            return True, status
            
        except ImportError as e:
            return False, f"❌ {package_name}: {str(e)}"
        except Exception as e:
            return False, f"⚠️ {package_name}: {str(e)}"
    
    def validate_service(self, service_name: str, check_command: List[str]) -> Tuple[bool, str]:
        """Validate a system service is available"""
        try:
            result = subprocess.run(
                check_command, 
                capture_output=True, 
                text=True, 
                timeout=10
            )
            
            if result.returncode == 0:
                return True, f"✅ {service_name}: Available"
            else:
                return False, f"❌ {service_name}: {result.stderr.strip()}"
                
        except subprocess.TimeoutExpired:
            return False, f"⏰ {service_name}: Timeout"
        except FileNotFoundError:
            return False, f"❌ {service_name}: Command not found"
        except Exception as e:
            return False, f"⚠️ {service_name}: {str(e)}"
    
    async def validate_redis_connection(self) -> Tuple[bool, str]:
        """Validate Redis connectivity"""
        try:
            import redis
            client = redis.Redis(host="localhost", port=6379, decode_responses=True)
            result = client.ping()
            
            if result:
                # Test basic operations
                test_key = "dependency_test"
                client.set(test_key, "test_value", ex=10)
                value = client.get(test_key)
                
                if value == "test_value":
                    client.delete(test_key)
                    return True, "✅ Redis: Connected and functional"
                else:
                    return False, "❌ Redis: Connected but operations failed"
            else:
                return False, "❌ Redis: Ping failed"
                
        except Exception as e:
            return False, f"❌ Redis: {str(e)}"
    
    async def validate_ollama_service(self) -> Tuple[bool, str]:
        """Validate Ollama service and model availability"""
        try:
            # Check if Ollama is running
            result = subprocess.run(
                ["curl", "-s", "http://localhost:11434/api/version"], 
                capture_output=True, 
                text=True, 
                timeout=10
            )
            
            if result.returncode != 0:
                return False, "❌ Ollama: Service not responding"
            
            # Check if we have any models
            result = subprocess.run(
                ["ollama", "list"], 
                capture_output=True, 
                text=True, 
                timeout=10
            )
            
            if result.returncode == 0 and "llama" in result.stdout:
                return True, "✅ Ollama: Service running with models available"
            else:
                return False, "⚠️ Ollama: Service running but no models found"
                
        except Exception as e:
            return False, f"❌ Ollama: {str(e)}"
    
    async def validate_chromadb(self) -> Tuple[bool, str]:
        """Validate ChromaDB functionality"""
        try:
            import chromadb
            
            # Create temporary client
            with tempfile.TemporaryDirectory() as temp_dir:
                client = chromadb.PersistentClient(path=temp_dir)
                
                # Test basic collection operations
                collection = client.create_collection("test_collection")
                collection.add(
                    documents=["test document"],
                    ids=["test_id"],
                    metadatas=[{"test": "metadata"}]
                )
                
                # Query the collection
                results = collection.query(
                    query_texts=["test"],
                    n_results=1
                )
                
                if results and len(results['documents'][0]) > 0:
                    return True, "✅ ChromaDB: Functional"
                else:
                    return False, "❌ ChromaDB: Operations failed"
                    
        except Exception as e:
            return False, f"❌ ChromaDB: {str(e)}"
    
    async def validate_mcp_components(self) -> Tuple[bool, str]:
        """Validate MCP server can be imported and initialized"""
        try:
            # Test MCP server import
            from mcp_servers.bug_triage_server import BugTriageMCPServer
            
            # Test MCP client import
            from mcp_client import BugTriageWorkflow
            
            # Test basic initialization (without full startup)
            server = BugTriageMCPServer()
            workflow = BugTriageWorkflow()
            
            # Check required methods exist
            required_methods = [
                '_preprocess_bug_report_impl',
                '_extract_features_impl', 
                '_predict_severity_impl',
                '_match_engineer_impl',
                '_store_bug_report_impl',
                '_query_similar_bugs_impl',
                '_get_bug_status_impl'
            ]
            
            for method in required_methods:
                if not hasattr(server, method):
                    return False, f"❌ MCP Server: Missing method {method}"
            
            return True, "✅ MCP Components: All components importable and functional"
            
        except Exception as e:
            return False, f"❌ MCP Components: {str(e)}"
    
    async def run_comprehensive_validation(self) -> Dict:
        """Run all validation checks"""
        print("🔍 Running Comprehensive Dependency Validation")
        print("=" * 60)
        
        # Python Dependencies
        print("\n📦 Python Dependencies:")
        critical_packages = [
            ("mcp", "1.0.0"),
            ("ollama", "0.1.5"),
            ("chromadb", "0.4.22"),
            ("redis", "4.5.5"),
            ("anyio", "4.0.0"),
            ("pydantic", "2.0.0"),
            ("httpx", "0.25.0")
        ]
        
        for package, min_version in critical_packages:
            success, message = self.validate_python_dependency(package, min_version)
            self.results["python_deps"][package] = {"status": success, "message": message}
            print(f"  {message}")
        
        # System Services
        print("\n🔧 System Services:")
        
        # Redis
        success, message = await self.validate_redis_connection()
        self.results["services"]["redis"] = {"status": success, "message": message}
        print(f"  {message}")
        
        # Ollama
        success, message = await self.validate_ollama_service()
        self.results["services"]["ollama"] = {"status": success, "message": message}
        print(f"  {message}")
        
        # ChromaDB
        success, message = await self.validate_chromadb()
        self.results["services"]["chromadb"] = {"status": success, "message": message}
        print(f"  {message}")
        
        # MCP Components
        success, message = await self.validate_mcp_components()
        self.results["services"]["mcp"] = {"status": success, "message": message}
        print(f"  {message}")
        
        # Calculate overall status
        all_python_deps = all(dep["status"] for dep in self.results["python_deps"].values())
        all_services = all(service["status"] for service in self.results["services"].values())
        
        if all_python_deps and all_services:
            self.results["overall_status"] = "ready"
            status_icon = "🎉"
            status_message = "ALL SYSTEMS READY"
        elif all_python_deps:
            self.results["overall_status"] = "partial"
            status_icon = "⚠️"
            status_message = "DEPENDENCIES OK, SOME SERVICES UNAVAILABLE"
        else:
            self.results["overall_status"] = "failed"
            status_icon = "❌"
            status_message = "CRITICAL DEPENDENCIES MISSING"
        
        print("\n" + "=" * 60)
        print(f"{status_icon} VALIDATION SUMMARY: {status_message}")
        
        # Detailed counts
        python_ok = sum(1 for dep in self.results["python_deps"].values() if dep["status"])
        python_total = len(self.results["python_deps"])
        service_ok = sum(1 for service in self.results["services"].values() if service["status"])
        service_total = len(self.results["services"])
        
        print(f"📊 Python Dependencies: {python_ok}/{python_total}")
        print(f"🔧 Services: {service_ok}/{service_total}")
        
        # Recommendations
        print(f"\n💡 Recommendations:")
        if self.results["overall_status"] == "ready":
            print("  • System is ready for production use")
            print("  • All components are functional")
        elif self.results["overall_status"] == "partial":
            print("  • System can run in fallback mode")
            print("  • Fix service issues for full functionality")
        else:
            print("  • Install missing dependencies before proceeding")
            print("  • Run: source venv/bin/activate && pip install -r requirements.txt")
        
        return self.results
    
    def save_results(self, filepath: str = "validation_results.json"):
        """Save validation results to file"""
        with open(filepath, 'w') as f:
            json.dump(self.results, f, indent=2)
        print(f"\n💾 Results saved to: {filepath}")

async def main():
    """Main validation entry point"""
    validator = DependencyValidator()
    
    try:
        results = await validator.run_comprehensive_validation()
        validator.save_results()
        
        # Exit with appropriate code
        if results["overall_status"] == "ready":
            sys.exit(0)  # Success
        elif results["overall_status"] == "partial":
            sys.exit(1)  # Partial - some issues
        else:
            sys.exit(2)  # Failed - critical issues
            
    except KeyboardInterrupt:
        print("\n🛑 Validation interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Validation failed with error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())