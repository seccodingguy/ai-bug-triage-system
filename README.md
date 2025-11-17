# 🐛 Bug Triage System - Production Ready MCP Implementation

A comprehensive, production-ready bug triage system that uses **Model Context Protocol (MCP)** for standardized AI tool integration, with robust fallback mechanisms and enterprise-grade reliability.

## 🚀 What's New in MCP Edition

### **Model Context Protocol Integration**
- **Standardized tool definitions** for bug triage operations
- **Interoperable MCP server** with well-defined capabilities
- **Resource management** for configuration, templates, and logs
- **Client-server architecture** enabling distributed processing

### **Enhanced Architecture**
- **MCP Server**: Provides standardized bug triage tools
- **MCP Client**: Orchestrates workflows using MCP tools
- **Fallback Agents**: Lightweight agents for offline operation
- **Redis Streams**: Message-driven workflow coordination

## 🌟 Web UI Interface

**NEW**: Comprehensive Streamlit-based web interface with:
- 💬 **Chat Assistant** with natural language processing
- 🐛 **Bug Report Management** with AI-powered analysis  
- 📊 **Dashboard** with real-time monitoring and analytics
- ⚙️ **Configuration Management** for all system integrations

**Quick Start**: `python web_ui_launcher.py` → http://localhost:8501

📚 **Documentation**: See [WEB_UI_SETUP_GUIDE.md](WEB_UI_SETUP_GUIDE.md) for detailed setup instructions and [WEB_UI_QUICK_REFERENCE.md](WEB_UI_QUICK_REFERENCE.md) for feature reference.

## Architecture Overview

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Web UI        │───▶│   MCP Client    │───▶│   MCP Server    │
│  (Streamlit)    │    │  (Orchestrator) │    │ (Tool Provider) │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Chat Interface  │    │ Workflow State  │    │  Bug Analysis   │
│   & Dashboard   │    │   Management    │    │     Tools       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### **MCP Tools Available**
1. **`preprocess_bug_report`** → Clean and normalize raw bug reports
2. **`extract_features`** → Extract technical entities and complexity metrics
3. **`predict_severity`** → Determine severity and priority levels
4. **`match_engineer`** → Assign to appropriate engineer
5. **`store_bug_report`** → Persist analysis results
6. **`query_similar_bugs`** → Find similar historical bugs
7. **`get_bug_status`** → Retrieve bug information

### **MCP Resources Available**
- **Agent Configuration** (`bug-triage://config/agents`)
- **LLM Prompts** (`bug-triage://templates/prompts`)
- **System Statistics** (`bug-triage://stats/system`)
- **Error Logs** (`bug-triage://logs/errors`)

## Key Features

### 🤖 **MCP-Powered Workflow**
- **Standardized tool interface** using Model Context Protocol
- **Distributed processing** with client-server architecture
- **Resource management** for configuration and monitoring
- **Capability advertisement** for dynamic tool discovery

### 🧠 **Advanced Memory Systems**
- **ChromaDB vector search** for bug similarity analysis
- **SQLite persistence** for structured data storage
- **Contextual retrieval** using MCP resource protocol

### 📊 **Production-Ready Features**
- **Circuit breaker protection** for external service calls
- **Comprehensive error recovery** with exponential backoff
- **Graceful fallbacks** when MCP services unavailable
- **Performance monitoring** and metrics collection

### 🔧 **Flexible Deployment**
- **Multiple operation modes**: Interactive, listener, single-shot
- **Containerization ready** with Docker support
- **Horizontal scaling** with Redis consumer groups
- **Development tools** for testing and debugging

## Quick Start

### 1. Setup Environment
```bash
# Clone and setup
git clone <repository-url>
cd bug_triage

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Choose Your Launcher

The system provides **three startup scripts** for different use cases:

#### **🚀 `web_ui_launcher.py` - Web UI Launcher** (⭐ **RECOMMENDED**)

**Best for**: Running the Streamlit Web UI interface

```bash
# Normal startup with all checks
python3 web_ui_launcher.py

# Validation only (no startup)
python3 web_ui_launcher.py --validate

# Generate system report only
python3 web_ui_launcher.py --report
```

**Features**:
- ✅ User-friendly with clear status messages
- ✅ System requirements validation (Python, git, pip)
- ✅ Virtual environment detection with guidance
- ✅ Dependency validation (via `validation/validate_dependencies.py`)
- ✅ MCP validation (via `validation/validate_mcp.py`)
- ✅ Service health checks (Ollama, Redis, MCP)
- ✅ **Automatic MCP server startup** if not running
- ✅ Agent system health check
- ✅ System report generation (`logs/startup_report.txt`)
- ✅ Graceful shutdown handling
- ✅ Cross-platform compatible

**What it starts**: Streamlit Web UI at http://localhost:8501

**Runtime**: ~2-4s (Medium speed, comprehensive checks)

---

#### **⚡ `start.py` - Production Health Check Launcher**

**Best for**: Fast production startup of the backend (`main.py`)

```bash
# Normal startup with health checks
python3 start.py

