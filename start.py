#!/usr/bin/env python3
"""
Bug Triage System - Production Startup Script
Validates system health and starts the application safely
"""

import asyncio
import json
import logging
import os
import sys
import time
import subprocess
import signal
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

# Configure logging for startup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('startup.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("startup")


class ProductionStartup:
    """
    Production startup manager for Bug Triage System
    Handles validation, health checks, and safe application startup
    """
    
    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or Path(__file__).parent
        self.start_time = time.time()
        self.health_status = {}
        self.main_process = None
        
    def print_banner(self):
        """Print startup banner"""
        print("\n" + "=" * 80)
        print("🚀 Bug Triage System - Production Startup")
        print("=" * 80)
        print(f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📁 Project: {self.project_root}")
        print(f"🐍 Python: {sys.version.split()[0]}")
        print("=" * 80)
        print()
    
    def check_critical_files(self) -> bool:
        """Check for critical application files"""
        logger.info("🔍 Checking critical files...")
        
        critical_files = ['main.py', 'mcp_server.py', 'requirements.txt']
        missing_files = []
        
        for file_name in critical_files:
            if not (self.project_root / file_name).exists():
                missing_files.append(file_name)
        
        if missing_files:
            logger.error(f"❌ Missing critical files: {', '.join(missing_files)}")
            return False
        
        logger.info("✅ All critical files present")
        return True
    
    def check_virtual_environment(self) -> bool:
        """Check virtual environment status"""
        logger.info("🔍 Checking virtual environment...")
        
        venv_active = (
            hasattr(sys, 'real_prefix') or 
            (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)
        )
        
        if not venv_active:
            logger.warning("⚠️  Virtual environment not detected")
            return False
        
        logger.info("✅ Virtual environment active")
        return True
    
    def check_python_imports(self) -> bool:
        """Check critical Python imports"""
        logger.info("🔍 Checking Python imports...")
        
        critical_imports = [
            ('asyncio', 'Built-in async support'),
            ('json', 'JSON processing'),
            ('pathlib', 'Path handling'),
        ]
        
        optional_imports = [
            ('mcp', 'MCP protocol support'),
            ('agents', 'Agent system'),
        ]
        
        import importlib
        
        failed_critical = []
        failed_optional = []
        
        # Check critical imports
        for module_name, description in critical_imports:
            try:
                importlib.import_module(module_name)
            except ImportError:
                failed_critical.append(f"{module_name} ({description})")
        
        # Check optional imports
        for module_name, description in optional_imports:
            try:
                importlib.import_module(module_name)
                logger.info(f"✅ {description} available")
            except ImportError:
                failed_optional.append(f"{module_name} ({description})")
                logger.warning(f"⚠️  {description} not available")
        
        if failed_critical:
            logger.error(f"❌ Critical imports failed: {', '.join(failed_critical)}")
            return False
        
        if failed_optional:
            logger.warning(f"⚠️  Optional imports missing: {', '.join(failed_optional)}")
        
        logger.info("✅ Critical imports validated")
        return True
    
    async def test_agent_system(self) -> bool:
        """Test agent system functionality"""
        logger.info("🔍 Testing agent system...")
        
        try:
            from agents import create_bug_triage_agents
            
            # Create agents in fallback mode
            agents = create_bug_triage_agents(disable_llm=True)
            
            # Simple test
            test_data = {
                'title': 'Startup Test',
                'description': 'System validation test',
                'tags': ['test']
            }
            
            result = await agents['preprocessor'].process(test_data)
            
            if 'cleaned_title' in result:
                logger.info("✅ Agent system functional")
                return True
            else:
                logger.error("❌ Agent system test failed")
                return False
                
        except Exception as e:
            logger.error(f"❌ Agent system error: {e}")
            return False
    
    def test_mcp_server_basic(self) -> bool:
        """Basic MCP server file check"""
        logger.info("🔍 Testing MCP server...")
        
        mcp_server_file = self.project_root / 'mcp_server.py'
        
        if not mcp_server_file.exists():
            logger.error("❌ MCP server file not found")
            return False
        
        # Try basic syntax check
        try:
            result = subprocess.run(
                [sys.executable, '-m', 'py_compile', str(mcp_server_file)],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                logger.error(f"❌ MCP server syntax error: {result.stderr}")
                return False
            
            logger.info("✅ MCP server syntax valid")
            return True
            
        except Exception as e:
            logger.warning(f"⚠️  MCP server validation warning: {e}")
            return True  # Allow startup with warning
    
    def create_health_report(self) -> str:
        """Create system health report"""
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'startup_duration': f"{time.time() - self.start_time:.2f}s",
            'health_checks': self.health_status,
            'system_info': {
                'python_version': sys.version,
                'project_root': str(self.project_root),
                'virtual_env': hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)
            }
        }
        
        report_file = self.project_root / 'health_report.json'
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        return str(report_file)
    
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down gracefully...")
            if self.main_process:
                try:
                    self.main_process.terminate()
                    logger.info("Main process terminated")
                except:
                    pass
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def run_health_checks(self) -> bool:
        """Run all health checks"""
        
        checks = [
            ("Critical Files", self.check_critical_files),
            ("Virtual Environment", self.check_virtual_environment),
            ("Python Imports", self.check_python_imports),
            ("Agent System", self.test_agent_system),
            ("MCP Server", self.test_mcp_server_basic),
        ]
        
        all_passed = True
        
        for check_name, check_func in checks:
            try:
                if asyncio.iscoroutinefunction(check_func):
                    result = await check_func()
                else:
                    result = check_func()
                
                self.health_status[check_name.lower().replace(' ', '_')] = {
                    'status': 'PASSED' if result else 'FAILED',
                    'timestamp': datetime.now().isoformat()
                }
                
                if not result:
                    all_passed = False
                    
            except Exception as e:
                logger.error(f"Health check '{check_name}' failed with exception: {e}")
                self.health_status[check_name.lower().replace(' ', '_')] = {
                    'status': 'ERROR',
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                }
                all_passed = False
        
        return all_passed
    
    def print_health_summary(self):
        """Print health check summary"""
        
        print("\n" + "=" * 60)
        print("📊 HEALTH CHECK SUMMARY")
        print("=" * 60)
        
        passed_count = 0
        total_count = len(self.health_status)
        
        for check_name, result in self.health_status.items():
            status = result.get('status', 'UNKNOWN')
            icon = "✅" if status == 'PASSED' else "❌" if status == 'FAILED' else "⚠️"
            display_name = check_name.replace('_', ' ').title()
            
            print(f"{icon} {display_name}: {status}")
            
            if status == 'PASSED':
                passed_count += 1
            elif status in ['FAILED', 'ERROR']:
                error = result.get('error', 'Check failed')
                print(f"   → {error}")
        
        print("=" * 60)
        
        success_rate = (passed_count / total_count) * 100 if total_count > 0 else 0
        
        if success_rate == 100:
            print("🎉 ALL CHECKS PASSED - System ready!")
        elif success_rate >= 80:
            print("⚠️  MOSTLY HEALTHY - System can start with warnings")
        else:
            print("🛑 SYSTEM ISSUES - Review failures before starting")
        
        print(f"📈 Health Score: {passed_count}/{total_count} ({success_rate:.1f}%)")
        print(f"⏱️  Check Duration: {time.time() - self.start_time:.2f}s")
        print("=" * 60)
        print()
        
        return success_rate >= 80  # Allow startup if 80%+ checks pass
    
    def start_main_application(self):
        """Start the main application"""
        
        logger.info("🚀 Starting Bug Triage System...")
        
        try:
            # Use exec to replace current process with main application
            main_script = str(self.project_root / 'main.py')
            os.execv(sys.executable, [sys.executable, main_script])
            
        except Exception as e:
            logger.error(f"Failed to start main application: {e}")
            return False
    
    async def run(self, force_start: bool = False):
        """Main startup workflow"""
        
        self.print_banner()
        self.setup_signal_handlers()
        
        # Run health checks
        logger.info("Running system health checks...")
        health_passed = await self.run_health_checks()
        
        # Generate health report
        report_file = self.create_health_report()
        logger.info(f"Health report saved: {report_file}")
        
        # Print summary and decide on startup
        can_start = self.print_health_summary()
        
        if can_start or force_start:
            if force_start and not can_start:
                logger.warning("⚠️  Force starting despite health check failures!")
            
            self.start_main_application()
        else:
            logger.error("🛑 Cannot start application due to health check failures")
            print("Use --force to override (not recommended for production)")
            sys.exit(1)


def main():
    """Main entry point"""
    
    # Parse simple command line arguments
    force_start = '--force' in sys.argv
    
    startup = ProductionStartup()
    
    try:
        asyncio.run(startup.run(force_start=force_start))
    except KeyboardInterrupt:
        logger.info("Startup interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Startup failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()