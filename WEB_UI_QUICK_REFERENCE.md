# Bug Triage System - Web UI Quick Reference

## 🎯 Launch Commands

### Quick Start
```bash
# Recommended: Use the launcher
python web_ui_launcher.py

# Direct Streamlit launch
streamlit run web_ui/main.py

# Background process
nohup streamlit run web_ui/main.py > web_ui.log 2>&1 &
```

### System Check
```bash
# Check system status
python -c "
import sys
print(f'Python: {sys.version}')
try:
    import streamlit
    print(f'Streamlit: {streamlit.__version__}')
except ImportError:
    print('Streamlit: Not installed')
"
```

## 🔧 Configuration Quick Setup

### 1. Ollama Setup (Recommended)
```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Start service
ollama serve &

# Pull model (in another terminal)
ollama pull llama2
```

### 2. Redis Setup (Optional)
```bash
# Ubuntu/Debian
sudo apt-get install redis-server
sudo systemctl start redis

# Docker alternative
docker run -d -p 6379:6379 --name redis redis:alpine
```

## 🚀 Web UI Features

### Navigation
- **🏠 Dashboard**: System health, metrics, analytics
- **💬 Chat**: Natural language interface
- **🐛 Bug Reports**: Submit and manage bugs
- **⚙️ Configuration**: System settings

### Chat Commands
```
"Submit a bug about login not working"
"Check the status of recent bugs"
"Configure Ollama settings"
"What's the system health?"
"Export my bug reports"
```

### Quick Actions
- **Ctrl+Enter**: Submit chat message
- **Shift+Enter**: New line in text areas
- **F5**: Refresh page data
- **Ctrl+/**: Show keyboard shortcuts

## 🔍 Troubleshooting

### Port Already in Use
```bash
# Find process using port 8501
lsof -i :8501

# Kill process
kill -9 <PID>

# Or use different port
streamlit run web_ui/main.py --server.port 8502
```

### Permission Issues
```bash
# Fix config directory permissions
sudo chown -R $USER:$USER web_ui/config/
chmod -R 755 web_ui/config/
```

### Dependencies Missing
```bash
# Reinstall all dependencies
pip install -r requirements.txt --force-reinstall

# Clear pip cache if issues persist
pip cache purge
```

## 📊 System Resources

### Typical Usage
- **Memory**: 2-4GB (with Ollama), 500MB (without)
- **CPU**: 10-30% during processing
- **Storage**: ~100MB application data

### Performance Tips
1. **Use Redis**: Enables caching for better performance
2. **Local Ollama**: Faster than remote API calls  
3. **Smaller Models**: llama2:7b vs llama2:70b
4. **Close Unused Tabs**: Reduces browser memory usage

## 🔐 Security Notes

### Production Deployment
- Change default ports
- Use HTTPS with SSL certificates
- Configure authentication if needed
- Restrict network access appropriately

### Environment Variables
```bash
# Optional: Set in .env file
STREAMLIT_SERVER_PORT=8501
STREAMLIT_SERVER_ADDRESS=localhost
OLLAMA_HOST=localhost
OLLAMA_PORT=11434
```

## 📈 Monitoring

### Health Endpoints
- **Web UI**: http://localhost:8501
- **Ollama API**: http://localhost:11434/api/tags
- **Redis**: redis-cli ping

### Log Locations
- **Streamlit Logs**: Console output or web_ui.log
- **Application Logs**: Displayed in web UI sidebar
- **System Logs**: /var/log/ (for system services)

---

💡 **Pro Tip**: Bookmark http://localhost:8501 and use the chat interface for the fastest interaction with the system!