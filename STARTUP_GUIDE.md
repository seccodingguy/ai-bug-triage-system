# Bug Triage System - Startup Scripts

This directory contains multiple startup validation and launch scripts to ensure the Bug Triage System starts safely in production environments.

## 🚀 Quick Start

**Recommended for All Users:**
```bash
# Activate virtual environment
source .venv/bin/activate  # or: source venv/bin/activate

# Run unified Python launcher
python3 web_ui_launcher.py
```

## 📋 Available Startup Scripts

### 1. `web_ui_launcher.py` - **Unified Python Launcher** ⭐ **RECOMMENDED**
The main startup script consolidating all functionality from previous bash and Python launchers.

**Features:**
- ✅ Cross-platform (Windows, macOS, Linux)
- ✅ System requirements validation (Python, git, pip)
- ✅ Virtual environment verification
- ✅ Dependency validation (via validate_dependencies.py)
- ✅ MCP configuration validation (via validate_mcp.py)
- ✅ Service health checks (Ollama, Redis, MCP)
- ✅ Agent system health check
- ✅ Automatic MCP server startup
- ✅ System report generation
- ✅ Graceful shutdown handling
- ✅ Structured logging

**Usage:**
```bash
python3 web_ui_launcher.py              # Normal startup with all checks
python3 web_ui_launcher.py --validate   # Validation only (no startup)
python3 web_ui_launcher.py --report     # Generate system report only
```

**Output:**
- Console: Real-time status messages with emoji indicators
- Logs: `logs/web_ui_launcher.log` (append mode)
- Report: `logs/startup_report.txt` (when validation runs)

---

### 2. `start.py` - **Alternative Production Launcher**
Alternative production startup script with ProductionStartup class architecture.

**Features:**
- ✅ Fast health checks (0.2s typical)
- ✅ Critical file validation
- ✅ Virtual environment verification
- ✅ Import dependency checks
- ✅ Agent system testing
- ✅ MCP server validation
- ✅ Graceful error handling
- ✅ Health report generation
- ✅ Safe application launch

**Usage:**
```bash
python start.py              # Normal startup with health checks
python start.py --force      # Force start despite warnings (not recommended)
```

---

### 3. `startup_validator.py` - **Comprehensive Validator**
Advanced Python validator with detailed diagnostics and JSON reporting.

**Features:**
- 🔬 Deep system analysis  
- 🔬 Memory and disk checks
- 🔬 Process validation
- 🔬 Component testing
- 📊 JSON validation reports
- 🧪 Complete test suite

**Usage:**
```bash
python startup_validator.py              # Full validation suite
python startup_validator.py --start      # Validate and start
```

## 🎯 Production Recommendations

### For Production Deployment:
1. **Use `start.py`** - Fastest and most reliable
2. **Monitor health reports** - Check `health_report.json` 
3. **Review startup logs** - Check `startup.log`
4. **Set up monitoring** - Monitor application after startup

### For Development/Testing:
1. **Use `startup_validator.py`** - Comprehensive diagnostics
2. **Review validation reports** - Check `validation_report.json`
3. **Debug startup issues** - Review detailed logs

### For CI/CD Pipelines:
1. **Use `startup.sh`** - Shell-based validation
2. **Check exit codes** - 0 = success, 1 = failure
3. **Parse system reports** - Automated health monitoring

## 📊 Health Check Components

All startup scripts validate these critical components:

| Component | Check | Impact |
|-----------|-------|--------|
| **Critical Files** | `main.py`, `mcp_server.py`, `requirements.txt` | ❌ Fatal |
| **Virtual Environment** | Active venv detection | ⚠️ Warning |
| **Python Imports** | Core and optional modules | ❌ Fatal (core), ⚠️ Warning (optional) |
| **Agent System** | Agent creation and basic functionality | ❌ Fatal |  
| **MCP Server** | Syntax validation and basic checks | ⚠️ Warning |

## 🛠️ Troubleshooting

### Common Issues:

**Virtual Environment Not Active:**
```bash
source venv/bin/activate
```

**Missing Dependencies:**
```bash
pip install -r requirements.txt
```

**Permission Issues:**
```bash
chmod +x web_ui_launcher.py start.py startup_validator.py
```

**MCP Server Issues:**
- Check `logs/web_ui_launcher.log` for details
- Verify MCP dependencies: `pip list | grep mcp`
- Test manually: `python mcp_server.py`
- Run MCP validation: `python3 web_ui_launcher.py --validate`

### Health Check Failures:

1. **Run validation mode:** `python3 web_ui_launcher.py --validate`
2. **Review system report:** `logs/startup_report.txt`
3. **Check startup logs:** `logs/web_ui_launcher.log`
4. **Run individual validators:** `python validation/validate_dependencies.py` or `python validation/validate_mcp.py`

## 📈 Performance

| Script | Typical Runtime | Checks | Reporting |
|--------|----------------|--------|-----------|
| `web_ui_launcher.py` | **2-4s** | Comprehensive | Console + Log + Report |
| `start.py` | **0.2s** | Essential | JSON + Log |
| `startup_validator.py` | 4-6s | Exhaustive | JSON + Log |

**Note:** `web_ui_launcher.py` is slower than `start.py` because it performs comprehensive validation including dependency and MCP checks via external scripts.

## 🔐 Security Considerations

- Scripts validate file integrity before execution
- Virtual environment isolation enforced
- No external network dependencies required
- Safe signal handling for graceful shutdown
- Process cleanup on startup failures

## 📝 Integration Examples

### Docker Integration:
```dockerfile
# In Dockerfile
COPY web_ui_launcher.py ./
COPY requirements.txt ./
RUN pip install -r requirements.txt
CMD ["python3", "web_ui_launcher.py"]
```

### Systemd Service:
```ini
[Unit]
Description=Bug Triage System
After=network.target

[Service]
Type=simple
User=bugtriage
WorkingDirectory=/opt/bug_triage
ExecStart=/opt/bug_triage/.venv/bin/python3 /opt/bug_triage/web_ui_launcher.py
Restart=on-failure
RestartSec=10s

[Install]
WantedBy=multi-user.target
```

### Kubernetes Pod:
```yaml
apiVersion: v1
kind: Pod
metadata:
  name: bug-triage
spec:
  containers:
  - name: bug-triage
    image: bug-triage:latest
    command: ["python3", "web_ui_launcher.py"]
    ports:
    - containerPort: 8501
```

---

## 🗄️ Archived Scripts

The following scripts have been superseded by `web_ui_launcher.py` and archived to `orphaned/deprecated/`:

- **startup.sh** (327 lines) - Comprehensive bash launcher
  - Replaced by: `web_ui_launcher.py` with all features migrated
  - Reason: Cross-platform Python solution preferred over bash-only

- **start_complete_system.sh** (70 lines) - Simple bash launcher  
  - Replaced by: `web_ui_launcher.py` with same functionality
  - Reason: Consolidated into unified launcher

See `LAUNCHER_CONSOLIDATION.md` for detailed migration guide and feature comparison.
Type=exec
User=app
WorkingDirectory=/app
ExecStart=/app/venv/bin/python /app/start.py
Restart=always

[Install]
WantedBy=multi-user.target
```

### Kubernetes Health Check:
```yaml
livenessProbe:
  exec:
    command:
    - python
    - start.py
  initialDelaySeconds: 30
  periodSeconds: 60
```

---

**Choose the startup script that best fits your deployment needs!** 🚀