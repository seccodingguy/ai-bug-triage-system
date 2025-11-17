#!/usr/bin/env python3
"""
Bug Triage System - Python Startup Validator
Advanced validation and health checking with detailed diagnostics
"""

import asyncio
import json
import logging
import os
import sys
import time
import subprocess
import platform
import psutil
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('startup_validation.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("startup-validator")


class ValidationError(Exception):
    """Raised when validation fails"""
    pass


class StartupValidator:
    """
    Comprehensive startup validation for Bug Triage System
    Validates all components before allowing production startup
    """
    
    def __init__(self, project_root: Optional[Path] = None):
        self.project_root = project_root or Path(__file__).parent
        self.validation_results: Dict[str, Any] = {}
        self.start_time = time.time()
        
        # Validation thresholds
        self.min_python_version = (3, 8)
        self.min_memory_mb = 512
        self.min_disk_mb = 100
        self.mcp_timeout = 30
        
    def print_banner(self):
        """Print startup banner"""
        print("=" * 70)
        print("🚀 Bug Triage System - Production Startup Validator")
        print("=" * 70)
        print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Project Root: {self.project_root}")
        print(f"Python: {sys.version}")
        print(f"Platform: {platform.platform()}")
        print("=" * 70)
        print()
    
    def validate_system_requirements(self) -> bool:
        """Validate basic system requirements"""
        logger.info("🔍 Validating system requirements...")
        
        try:
            # Check Python version
            current_version = sys.version_info[:2]
            if current_version < self.min_python_version:
                raise ValidationError(
                    f"Python {self.min_python_version[0]}.{self.min_python_version[1]}+ required. "
                    f"Found: {current_version[0]}.{current_version[1]}"
                )
            
            # Check available memory
            memory_info = psutil.virtual_memory()
            available_mb = memory_info.available / (1024 * 1024)
            if available_mb < self.min_memory_mb:
                raise ValidationError(
                    f"Insufficient memory. Required: {self.min_memory_mb}MB, "
                    f"Available: {available_mb:.0f}MB"
                )
            
            # Check disk space
            disk_usage = psutil.disk_usage(str(self.project_root))
            free_mb = disk_usage.free / (1024 * 1024)
            if free_mb < self.min_disk_mb:
                raise ValidationError(
                    f"Insufficient disk space. Required: {self.min_disk_mb}MB, "
                    f"Available: {free_mb:.0f}MB"
                )
            
            self.validation_results['system'] = {
                'python_version': f"{current_version[0]}.{current_version[1]}",
                'memory_mb': f"{available_mb:.0f}",
                'disk_mb': f"{free_mb:.0f}",
                'status': 'PASSED'
            }
            
            logger.info("✅ System requirements validated")
            return True
            
        except Exception as e:
            logger.error(f"❌ System validation failed: {e}")
            self.validation_results['system'] = {'status': 'FAILED', 'error': str(e)}
            return False
    
    def validate_project_structure(self) -> bool:
        """Validate project file structure"""
        logger.info("🔍 Validating project structure...")
        
        required_files = [
            'main.py',
            'mcp_server.py',
            'requirements.txt',
            'validation/validate_dependencies.py',
            'validation/validate_mcp.py'
        ]
        
        required_dirs = [
            'agents',
            'venv'
        ]
        
        try:
            missing_files = []
            missing_dirs = []
            
            for file_name in required_files:
                file_path = self.project_root / file_name
                if not file_path.exists():
                    missing_files.append(file_name)
            
            for dir_name in required_dirs:
                dir_path = self.project_root / dir_name
                if not dir_path.is_dir():
                    missing_dirs.append(dir_name)
            
            if missing_files or missing_dirs:
                error_msg = []
                if missing_files:
                    error_msg.append(f"Missing files: {', '.join(missing_files)}")
                if missing_dirs:
                    error_msg.append(f"Missing directories: {', '.join(missing_dirs)}")
                raise ValidationError("; ".join(error_msg))
            
            self.validation_results['structure'] = {
                'required_files': len(required_files),
                'required_dirs': len(required_dirs),
                'status': 'PASSED'
            }
            
            logger.info("✅ Project structure validated")
            return True
            
        except Exception as e:
            logger.error(f"❌ Project structure validation failed: {e}")
            self.validation_results['structure'] = {'status': 'FAILED', 'error': str(e)}
            return False
    
    def validate_virtual_environment(self) -> bool:
        """Validate virtual environment setup"""
        logger.info("🔍 Validating virtual environment...")
        
        try:
            venv_path = self.project_root / 'venv'
            
            # Check if virtual environment exists
            if not venv_path.exists():
                raise ValidationError("Virtual environment not found")
            
            # Check for Python executable
            python_exe = venv_path / 'bin' / 'python'
            if not python_exe.exists():
                python_exe = venv_path / 'Scripts' / 'python.exe'  # Windows
                if not python_exe.exists():
                    raise ValidationError("Python executable not found in virtual environment")
            
            # Check if we're currently in the virtual environment
            if not hasattr(sys, 'real_prefix') and not (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
                logger.warning("⚠️  Not running in virtual environment")
            
            self.validation_results['venv'] = {
                'path': str(venv_path),
                'python_executable': str(python_exe),
                'active': hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix),
                'status': 'PASSED'
            }
            
            logger.info("✅ Virtual environment validated")
            return True
            
        except Exception as e:
            logger.error(f"❌ Virtual environment validation failed: {e}")
            self.validation_results['venv'] = {'status': 'FAILED', 'error': str(e)}
            return False
    
    def validate_dependencies(self) -> bool:
        """Validate Python dependencies"""
        logger.info("🔍 Validating Python dependencies...")
        
        try:
            # Run dependency validation script
            result = subprocess.run(
                [sys.executable, str(self.project_root / 'validation' / 'validate_dependencies.py')],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                raise ValidationError(f"Dependency validation failed: {result.stderr}")
            
            self.validation_results['dependencies'] = {
                'validation_script': 'validate_dependencies.py',
                'status': 'PASSED'
            }
            
            logger.info("✅ Dependencies validated")
            return True
            
        except subprocess.TimeoutExpired:
            logger.error("❌ Dependency validation timed out")
            self.validation_results['dependencies'] = {'status': 'FAILED', 'error': 'Timeout'}
            return False
        except Exception as e:
            logger.error(f"❌ Dependency validation failed: {e}")
            self.validation_results['dependencies'] = {'status': 'FAILED', 'error': str(e)}
            return False
    
    async def validate_mcp_server(self) -> bool:
        """Validate MCP server functionality"""
        logger.info("🔍 Validating MCP server...")
        
        try:
            # Run MCP validation script
            result = subprocess.run(
                [sys.executable, str(self.project_root / 'validation' / 'validate_mcp.py')],
                capture_output=True,
                text=True,
                timeout=self.mcp_timeout
            )
            
            if result.returncode != 0:
                raise ValidationError(f"MCP validation failed: {result.stderr}")
            
            self.validation_results['mcp'] = {
                'validation_script': 'validate_mcp.py',
                'timeout': self.mcp_timeout,
                'status': 'PASSED'
            }
            
            logger.info("✅ MCP server validated")
            return True
            
        except subprocess.TimeoutExpired:
            logger.error("❌ MCP server validation timed out")
            self.validation_results['mcp'] = {'status': 'FAILED', 'error': 'Timeout'}
            return False
        except Exception as e:
            logger.error(f"❌ MCP server validation failed: {e}")
            self.validation_results['mcp'] = {'status': 'FAILED', 'error': str(e)}
            return False
    
    async def validate_agent_system(self) -> bool:
        """Validate agent system functionality"""
        logger.info("🔍 Validating agent system...")
        
        try:
            from agents import create_bug_triage_agents
            
            # Create agents with fallback mode
            agents = create_bug_triage_agents(disable_llm=True)
            
            # Test each agent with sample data
            test_data = {
                'title': 'Test Bug Report',
                'description': 'This is a test bug report for validation purposes',
                'tags': ['test', 'validation'],
                'environment': 'test'
            }
            
            agent_results = {}
            
            # Test preprocessing
            preprocessed = await agents['preprocessor'].process(test_data)
            if 'cleaned_title' not in preprocessed:
                raise ValidationError("Preprocessor validation failed")
            agent_results['preprocessor'] = 'PASSED'
            
            # Test feature extraction
            features = await agents['feature_extractor'].process(preprocessed)
            if 'complexity_score' not in features:
                raise ValidationError("Feature extractor validation failed")
            agent_results['feature_extractor'] = 'PASSED'
            
            # Test severity prediction
            severity = await agents['severity_predictor'].process(features)
            if 'severity' not in severity:
                raise ValidationError("Severity predictor validation failed")
            agent_results['severity_predictor'] = 'PASSED'
            
            # Test engineer matching
            assignment = await agents['engineer_matcher'].process(severity)
            if 'assigned_engineer' not in assignment:
                raise ValidationError("Engineer matcher validation failed")
            agent_results['engineer_matcher'] = 'PASSED'
            
            self.validation_results['agents'] = {
                'total_agents': len(agents),
                'agent_results': agent_results,
                'status': 'PASSED'
            }
            
            logger.info("✅ Agent system validated")
            return True
            
        except Exception as e:
            logger.error(f"❌ Agent system validation failed: {e}")
            self.validation_results['agents'] = {'status': 'FAILED', 'error': str(e)}
            return False
    
    def generate_validation_report(self) -> str:
        """Generate comprehensive validation report"""
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'validation_duration': f"{time.time() - self.start_time:.2f}s",
            'project_root': str(self.project_root),
            'python_version': sys.version,
            'platform': platform.platform(),
            'results': self.validation_results,
            'overall_status': 'PASSED' if all(
                result.get('status') == 'PASSED' 
                for result in self.validation_results.values()
            ) else 'FAILED'
        }
        
        # Save report to file
        report_file = self.project_root / 'validation_report.json'
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"📊 Validation report saved: {report_file}")
        return str(report_file)
    
    def print_summary(self):
        """Print validation summary"""
        print("\n" + "=" * 70)
        print("📊 VALIDATION SUMMARY")
        print("=" * 70)
        
        passed_count = 0
        total_count = len(self.validation_results)
        
        for component, result in self.validation_results.items():
            status = result.get('status', 'UNKNOWN')
            icon = "✅" if status == 'PASSED' else "❌"
            print(f"{icon} {component.upper()}: {status}")
            
            if status == 'PASSED':
                passed_count += 1
            elif status == 'FAILED':
                error = result.get('error', 'Unknown error')
                print(f"   Error: {error}")
        
        print("=" * 70)
        overall_status = "PASSED" if passed_count == total_count else "FAILED"
        status_icon = "🎉" if overall_status == "PASSED" else "💥"
        
        print(f"{status_icon} OVERALL STATUS: {overall_status}")
        print(f"📈 Success Rate: {passed_count}/{total_count} ({passed_count/total_count*100:.1f}%)")
        print(f"⏱️  Total Time: {time.time() - self.start_time:.2f}s")
        print("=" * 70)
        
        if overall_status == "PASSED":
            print("🚀 System is ready for production!")
        else:
            print("🛑 System is NOT ready for production. Fix issues above.")
        
        print()
    
    async def run_full_validation(self) -> bool:
        """Run complete validation suite"""
        
        self.print_banner()
        
        validation_steps = [
            ("System Requirements", self.validate_system_requirements),
            ("Project Structure", self.validate_project_structure),
            ("Virtual Environment", self.validate_virtual_environment),
            ("Dependencies", self.validate_dependencies),
            ("MCP Server", self.validate_mcp_server),
            ("Agent System", self.validate_agent_system),
        ]
        
        all_passed = True
        
        for step_name, step_func in validation_steps:
            logger.info(f"Running validation step: {step_name}")
            try:
                if asyncio.iscoroutinefunction(step_func):
                    success = await step_func()
                else:
                    success = step_func()
                
                if not success:
                    all_passed = False
                    
            except Exception as e:
                logger.error(f"Validation step '{step_name}' failed with exception: {e}")
                all_passed = False
        
        # Generate report and summary
        self.generate_validation_report()
        self.print_summary()
        
        return all_passed


async def main():
    """Main startup validation entry point"""
    
    validator = StartupValidator()
    
    try:
        success = await validator.run_full_validation()
        
        if success:
            if len(sys.argv) > 1 and sys.argv[1] == '--start':
                logger.info("🚀 Starting main application...")
                os.execv(sys.executable, [sys.executable, str(validator.project_root / 'main.py')])
            else:
                print("To start the application:")
                print("  python startup_validator.py --start")
                print("Or manually:")
                print("  python main.py")
        else:
            logger.error("🛑 Validation failed. Cannot start application.")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("Validation interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Validation failed with unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())