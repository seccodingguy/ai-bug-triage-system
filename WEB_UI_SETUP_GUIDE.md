# Bug Triage System - Web UI Setup Guide

## 🚀 Quick Start

The Bug Triage System now includes a comprehensive web UI built with Streamlit that provides:
- 💬 **Chat Assistant** with natural language processing
- 🐛 **Bug Report Management** with AI-powered analysis
- 📊 **Dashboard** with real-time monitoring
- ⚙️ **Configuration Management** for all system integrations

## 📋 Prerequisites

### Required Services
1. **Python 3.8+** - Main runtime environment
2. **Ollama Server** (optional) - For AI-powered analysis
3. **Redis Server** (optional) - For caching and session storage
4. **Jira Instance** (optional) - For ticket integration

### System Requirements
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 2GB free space
- **Network**: Internet access for external integrations

## 🛠️ Installation

### 1. Install Dependencies

```bash
cd /home/mwireman/playground/bug_triage
pip install -r requirements.txt
```

### 2. Start Required Services

#### Option A: Start Ollama (Recommended)
```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Start Ollama service
ollama serve

# In another terminal, pull a model
ollama pull llama2
```

#### Option B: Start Redis (Optional)
```bash
# On Ubuntu/Debian
sudo apt-get install redis-server
sudo systemctl start redis

# On macOS
brew install redis
brew services start redis

# Or use Docker
docker run -d -p 6379:6379 redis:alpine
```

### 3. Launch the Web UI

```bash
# Start the web interface
streamlit run web_ui/main.py

# Or use the provided launcher
python web_ui_launcher.py
```

The web interface will be available at: **http://localhost:8501**

## 🔧 Configuration

### Initial Setup

1. **Access the Web UI** at http://localhost:8501
2. **Navigate to Configuration** page (⚙️ in sidebar)
3. **Configure Services**:

#### Ollama Configuration
- **Host**: localhost (default)
- **Port**: 11434 (default)
- **Model**: llama2 (or your preferred model)
- Click **Test Connection** to verify

#### Jira Integration (Optional)
- **Server URL**: https://your-company.atlassian.net
- **Username**: your.email@company.com
- **API Token**: Generate from Jira settings
- **Project Key**: Your bug project key (e.g., BUG)
- Click **Test Connection** to verify

#### MCP Server
- **Enable MCP Server**: ✅ (recommended)
- **Server Executable**: mcp_server.py (default)
- **Timeout**: 30 seconds (default)

### Advanced Configuration

All configuration is stored in `web_ui/config/web_ui_config.json` and can be:
- **Exported** for backup/sharing
- **Imported** from backup files
- **Reset** to defaults

## 🎯 Usage Guide

### 1. Dashboard Overview
- View system health and status
- Monitor processing statistics
- Track recent bug activity
- Analyze trends and metrics

### 2. Chat Assistant
- **Natural Language Interface**: Describe issues in plain English
- **Intent Recognition**: Automatically understands what you want to do
- **Quick Actions**: Submit bugs, check status, configure system
- **Context Awareness**: Remembers conversation history

**Example Commands:**
```
"Submit a bug about login issues"
"Check status of BUG-123"
"Configure Ollama settings"
"What severity is this crash report?"
```

### 3. Bug Report Management
- **Submit New Bugs**: Comprehensive form with AI analysis
- **Search & Filter**: Find bugs by various criteria
- **Bulk Operations**: Process multiple bugs at once
- **Export/Import**: Backup and restore bug data

### 4. System Configuration
- **Service Settings**: Configure Ollama, Jira, MCP, Redis
- **UI Preferences**: Themes, refresh rates, display options
- **System Maintenance**: Diagnostics, cache management
- **Backup/Restore**: Configuration management

## 🔀 Integration Workflows

### MCP Server Integration
1. **Primary Processing**: Uses MCP server for full AI analysis
2. **Fallback Mode**: Direct processing if MCP unavailable
3. **Tool Availability**: 
   - `test_connection` - Test server connectivity
   - `preprocess_bug_report` - Clean and categorize
   - `extract_features` - Technical analysis
   - `predict_severity` - Severity classification
   - `match_engineer` - Assignment suggestions

### Ollama AI Integration
- **Bug Analysis**: Automatic severity and component detection
- **Text Enhancement**: Improve bug titles and descriptions
- **Reproduction Steps**: Generate testing procedures
- **Classification**: Categorize bugs by type and impact