# Force start despite health failures
python3 start.py --force
```

**Features**:
- ⚡ **Fastest** startup (~0.2s typical)
- ✅ Critical file validation
- ✅ Virtual environment check
- ✅ Python import validation
- ✅ Agent system testing (with async test)
- ✅ Basic MCP server syntax check
- ✅ Generates `health_report.json`
- ✅ Process replacement (uses `os.execv`)

**What it starts**: Backend `main.py` (not the Web UI)

**Runtime**: ~0.2s (Fastest, essential checks only)

---

#### **🔍 `startup_validator.py` - Comprehensive Validator**

**Best for**: Pre-production validation, troubleshooting, CI/CD

```bash
# Validation only
python3 startup_validator.py

# Validate and start main.py
python3 startup_validator.py --start
```

**Features**:
- 🔍 **Most thorough** validation (4-6s typical)
- ✅ System requirements (Python version, memory, disk space using `psutil`)
- ✅ Project structure validation
- ✅ Virtual environment validation
- ✅ Dependency validation (via `validation/validate_dependencies.py`)
- ✅ MCP validation (via `validation/validate_mcp.py`)
- ✅ **Full agent system testing** (all 4 agents with sample data)
- ✅ Generates `validation_report.json`
- ✅ Detailed diagnostics and system metrics

**What it starts**: With `--start` flag, launches `main.py`

**Runtime**: ~4-6s (Slowest, exhaustive checks)

---

### Launcher Comparison

| Feature | web_ui_launcher.py | start.py | startup_validator.py |
|---------|-------------------|----------|---------------------|
| **Primary Use** | Web UI | Production Backend | Validation/Testing |
| **Speed** | Medium (2-4s) | Fast (0.2s) | Slow (4-6s) |
| **Starts** | Streamlit Web UI | main.py | main.py (--start) |
| **Service Checks** | ✅ Yes | ❌ No | ❌ No |
| **Auto MCP Start** | ✅ Yes | ❌ No | ❌ No |
| **System Metrics** | ❌ No | ❌ No | ✅ Yes (psutil) |
| **Validation Scripts** | ✅ Yes | ❌ No | ✅ Yes |
| **CLI Arguments** | --validate, --report | --force | --start |
| **User Guidance** | User-friendly | Minimal | Technical |
| **Best For** | Interactive use | Docker/systemd | CI/CD, debugging |

📚 **Detailed Documentation**: See [STARTUP_GUIDE.md](STARTUP_GUIDE.md) for complete startup documentation, troubleshooting tips, Docker/Kubernetes integration examples, and performance benchmarks.

### 3. Run the Web UI (Recommended)

#### **Web UI Launcher** ⭐ **RECOMMENDED**
```bash
# Activate virtual environment first
source .venv/bin/activate  # or source venv/bin/activate

# Start with enhanced launcher
python web_ui_launcher.py
```
- Comprehensive system validation
- Automatic MCP server startup
- Clean shutdown handling
- Service status monitoring

#### **Direct Streamlit** (manual setup)
```bash
source .venv/bin/activate
python mcp_server.py &
streamlit run web_ui/main.py
```

### 3. Run Command Line Interface

#### **Interactive Mode**
```bash
./start.sh interactive
```
Provides a CLI interface for processing individual bugs and exploring system capabilities.

#### **Redis Stream Listener** (Production)
```bash
./start.sh listener
```
Continuously processes bug reports from Redis streams.

#### **Test Mode**
```bash
./start.sh test
```
Processes a sample bug report to verify system functionality.

#### **Single Bug Processing**
```bash
./start.sh single '{"title":"Database Error","description":"Connection timeout","tags":["database"]}'
```

### 4. Testing & Validation

#### **MCP Integration Test**
```bash
python tests/test_mcp_connection.py
```
Comprehensive end-to-end testing of MCP server connection and all bug processing tools.

#### **Connection Test**
```bash
python tests/test_mcp_connection.py
```
Quick MCP server connectivity verification.

### 5. Send Bug Reports

Add bugs to the Redis stream:
```bash
redis-cli xadd bug_reports * \
  title "Application crashes on startup" \
  description "NullPointerException in UserService" \
  tags '["java","crash","startup"]' \
  environment "production"
```

## MCP Configuration

### Server Configuration (`mcp_config.json`)
```json
{
  "mcpServers": {
    "bug-triage": {
      "command": "python3",
      "args": ["mcp_servers/bug_triage_server.py"],
      "env": {
        "REDIS_URL": "redis://localhost:6379",
        "OLLAMA_HOST": "http://localhost:11434"
      }
    }
  }
}
```

### Tool Usage Examples

**Python Client:**
```python
from mcp_client import BugTriageWorkflow

workflow = BugTriageWorkflow()
await workflow.initialize_mcp_session()

# Process a bug report
bug_data = {
    "title": "Database connection timeout",
    "description": "App fails to connect after 30s",
    "tags": ["database", "timeout"]
}

