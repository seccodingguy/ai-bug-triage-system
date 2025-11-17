# Validation Scripts

This folder contains validation scripts used by the Bug Triage System launchers to verify system health before startup.

## Scripts

### `validate_dependencies.py`

**Purpose**: Comprehensive dependency and service validation

**Features**:
- Validates Python package installations and versions
- Checks service availability (Ollama, Redis)
- Verifies system requirements
- Reports detailed status for each dependency

**Used by**:
- `web_ui_launcher.py`
- `startup_validator.py`
- `startup.sh` (archived)

**Usage**:
```bash
python validation/validate_dependencies.py
```

**Exit Codes**:
- `0`: All dependencies validated successfully
- `1`: One or more dependencies missing or failed validation

---

### `validate_mcp.py`

**Purpose**: MCP (Model Context Protocol) client-server validation

**Features**:
- Starts MCP server process
- Tests client-server communication
- Validates initialization handshake
- Tests tool listing functionality
- Verifies proper shutdown

**Used by**:
- `web_ui_launcher.py`
- `startup_validator.py`
- `startup.sh` (archived)

**Usage**:
```bash
python validation/validate_mcp.py
```

**Exit Codes**:
- `0`: MCP server validated successfully
- `1`: MCP validation failed

---

## Integration

These scripts are called by the main launchers during startup validation:

### web_ui_launcher.py
```python
# Dependency validation
deps_validated = validate_dependencies()

# MCP validation
mcp_validated = validate_mcp()
```

### startup_validator.py
```python
# Validates as part of comprehensive health checks
result = subprocess.run([
    sys.executable, 
    str(self.project_root / 'validation' / 'validate_dependencies.py')
])
```

---

## Standalone Usage

You can run these scripts independently for troubleshooting:

```bash
# Check all dependencies
python validation/validate_dependencies.py

# Validate MCP server
python validation/validate_mcp.py

# Run both validations
python validation/validate_dependencies.py && python validation/validate_mcp.py
```

---

## Output

Both scripts provide detailed console output with status indicators:
- ✅ Success
- ❌ Failure
- ⚠️ Warning

They also log to the Python logging system at INFO level.

---

## Maintenance

When adding new dependencies or services:

1. **For Python packages**: Add check to `validate_dependencies.py`
   ```python
   success, msg = self.validate_python_dependency('new_package', '1.0.0')
   ```

2. **For external services**: Add service check to `validate_dependencies.py`
   ```python
   service_status = self.check_service('service_name', 'host', port)
   ```

3. **For MCP changes**: Update `validate_mcp.py` to match new MCP protocol version

---

## Dependencies

**validate_dependencies.py**:
- asyncio
- json
- logging
- subprocess
- importlib

**validate_mcp.py**:
- asyncio
- json
- logging
- subprocess
- sys

Both scripts are standalone and don't require additional packages beyond Python standard library.