### Jira Integration
- **Auto-Ticket Creation**: Automatically create Jira tickets
- **Priority Mapping**: Map severity levels to Jira priorities
- **Status Synchronization**: Track ticket progress
- **Bulk Operations**: Search and update multiple tickets

## 🚨 Troubleshooting

### Common Issues

#### Web UI Won't Start
```bash
# Check Python version
python --version  # Should be 3.8+

# Install/upgrade Streamlit
pip install --upgrade streamlit

# Try alternative port
streamlit run web_ui/main.py --server.port 8502
```

#### MCP Server Connection Failed
```bash
# Check if MCP server is running
python mcp_server.py

# Test MCP directly
python -c "import sys; sys.path.append('.'); from main import ProductionBugTriageSystem; import asyncio; system = ProductionBugTriageSystem(); asyncio.run(system.initialize())"
```

#### Ollama Connection Issues
```bash
# Check Ollama status
ollama list

# Restart Ollama service
ollama serve

# Test connection
curl http://localhost:11434/api/tags
```

#### Configuration Not Saving
```bash
# Check file permissions
ls -la web_ui/config/

# Create config directory if missing
mkdir -p web_ui/config/

# Reset configuration
rm web_ui/config/web_ui_config.json
```

### Performance Optimization

#### For Better Performance:
1. **Enable Redis**: Improves caching and session management
2. **Use Local Ollama**: Faster than remote API calls
3. **Optimize Models**: Use smaller models for faster responses
4. **Increase Timeouts**: For slower systems or large models

#### Resource Usage:
- **Memory**: ~2-4GB with Ollama, ~500MB without
- **CPU**: Moderate during processing, low during idle
- **Storage**: ~100MB for application, varies with models

## 🔧 Development & Customization

### Architecture Overview
```
web_ui/
├── main.py                 # Application entry point
├── config/
│   └── app_config.py      # Configuration management
├── services/
│   ├── mcp_service.py     # MCP server integration
│   ├── chat_service.py    # Chat and NLP processing
│   ├── bug_processor.py   # Bug analysis workflow
│   ├── ollama_service.py  # Ollama AI integration
│   └── jira_service.py    # Jira ticket management
├── ui/
│   ├── components/
│   │   └── sidebar.py     # Navigation and status
│   └── pages/
│       ├── dashboard.py   # Main dashboard
│       ├── chat.py        # Chat interface
│       ├── bug_report.py  # Bug management
│       └── configuration.py # Settings
└── utils/
    └── session_manager.py # Session state management
```

### Adding Custom Features

#### New Chat Intents:
1. Add patterns to `ChatService._initialize_intent_patterns()`
2. Create handler in `ChatService._generate_response()`
3. Add UI actions in chat page

#### New Configuration Options:
1. Add to appropriate config dataclass in `app_config.py`
2. Create UI form in `configuration.py`
3. Add validation and save methods

#### New Dashboard Widgets:
1. Add rendering method to `DashboardPage`
2. Include in main `render()` method
3. Add data processing if needed

### Environment Variables

Create `.env` file for sensitive configuration:
```bash
# Ollama Configuration
OLLAMA_HOST=localhost
OLLAMA_PORT=11434
OLLAMA_MODEL=llama2

# Jira Configuration
JIRA_SERVER_URL=https://your-company.atlassian.net
JIRA_USERNAME=your.email@company.com
JIRA_API_TOKEN=your_api_token
JIRA_PROJECT_KEY=BUG

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=optional_password
```

## 📞 Support & Resources

### Getting Help
- **Configuration Issues**: Use the built-in diagnostics tool
- **Service Problems**: Check individual service status in sidebar
- **Performance Issues**: Monitor system resources and optimize settings

### Best Practices
1. **Regular Backups**: Export configuration and bug data regularly
2. **Monitor Resources**: Keep an eye on memory and CPU usage
3. **Update Dependencies**: Keep Streamlit and other packages updated
4. **Test Integrations**: Regularly verify external service connections

### Advanced Usage
- **Custom Models**: Configure different Ollama models for specialized tasks
- **Multiple Environments**: Use different configurations for dev/staging/prod
- **Batch Processing**: Use bulk operations for handling multiple bugs
- **API Integration**: Extend with custom API endpoints if needed

---

🎉 **You're all set!** The Bug Triage System Web UI provides a comprehensive, user-friendly interface for managing bugs with AI-powered analysis and seamless integrations.