result = await workflow.process_bug_report(bug_data)
print(f"Bug {result['bug_id']} assigned to {result['summary']['assigned_engineer']}")
```

**Direct MCP Tool Call:**
```python
# Call individual MCP tools
severity_result = await session.call_tool(
    "predict_severity",
    {"features": extracted_features}
)
```

## Development & Testing

### Run MCP Tests
```bash
python3 tests/test_mcp.py
```

### Core System Validation  
```bash
python3 test_core_validation.py
```

### Comprehensive Test Suite
```bash
python3 tests/run_tests.py
```

## Directory Structure

```
bug_triage/
├── mcp_servers/           # MCP server implementations
│   └── bug_triage_server.py
├── mcp_client.py          # MCP client and workflow orchestrator  
├── main.py                # Main entry point
├── agents/                # MCP-compatible agents
│   └── mcp_agents.py
├── legacy/                # Previous implementation
├── memory/                # Memory and context management
├── utils/                 # Error recovery and utilities
├── tests/                 # Comprehensive test suite
├── mcp_config.json        # MCP server configuration
├── setup.sh               # Environment setup script
└── start.sh               # System startup script
```

## Environment Variables

```bash
# Core services
REDIS_URL=redis://localhost:6379
OLLAMA_HOST=http://localhost:11434

# Database paths  
CHROMADB_PATH=./data/chromadb
SQLITE_PATH=./data/issues.db

# MCP settings
MCP_SERVER_LOG_LEVEL=INFO
```

## Monitoring & Observability

### System Statistics
Access via MCP resource: `bug-triage://stats/system`

### Error Logs
Access via MCP resource: `bug-triage://logs/errors`

### Redis Monitoring
```bash
# View stream activity
redis-cli xinfo stream bug_reports

# Monitor real-time activity  
redis-cli monitor
```

## Deployment Options

### **Local Development**
```bash
./start.sh interactive  # For development and testing
```

### **Production Server**
```bash
./start.sh listener      # Continuous processing
```

### **Container Deployment**
```dockerfile
FROM python:3.11-slim
COPY . /app
WORKDIR /app
RUN ./setup.sh
CMD ["./start.sh", "listener"]
```

### **Kubernetes**
Deploy with Redis and Ollama as separate services, configure via ConfigMaps.

## Migration from Legacy System

The legacy (non-MCP) implementation remains in `legacy/` folder:
- Original agents moved to `legacy/agents/`
- Direct Ollama integration preserved
- Can run alongside MCP version for comparison

To use legacy system:
```bash
PYTHONPATH=legacy python3 legacy/main.py
```

## Performance & Scaling

### **Resource Requirements**
- **CPU**: Multi-core for concurrent MCP tool execution
- **Memory**: 8GB+ for ChromaDB and LLM operations
- **GPU**: Optional NVIDIA GPU for faster Ollama inference
- **Storage**: SSD recommended for SQLite and ChromaDB

### **Scaling Patterns**
- **Horizontal**: Multiple MCP clients with Redis consumer groups
- **Vertical**: Scale MCP server instances for tool parallelization
- **Hybrid**: Separate MCP servers by tool category (preprocessing, analysis, storage)

## Troubleshooting

### **Common Issues**

**MCP Server Not Starting:**
```bash
# Check MCP server logs
python3 mcp_servers/bug_triage_server.py --help

# Verify stdio transport
python3 -c "import mcp.server.stdio; print('MCP OK')"
```

**Redis Connection Issues:**
```bash
# Test Redis connection
redis-cli ping

# Check Redis streams
redis-cli xinfo stream bug_reports
```

**Ollama Integration:**
```bash
# Verify Ollama service
curl http://localhost:11434/api/version

# List available models
ollama list
```

### **Debug Mode**
```bash
# Enable detailed logging
export MCP_SERVER_LOG_LEVEL=DEBUG
./start.sh interactive
```

## Security & Configuration

### **Secrets Management**

⚠️ **Never commit secrets to version control!**

This project uses environment variables for sensitive configuration. See [SECRETS_MANAGEMENT.md](SECRETS_MANAGEMENT.md) for comprehensive guidance on:

- Setting up `.env` files from `.env.example`
- Managing API keys and tokens securely
- Production deployment with secret management services (AWS Secrets Manager, HashiCorp Vault, Azure Key Vault)
- Secret rotation and incident response procedures
- Configuration file security best practices

**Quick Setup**:
```bash
# Copy the example environment file
cp .env.example .env

# Edit with your credentials (never commit this file!)
nano .env

# The system loads secrets in this priority order:
# 1. Default values in code
# 2. system_config.json (if exists, not recommended)
# 3. .env file
# 4. System environment variables (highest priority)
```

## Contributing

1. **Fork the repository**
2. **Create feature branch** with MCP-compatible implementations
3. **Add comprehensive tests** in `tests/test_mcp.py`
4. **Update MCP tool definitions** if adding new capabilities
5. **Submit pull request** with MCP compliance verification

## MCP Compliance

This system implements Model Context Protocol v1.0:
- ✅ **Standardized tool interface**
- ✅ **Resource management protocol**
- ✅ **Capability advertisement**
- ✅ **Error handling standards**
- ✅ **Client-server communication**

For MCP specification details: https://modelcontextprotocol.io/

## License

MIT License - see `LICENSE` file for details.

---

**Need the original implementation?** Check `legacy/README_original.md` for the pre-MCP version.
