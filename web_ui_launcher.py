#!/usr/bin/env python3
"""
Bug Triage System - Unified Python Launcher

This launcher consolidates functionality from multiple startup scripts:
- System requirements validation (Python, pip, git)
- Virtual environment verification
- Dependency validation (via validation/validate_dependencies.py)
- MCP configuration validation (via validation/validate_mcp.py)  
- Service health checks (Ollama, Redis, MCP Server)
- Agent system health check
- System report generation
- Automatic MCP server startup
- Streamlit web UI launch
- Graceful shutdown handling

Usage:
    python3 web_ui_launcher.py              # Normal startup
    python3 web_ui_launcher.py --validate   # Run validation only
    python3 web_ui_launcher.py --report     # Generate system report only
"""

import sys
import os
import subprocess
import time
from pathlib import Path
import logging
import datetime

# Configure logging
log_dir = Path(__file__).parent / 'logs'
log_dir.mkdir(exist_ok=True)
log_file = log_dir / 'web_ui_launcher.log'

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, mode='a'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Global state for cleanup
mcp_process = None
streamlit_process = None

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version.split()[0]}")
    logger.info(f"Python version check passed: {sys.version.split()[0]}")
    return True

def check_virtual_environment():
    """Check if we're in a virtual environment and activate if needed."""
    venv_path = Path(__file__).parent / 'venv'
    dot_venv_path = Path(__file__).parent / '.venv'
    
    if os.environ.get('VIRTUAL_ENV'):
        print(f"✅ Virtual environment active: {os.environ['VIRTUAL_ENV']}")
        return True
    elif dot_venv_path.exists():
        print(f"⚠️  Virtual environment found but not active: {dot_venv_path}")
        print("   Please activate: source .venv/bin/activate")
        return False
    elif venv_path.exists():
        print(f"⚠️  Virtual environment found but not active: {venv_path}")
        print("   Please activate: source venv/bin/activate")
        return False
    else:
        print("⚠️  No virtual environment detected")
        print("   Consider creating one: python3 -m venv .venv && source .venv/bin/activate")
        return False

def check_dependencies():
    """Check if required dependencies are installed."""
    import importlib
    
    required_packages = [
        'streamlit', 'httpx', 'pydantic', 'plotly', 'pandas'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            importlib.import_module(package)
            print(f"✅ {package} is installed")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package} is missing")
    
    if missing_packages:
        print(f"\n⚠️  Missing packages: {', '.join(missing_packages)}")
        print("\n📦 To install dependencies:")
        print("   • Activate venv: source venv/bin/activate")
        print("   • Install: pip install -r requirements.txt")
        print("\n💡 The web UI requires these packages to function properly.")
        
        response = input("\n🤔 Continue anyway? Some features may not work (y/N): ").lower().strip()
        if response not in ['y', 'yes']:
            return False
    
    return True

def check_ollama_service():
    """Check if Ollama service is running."""
    try:
        import requests
        response = requests.get('http://localhost:11434/api/tags', timeout=2)
        if response.status_code == 200:
            print("✅ Ollama service is running")
            logger.info("Ollama service detected")
            return True
    except Exception:
        pass
    
    print("⚠️  Ollama service not detected (optional)")
    print("   To install: curl -fsSL https://ollama.ai/install.sh | sh")
    print("   To start: ollama serve")
    logger.warning("Ollama service not available")
    return False

def check_redis_service():
    """Check if Redis service is running."""
    try:
        import redis
        r = redis.Redis(host='localhost', port=6379, socket_timeout=1)
        r.ping()
        print("✅ Redis service is running")
        logger.info("Redis service detected")
        return True
    except Exception:
        print("⚠️  Redis service not detected (optional)")
        print("   To install: sudo apt-get install redis-server")
        print("   To start: sudo systemctl start redis")
        logger.warning("Redis service not available")
        return False

