#!/usr/bin/env python3
"""
Comprehensive test runner for the bug triage system
"""

import os
import sys
import subprocess
import tempfile
import time
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

class TestRunner:
    """Comprehensive test runner for all components"""
    
    def __init__(self):
        self.test_dir = Path(__file__).parent
        self.project_root = self.test_dir.parent
        self.passed_tests = 0
        self.failed_tests = 0
        self.test_results = []
    
    def run_test_file(self, test_file, description):
        """Run a specific test file"""
        print(f"\\n🧪 {description}")
        print("=" * 60)
        
        try:
            # Try to run with pytest first
            try:
                result = subprocess.run([
                    sys.executable, "-m", "pytest", str(test_file), "-v"
                ], capture_output=True, text=True, timeout=300)
                
                if result.returncode == 0:
                    print("✅ All tests passed")
                    self.passed_tests += 1
                    self.test_results.append((description, "PASSED", ""))
                else:
                    print("❌ Some tests failed")
                    print("STDOUT:", result.stdout[-500:])  # Last 500 chars
                    print("STDERR:", result.stderr[-500:])
                    self.failed_tests += 1
                    self.test_results.append((description, "FAILED", result.stderr))
                    
            except (subprocess.TimeoutExpired, FileNotFoundError):
                # Fallback to direct execution
                print("Falling back to direct execution...")
                result = subprocess.run([
                    sys.executable, str(test_file)
                ], capture_output=True, text=True, timeout=300)
                
                if result.returncode == 0:
                    print("✅ Tests completed successfully")
                    print(result.stdout)
                    self.passed_tests += 1
                    self.test_results.append((description, "PASSED", ""))
                else:
                    print("❌ Tests failed")
                    print("STDOUT:", result.stdout)
                    print("STDERR:", result.stderr)
                    self.failed_tests += 1
                    self.test_results.append((description, "FAILED", result.stderr))
                    
        except Exception as e:
            print(f"❌ Error running test: {e}")
            self.failed_tests += 1
            self.test_results.append((description, "ERROR", str(e)))
    
    def check_dependencies(self):
        """Check if all required dependencies are available"""
        print("🔍 Checking Dependencies")
        print("=" * 30)
        
        dependencies = [
            ("redis", "Redis client"),
            ("ollama", "Ollama LLM client"),
            ("chromadb", "ChromaDB vector database"),
            ("transformers", "Hugging Face transformers (optional)"),
            ("torch", "PyTorch (optional)")
        ]
        
        import importlib
        
        available = []
        missing = []
        
        for dep, description in dependencies:
            try:
                importlib.import_module(dep)
                print(f"✅ {dep}: {description}")
                available.append(dep)
            except ImportError:
                print(f"⚠️  {dep}: {description} (not installed)")
                missing.append(dep)
        
        print(f"\\n📊 Dependencies: {len(available)} available, {len(missing)} missing")
        return len(missing) == 0
    
    def check_services(self):
        """Check if external services are running"""
        print("\\n🔧 Checking External Services")
        print("=" * 35)
        
        services_ok = True
        
        # Check Redis
        try:
            import redis
            client = redis.Redis(host="localhost", port=6379, decode_responses=True)
            client.ping()
            print("✅ Redis: Connection successful")
        except Exception as e:
            print(f"❌ Redis: Connection failed - {e}")
            services_ok = False
        
        # Check Ollama (optional)
        try:
            import ollama
            models = ollama.list()
            print(f"✅ Ollama: Service available with {len(models.get('models', []))} models")
        except Exception as e:
            print(f"⚠️  Ollama: Service check failed - {e}")
            print("   (This is optional for basic tests)")
        
        return services_ok
    
    def run_unit_tests(self):
        """Run all unit tests"""
        unit_tests = [
            (self.test_dir / "test_llm.py", "LLM Interface Tests"),
            (self.test_dir / "test_memory.py", "Memory & Context Tests"),
            (self.test_dir / "test_error_recovery.py", "Error Recovery Tests"),
        ]
        
        for test_file, description in unit_tests:
            if test_file.exists():
                self.run_test_file(test_file, description)
            else:
                print(f"⚠️  Test file not found: {test_file}")
                self.failed_tests += 1
    
    def run_integration_tests(self):
        """Run integration tests"""
        integration_test = self.test_dir / "test_integration.py"
        if integration_test.exists():
            self.run_test_file(integration_test, "Integration Tests")
        else:
            print("⚠️  Integration test file not found")
            self.failed_tests += 1
    
    def run_system_test(self):
        """Run end-to-end system test"""
        system_test = self.project_root / "test_system.py"
        if system_test.exists():
            print("\\n🚀 Running End-to-End System Test")
            print("=" * 40)
            
            try:
                # Run system test with timeout
                result = subprocess.run([
                    sys.executable, str(system_test)
                ], timeout=120, capture_output=True, text=True)
                
                if result.returncode == 0:
                    print("✅ System test passed")
                    print(result.stdout)
                    self.passed_tests += 1
                else:
                    print("❌ System test failed")
                    print("STDOUT:", result.stdout)
                    print("STDERR:", result.stderr)
                    self.failed_tests += 1
                    
            except subprocess.TimeoutExpired:
                print("⏰ System test timed out (may still be running)")
                self.failed_tests += 1
            except Exception as e:
                print(f"❌ Error running system test: {e}")
                self.failed_tests += 1
        else:
            print("⚠️  System test file not found")
    
    def create_test_report(self):
        """Create a comprehensive test report"""
        report_file = self.project_root / "TEST_REPORT.md"
        
        with open(report_file, 'w') as f:
            f.write("# Bug Triage System - Test Report\\n\\n")
            f.write(f"**Generated:** {time.strftime('%Y-%m-%d %H:%M:%S')}\\n\\n")
            
            f.write("## Summary\\n\\n")
            f.write(f"- ✅ Passed: {self.passed_tests}\\n")
            f.write(f"- ❌ Failed: {self.failed_tests}\\n")
            f.write(f"- 📊 Total: {self.passed_tests + self.failed_tests}\\n\\n")
            
            success_rate = (self.passed_tests / (self.passed_tests + self.failed_tests) * 100) if (self.passed_tests + self.failed_tests) > 0 else 0
            f.write(f"**Success Rate:** {success_rate:.1f}%\\n\\n")
            
            f.write("## Test Results\\n\\n")
            for test_name, status, error in self.test_results:
                icon = "✅" if status == "PASSED" else "❌"
                f.write(f"### {icon} {test_name}\\n")
                f.write(f"**Status:** {status}\\n\\n")
                if error:
                    f.write(f"**Error Details:**\\n```\\n{error[:500]}\\n```\\n\\n")
            
            f.write("## Recommendations\\n\\n")
            if self.failed_tests == 0:
                f.write("🎉 All tests passed! The system is ready for production deployment.\\n\\n")
                f.write("### Next Steps:\\n")
                f.write("- Deploy to staging environment\\n")
                f.write("- Run load testing\\n")
                f.write("- Configure monitoring and alerting\\n")
            else:
                f.write("⚠️  Some tests failed. Please address the following issues:\\n\\n")
                for test_name, status, error in self.test_results:
                    if status != "PASSED":
                        f.write(f"- **{test_name}**: {error[:200]}...\\n")
                
                f.write("\\n### Troubleshooting Guide:\\n")
                f.write("1. Check all dependencies are installed\\n")
                f.write("2. Verify Redis and Ollama services are running\\n")
                f.write("3. Review error logs for specific issues\\n")
                f.write("4. Run individual test files for detailed debugging\\n")
        
        print(f"\\n📄 Test report saved to: {report_file}")
        return report_file
    
    def run_all_tests(self):
        """Run the complete test suite"""
        print("🧪 Bug Triage System - Comprehensive Test Suite")
        print("=" * 60)
        
        # Check dependencies and services
        deps_ok = self.check_dependencies()
        services_ok = self.check_services()
        
        if not deps_ok:
            print("\\n⚠️  Missing dependencies. Install with:")
            print("pip install -r requirements.txt")
            return False
        
        if not services_ok:
            print("\\n⚠️  External services not available. Some tests may fail.")
            print("Start Redis with: redis-server")
            print("Start Ollama with: ollama serve")
        
        # Run all test suites
        print("\\n" + "=" * 60)
        print("🏃 Running Test Suite")
        
        self.run_unit_tests()
        self.run_integration_tests()
        
        if services_ok:
            self.run_system_test()
        else:
            print("\\n⏭️  Skipping system test (services not available)")
        
        # Generate report
        print("\\n" + "=" * 60)
        print("📊 Test Results Summary")
        print(f"✅ Passed: {self.passed_tests}")
        print(f"❌ Failed: {self.failed_tests}")
        
        success_rate = (self.passed_tests / (self.passed_tests + self.failed_tests) * 100) if (self.passed_tests + self.failed_tests) > 0 else 0
        print(f"📈 Success Rate: {success_rate:.1f}%")
        
        # Create detailed report
        report_file = self.create_test_report()
        
        if self.failed_tests == 0:
            print("\\n🎉 All tests passed! System is ready for production.")
        else:
            print(f"\\n⚠️  {self.failed_tests} test(s) failed. See {report_file} for details.")
        
        return self.failed_tests == 0

def main():
    """Main test runner entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Bug Triage System Test Runner")
    parser.add_argument("--unit", action="store_true", help="Run only unit tests")
    parser.add_argument("--integration", action="store_true", help="Run only integration tests")
    parser.add_argument("--system", action="store_true", help="Run only system tests")
    parser.add_argument("--check", action="store_true", help="Check dependencies and services only")
    
    args = parser.parse_args()
    
    runner = TestRunner()
    
    if args.check:
        runner.check_dependencies()
        runner.check_services()
        return
    
    if args.unit:
        runner.run_unit_tests()
    elif args.integration:
        runner.run_integration_tests()
    elif args.system:
        runner.run_system_test()
    else:
        # Run all tests
        success = runner.run_all_tests()
        sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()