def check_system_requirements():
    """Validate system requirements match startup.sh checks."""
    print("\n🔍 System Requirements Check:")
    requirements_ok = True
    
    # Check Python version (already done but report it)
    python_version = sys.version_info
    if python_version >= (3, 8):
        print(f"✅ Python {python_version.major}.{python_version.minor}.{python_version.micro}")
    else:
        print(f"❌ Python {python_version.major}.{python_version.minor} (requires 3.8+)")
        requirements_ok = False
    
    # Check git
    try:
        result = subprocess.run(['git', '--version'], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            version = result.stdout.strip()
            print(f"✅ {version}")
        else:
            print("⚠️  Git not found (recommended for version control)")
    except Exception:
        print("⚠️  Git not found (recommended for version control)")
    
    # Check pip
    try:
        result = subprocess.run([sys.executable, '-m', 'pip', '--version'], 
                              capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            version = result.stdout.strip().split()[1]
            print(f"✅ pip {version}")
        else:
            print("❌ pip not available")
            requirements_ok = False
    except Exception as e:
        print(f"❌ pip check failed: {e}")
        requirements_ok = False
    
    return requirements_ok

def validate_dependencies():
    """Run validate_dependencies.py script."""
    script_path = Path(__file__).parent / 'validation' / 'validate_dependencies.py'
    
    if not script_path.exists():
        logger.warning(f"Dependency validation script not found: {script_path}")
        return True  # Don't fail if script is missing
    
    try:
        print("\n📦 Validating dependencies...")
        result = subprocess.run([sys.executable, str(script_path)],
                              capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ All dependencies validated")
            logger.info("Dependency validation passed")
            return True
        else:
            print(f"⚠️  Dependency validation issues detected:")
            if result.stderr:
                print(f"   {result.stderr[:200]}")
            logger.warning(f"Dependency validation failed: {result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        print("⚠️  Dependency validation timed out")
        logger.warning("Dependency validation timed out")
        return False
    except Exception as e:
        print(f"⚠️  Dependency validation error: {e}")
        logger.warning(f"Dependency validation error: {e}")
        return False

def validate_mcp():
    """Run validate_mcp.py script."""
    script_path = Path(__file__).parent / 'validation' / 'validate_mcp.py'
    
    if not script_path.exists():
        logger.warning(f"MCP validation script not found: {script_path}")
        return True  # Don't fail if script is missing
    
    try:
        print("\n🔌 Validating MCP configuration...")
        result = subprocess.run([sys.executable, str(script_path)],
                              capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ MCP configuration validated")
            logger.info("MCP validation passed")
            return True
        else:
            print(f"⚠️  MCP validation issues detected:")
            if result.stderr:
                print(f"   {result.stderr[:200]}")
            logger.warning(f"MCP validation failed: {result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        print("⚠️  MCP validation timed out")
        logger.warning("MCP validation timed out")
        return False
    except Exception as e:
        print(f"⚠️  MCP validation error: {e}")
        logger.warning(f"MCP validation error: {e}")
        return False

def perform_health_check():
    """Perform agent system health check similar to startup.sh."""
    print("\n🏥 Agent System Health Check:")
    
    try:
        # Import and test agent creation
        from agents.factory import create_bug_triage_agents
        
        print("   Testing agent initialization...")
        agents = create_bug_triage_agents()
        
        if agents and len(agents) > 0:
            print(f"✅ Agent system operational ({len(agents)} agents initialized)")
            logger.info(f"Health check passed: {len(agents)} agents created")
            return True
        else:
            print("⚠️  Agent system initialized but no agents created")
            logger.warning("Health check: No agents created")
            return False
            
    except Exception as e:
        print(f"❌ Agent system health check failed: {e}")
        logger.error(f"Health check failed: {e}")
        return False

def generate_system_report(report_path=None):
    """Generate comprehensive system report similar to startup.sh."""
    if report_path is None:
        report_path = Path(__file__).parent / 'logs' / 'startup_report.txt'
    
    # Ensure logs directory exists
    report_path.parent.mkdir(exist_ok=True)
    
    try:
        with open(report_path, 'w') as f:
            f.write("=" * 60 + "\n")
            f.write("Bug Triage System - Startup Report\n")
            f.write(f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 60 + "\n\n")
            
            # Python information
            f.write("Python Environment:\n")
            f.write(f"  Version: {sys.version}\n")
            f.write(f"  Executable: {sys.executable}\n")
            f.write(f"  Virtual Env: {os.environ.get('VIRTUAL_ENV', 'None')}\n\n")
            
            # System information
            f.write("System Information:\n")
            f.write(f"  Platform: {sys.platform}\n")
            f.write(f"  Working Directory: {os.getcwd()}\n")
            f.write(f"  Project Root: {Path(__file__).parent}\n\n")
            
            # Service status
            f.write("Service Status:\n")
            f.write(f"  MCP Server: {'Running' if check_mcp_server() else 'Not Running'}\n")
            f.write(f"  Ollama: {'Available' if check_ollama_service() else 'Not Available'}\n")
            f.write(f"  Redis: {'Available' if check_redis_service() else 'Not Available'}\n\n")
            
            # Dependencies
            f.write("Key Dependencies:\n")
            try:
                result = subprocess.run([sys.executable, '-m', 'pip', 'list'],
                                      capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    f.write(result.stdout)
                else:
                    f.write("  Unable to list dependencies\n")
            except Exception as e:
                f.write(f"  Error listing dependencies: {e}\n")
            
            f.write("\n" + "=" * 60 + "\n")
        
        print(f"📊 System report generated: {report_path}")
        logger.info(f"System report generated: {report_path}")
        return True
        
    except Exception as e:
        print(f"⚠️  Failed to generate system report: {e}")
        logger.error(f"Failed to generate system report: {e}")
        return False

def check_mcp_server():
    """Check if MCP server is running and start if needed."""
    try:
        # Check if MCP server process is running
        result = subprocess.run(['pgrep', '-f', 'mcp_server.py'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ MCP server is running")
            return True
        else:
            print("⚠️  MCP server not running - starting it...")
            # Start MCP server in background with proper virtual environment
            mcp_path = Path(__file__).parent / 'mcp_server.py'
            if mcp_path.exists():
                # Use the virtual environment Python if available
                venv_python = None
                dot_venv_python = Path(__file__).parent / '.venv' / 'bin' / 'python'
                venv_python_path = Path(__file__).parent / 'venv' / 'bin' / 'python'
                
                if dot_venv_python.exists():
                    venv_python = str(dot_venv_python)
                elif venv_python_path.exists():
                    venv_python = str(venv_python_path)
                else:
                    venv_python = sys.executable
                
                print(f"   Using Python: {venv_python}")
                
                # Start MCP server process
                process = subprocess.Popen(
                    [venv_python, str(mcp_path)], 
                    stdout=subprocess.DEVNULL, 
                    stderr=subprocess.PIPE,
                    cwd=str(Path(__file__).parent),
                    env=dict(os.environ, PYTHONPATH=str(Path(__file__).parent))
                )
                
                # Give it a moment to start
                time.sleep(3)
                
                # Check if it's running by verifying the process and pgrep
                if process.poll() is None:
                    # Double-check with pgrep after a short delay
                    time.sleep(1)
                    verify_result = subprocess.run(['pgrep', '-f', 'mcp_server.py'], 
                                                 capture_output=True, text=True)
                    if verify_result.returncode == 0:
                        print("✅ MCP server started successfully")
                        return True
                    else:
                        # Process is running but pgrep doesn't find it yet, give it more time
                        print("   ⏳ MCP server initializing...")
                        time.sleep(2)
                        verify_result = subprocess.run(['pgrep', '-f', 'mcp_server.py'], 
                                                     capture_output=True, text=True)
                        if verify_result.returncode == 0:
                            print("✅ MCP server started successfully")
                            return True
                
                # If we reach here, startup failed
                stderr_output = ""
                if process.stderr:
                    try:
                        stderr_output = process.stderr.read().decode()
                    except:
                        pass
                # Don't treat initialization output as an error
                if stderr_output and "Starting MCP Bug Triage Server" not in stderr_output:
                    print(f"❌ MCP server failed to start: {stderr_output[:200]}")
                else:
                    print("⚠️  MCP server may still be starting...")
                return False
            else:
                print(f"❌ MCP server file not found: {mcp_path}")
                return False
    except Exception as e:
        print(f"❌ Error checking MCP server: {e}")
        return False

def setup_web_ui_directory():
    """Ensure web UI directory structure exists."""
    web_ui_path = Path(__file__).parent / 'web_ui'
    
    if not web_ui_path.exists():
        print(f"❌ Web UI directory not found: {web_ui_path}")
        return False
    
    # Check for main.py
    main_py = web_ui_path / 'main.py'
    if not main_py.exists():
        print(f"❌ Main application file not found: {main_py}")
        return False
    
    # Create config directory if it doesn't exist
    config_dir = web_ui_path / 'config'
    config_dir.mkdir(exist_ok=True)
    
    print("✅ Web UI directory structure verified")
    return True

def start_streamlit():
    """Start the Streamlit application."""
    web_ui_path = Path(__file__).parent / 'web_ui'
    main_py = web_ui_path / 'main.py'
    
    print("\n🚀 Starting Bug Triage System Web UI...")
    print("   URL: http://localhost:8501")
    print("   Press Ctrl+C to stop")
    print("-" * 50)
    
    try:
        # Stay in project root directory for proper imports
        project_root = Path(__file__).parent
        
        # Start Streamlit with proper environment
        env = os.environ.copy()
        env['PYTHONPATH'] = str(project_root)
        
        subprocess.run([
            sys.executable, '-m', 'streamlit', 'run',
            str(main_py),
            '--server.headless', 'true',
            '--server.address', '0.0.0.0',
            '--server.port', '8501',
            '--theme.base', 'light',
            '--logger.level', 'info'
        ], cwd=str(project_root), env=env)
        
    except KeyboardInterrupt:
        print("\n\n👋 Bug Triage System Web UI stopped")
    except Exception as e:
        print(f"\n❌ Error starting application: {e}")
        return False
    
    return True

def cleanup_processes():
    """Clean up any processes we started."""
    try:
        # Kill any MCP server processes we might have started
        subprocess.run(['pkill', '-f', 'mcp_server.py'], 
                      capture_output=True)
    except:
        pass

def signal_handler(signum, frame):
    """Handle shutdown signals."""
    print("\n🛑 Shutting down Bug Triage System...")
    cleanup_processes()
    print("👋 Bug Triage System stopped")
    sys.exit(0)

def main():
    """Main launcher function."""
    import signal
    
    # Parse command-line arguments
    args = sys.argv[1:]
    validate_only = '--validate' in args
    report_only = '--report' in args
    
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print("🐛 Bug Triage System - Web UI Launcher")
    print("=" * 50)
    print(f"📁 Project directory: {Path(__file__).parent}")
    
    # Generate system report if requested
    if report_only:
        print("\n📊 Generating system report...")
        success = generate_system_report()
        sys.exit(0 if success else 1)
    
    # System requirements check
    if not check_system_requirements():
        print("\n❌ System requirements check failed")
        sys.exit(1)
    
    # Python version check
    if not check_python_version():
        sys.exit(1)
    
    # Virtual environment check
    venv_ok = check_virtual_environment()
    if not venv_ok:
        print("\n❌ Virtual environment check failed")
        print("Please activate virtual environment:")
        if (Path(__file__).parent / '.venv').exists():
            print("   source .venv/bin/activate")
        elif (Path(__file__).parent / 'venv').exists():
            print("   source venv/bin/activate")
        else:
            print("   python3 -m venv .venv && source .venv/bin/activate")
        sys.exit(1)
    
    # Dependency check
    if not check_dependencies():
        print("\n❌ Dependency check failed")
        print("Please run: pip install -r requirements.txt")
        sys.exit(1)
    
    # Dependency validation (via script)
    deps_validated = validate_dependencies()
    
    # MCP validation (via script)
    mcp_validated = validate_mcp()
    
    # Web UI directory check
    if not setup_web_ui_directory():
        sys.exit(1)
    
    print("\n✅ Core system checks passed!")
    
    # Service checks
    print("\n🔧 Service Setup:")
    mcp_running = check_mcp_server()
    ollama_running = check_ollama_service()
    redis_running = check_redis_service()
    
    # Agent health check
    health_ok = perform_health_check()
    
    # Show comprehensive status
    print("\n📊 System Status:")
    print(f"   • Dependencies: {'✅ Validated' if deps_validated else '⚠️  Issues Detected'}")
    print(f"   • MCP Config: {'✅ Validated' if mcp_validated else '⚠️  Issues Detected'}")
    print(f"   • MCP Server: {'✅ Running' if mcp_running else '❌ Not Running'}")
    print(f"   • Agent System: {'✅ Operational' if health_ok else '⚠️  Issues Detected'}")
    print(f"   • Ollama: {'✅ Available' if ollama_running else '⚠️  Optional'}")
    print(f"   • Redis: {'✅ Available' if redis_running else '⚠️  Optional'}")
    
    # If validation only, exit here
    if validate_only:
        print("\n✅ Validation complete!")
        # Generate report for validation run
        generate_system_report()
        sys.exit(0)
    
    # Warn about critical issues
    if not mcp_running:
        print("\n⚠️  MCP Server Issues:")
        print("   • MCP server is required for full functionality")
        print("   • Some features may be limited without it")
        print("   • The launcher attempted to start it automatically")
    
    if not health_ok:
        print("\n⚠️  Agent System Issues:")
        print("   • Agent initialization encountered problems")
        print("   • Bug analysis features may be limited")
    
    # Recommendations for optional services
    if not ollama_running and not redis_running:
        print("\n💡 Optional Service Recommendations:")
        print("   • Install Ollama for AI-powered bug analysis")
        print("   • Install Redis for better performance and caching")
    elif not ollama_running:
        print("\n💡 Consider installing Ollama for AI-powered bug analysis")
    elif not redis_running:
        print("\n💡 Consider installing Redis for better performance and caching")
    
    # Start the web UI
    print("\n" + "=" * 50)
    print("🚀 Starting Web UI...")
    
    try:
        success = start_streamlit()
        if not success:
            print("❌ Failed to start Web UI")
            cleanup_processes()
            sys.exit(1)
    except KeyboardInterrupt:
        signal_handler(signal.SIGINT, None)
    except Exception as e:
        print(f"\n❌ Error starting Web UI: {e}")
        logger.error(f"Startup error: {e}")
        cleanup_processes()
        sys.exit(1)

if __name__ == "__main__":
    main()