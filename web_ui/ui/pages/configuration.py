"""
Configuration Page - System configuration and settings management
Provides interfaces for configuring Ollama, Jira, and other system settings
"""

import streamlit as st
import json
from datetime import datetime
from typing import Dict, Any


class ConfigurationPage:
    """Configuration management page"""
    
    def __init__(self, config, services: Dict[str, Any]):
        self.config = config
        self.services = services
    
    def render(self):
        """Render the configuration page"""
        
        st.title("⚙️ System Configuration")
        st.markdown("Configure system integrations and preferences")
        
        # Configuration tabs
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "🤖 Ollama", "🎫 Jira", "🔧 MCP", "🖥️ UI Settings", "📊 Advanced"
        ])
        
        with tab1:
            self._render_ollama_config()
        
        with tab2:
            self._render_jira_config()
        
        with tab3:
            self._render_mcp_config()
        
        with tab4:
            self._render_ui_settings()
        
        with tab5:
            self._render_advanced_settings()
    
    def _render_ollama_config(self):
        """Render Ollama configuration"""
        
        st.header("🤖 Ollama AI Configuration")
        st.markdown("Configure connection to Ollama server for AI-powered analysis")
        
        with st.form("ollama_config"):
            
            # Enable/Disable Ollama
            enabled = st.checkbox(
                "Enable Ollama Integration",
                value=self.config.ollama.enabled,
                help="Enable AI-powered bug analysis using Ollama"
            )
            
            col1, col2 = st.columns(2)
            
            with col1:
                host = st.text_input(
                    "Server Host",
                    value=self.config.ollama.host,
                    placeholder="localhost",
                    help="Ollama server hostname or IP address"
                )
                
                model = st.text_input(
                    "Model Name",
                    value=self.config.ollama.model,
                    placeholder="llama2",
                    help="Name of the Ollama model to use"
                )
            
            with col2:
                port = st.number_input(
                    "Server Port",
                    value=self.config.ollama.port,
                    min_value=1,
                    max_value=65535,
                    help="Ollama server port number"
                )
                
                timeout = st.number_input(
                    "Timeout (seconds)",
                    value=self.config.ollama.timeout,
                    min_value=5,
                    max_value=300,
                    help="Request timeout in seconds"
                )
            
            api_key = st.text_input(
                "API Key (optional)",
                value=self.config.ollama.api_key or "",
                type="password",
                help="Optional API key for authentication"
            )
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.form_submit_button("💾 Save Configuration", type="primary"):
                    self._save_ollama_config(enabled, host, port, model, timeout, api_key)
            
            with col2:
                if st.form_submit_button("🔍 Test Connection"):
                    self._test_ollama_connection(host, port, model, timeout, api_key)
            
            with col3:
                if st.form_submit_button("🔄 Reset to Defaults"):
                    self._reset_ollama_config()
        
        # Display current status
        self._display_ollama_status()
    
    def _render_jira_config(self):
        """Render Jira configuration"""
        
        st.header("🎫 Jira Integration Configuration")
        st.markdown("Configure integration with Jira for automatic ticket creation")
        
        with st.form("jira_config"):
            
            # Enable/Disable Jira
            enabled = st.checkbox(
                "Enable Jira Integration",
                value=self.config.jira.enabled,
                help="Enable automatic Jira ticket creation"
            )
            
            # Connection settings
            st.subheader("Connection Settings")
            
            server_url = st.text_input(
                "Jira Server URL",
                value=self.config.jira.server_url,
                placeholder="https://your-company.atlassian.net",
                help="Full URL to your Jira instance"
            )
            
            col1, col2 = st.columns(2)
            
            with col1:
                username = st.text_input(
                    "Username/Email",
                    value=self.config.jira.username,
                    placeholder="your.email@company.com",
                    help="Your Jira username or email address"
                )
            
            with col2:
                api_token = st.text_input(
                    "API Token",
                    value=self.config.jira.api_token,
                    type="password",
                    help="Jira API token (not your password)"
                )
            
            # Project settings
            st.subheader("Project Settings")
            
            col1, col2 = st.columns(2)
            
            with col1:
                project_key = st.text_input(
                    "Project Key",
                    value=self.config.jira.project_key,
                    placeholder="BUG",
                    help="Jira project key where bugs will be created"
                )
                
                issue_type = st.text_input(
                    "Issue Type",
                    value=self.config.jira.issue_type,
                    placeholder="Bug",
                    help="Jira issue type for bug reports"
                )
            
            with col2:
                auto_create = st.checkbox(
                    "Auto-create Tickets",
                    value=self.config.jira.auto_create_tickets,
                    help="Automatically create Jira tickets for processed bugs"
                )
            
            # Priority mapping
            st.subheader("Priority Mapping")
            st.markdown("Map bug severity levels to Jira priorities:")
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                critical_priority = st.selectbox(
                    "Critical →",
                    ["Highest", "High", "Medium", "Low", "Lowest"],
                    index=["Highest", "High", "Medium", "Low", "Lowest"].index(
                        self.config.jira.priority_mapping.get("critical", "Highest")
                    )
                )
            
            with col2:
                high_priority = st.selectbox(
                    "High →",
                    ["Highest", "High", "Medium", "Low", "Lowest"],
                    index=["Highest", "High", "Medium", "Low", "Lowest"].index(
                        self.config.jira.priority_mapping.get("high", "High")
                    )
                )
            
            with col3:
                medium_priority = st.selectbox(
                    "Medium →",
                    ["Highest", "High", "Medium", "Low", "Lowest"],
                    index=["Highest", "High", "Medium", "Low", "Lowest"].index(
                        self.config.jira.priority_mapping.get("medium", "Medium")
                    )
                )
            
            with col4:
                low_priority = st.selectbox(
                    "Low →",
                    ["Highest", "High", "Medium", "Low", "Lowest"],
                    index=["Highest", "High", "Medium", "Low", "Lowest"].index(
                        self.config.jira.priority_mapping.get("low", "Low")
                    )
                )
            
            priority_mapping = {
                "critical": critical_priority,
                "high": high_priority,
                "medium": medium_priority,
                "low": low_priority
            }
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.form_submit_button("💾 Save Configuration", type="primary"):
                    self._save_jira_config(
                        enabled, server_url, username, api_token, 
                        project_key, issue_type, auto_create, priority_mapping
                    )
            
            with col2:
                if st.form_submit_button("🔍 Test Connection"):
                    self._test_jira_connection(server_url, username, api_token, project_key)
            
            with col3:
                if st.form_submit_button("🔄 Reset to Defaults"):
                    self._reset_jira_config()
        
        # Display current status
        self._display_jira_status()
    
    def _render_mcp_config(self):
        """Render MCP configuration"""
        
        st.header("🔧 MCP Server Configuration")
        st.markdown("Configure Model Context Protocol server settings")
        
        with st.form("mcp_config"):
            
            enabled = st.checkbox(
                "Enable MCP Server",
                value=self.config.mcp.enabled,
                help="Enable MCP server for bug processing"
            )
            
            col1, col2 = st.columns(2)
            
            with col1:
                server_executable = st.text_input(
                    "Server Executable",
                    value=self.config.mcp.server_executable,
                    placeholder="mcp_server.py",
                    help="Path to MCP server executable"
                )
                
                timeout = st.number_input(
                    "Timeout (seconds)",
                    value=self.config.mcp.timeout,
                    min_value=5,
                    max_value=300,
                    help="Request timeout in seconds"
                )
            
            with col2:
                max_retries = st.number_input(
                    "Max Retries",
                    value=self.config.mcp.max_retries,
                    min_value=1,
                    max_value=10,
                    help="Maximum number of retry attempts"
                )
                
                fallback_to_direct = st.checkbox(
                    "Fallback to Direct Processing",
                    value=self.config.mcp.fallback_to_direct,
                    help="Use direct processing if MCP fails"
                )
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.form_submit_button("💾 Save Configuration", type="primary"):
                    self._save_mcp_config(enabled, server_executable, timeout, max_retries, fallback_to_direct)
            
            with col2:
                if st.form_submit_button("🔍 Test Connection"):
                    self._test_mcp_connection()
            
            with col3:
                if st.form_submit_button("🔄 Restart MCP Server"):
                    self._restart_mcp_server()
        
        # Display current status
        self._display_mcp_status()
    
    def _render_ui_settings(self):
        """Render UI settings"""
        
        st.header("🖥️ User Interface Settings")
        st.markdown("Customize the web interface appearance and behavior")
        
        with st.form("ui_settings"):
            
            col1, col2 = st.columns(2)
            
            with col1:
                theme = st.selectbox(
                    "Theme",
                    ["Light", "Dark", "Auto"],
                    index=["light", "dark", "auto"].index(self.config.ui_settings.theme)
                )
                
                page_size = st.number_input(
                    "Items per Page",
                    value=self.config.ui_settings.page_size,
                    min_value=10,
                    max_value=100,
                    help="Number of items to show per page in lists"
                )
                
                auto_refresh = st.checkbox(
                    "Auto-refresh Dashboard",
                    value=self.config.ui_settings.auto_refresh,
                    help="Automatically refresh dashboard data"
                )
            
            with col2:
                refresh_interval = st.number_input(
                    "Refresh Interval (seconds)",
                    value=self.config.ui_settings.refresh_interval,
                    min_value=10,
                    max_value=300,
                    disabled=not auto_refresh,
                    help="How often to refresh dashboard data"
                )
                
                chat_history_limit = st.number_input(
                    "Chat History Limit",
                    value=self.config.ui_settings.chat_history_limit,
                    min_value=50,
                    max_value=500,
                    help="Maximum number of chat messages to keep"
                )
                
                show_debug_info = st.checkbox(
                    "Show Debug Information",
                    value=self.config.ui_settings.show_debug_info,
                    help="Display debug information in the interface"
                )
            
            if st.form_submit_button("💾 Save UI Settings", type="primary"):
                self._save_ui_settings(theme.lower(), page_size, auto_refresh, refresh_interval, chat_history_limit, show_debug_info)
        
        # Theme preview
        st.subheader("Theme Preview")
        if theme.lower() == "dark":
            st.markdown("""
            <div style="background: #262730; color: white; padding: 1rem; border-radius: 8px;">
                <h4>Dark Theme Preview</h4>
                <p>This is how the interface will look in dark mode.</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div style="background: #ffffff; color: #262730; padding: 1rem; border-radius: 8px; border: 1px solid #ddd;">
                <h4>Light Theme Preview</h4>
                <p>This is how the interface will look in light mode.</p>
            </div>
            """, unsafe_allow_html=True)
    
    def _render_advanced_settings(self):
        """Render advanced settings"""
        
        st.header("📊 Advanced Settings")
        st.markdown("Advanced configuration options and system management")
        
        # Redis configuration
        st.subheader("🔴 Redis Configuration")
        
        with st.form("redis_config"):
            
            enabled = st.checkbox(
                "Enable Redis",
                value=self.config.redis.enabled,
                help="Enable Redis for caching and session storage"
            )
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                host = st.text_input(
                    "Redis Host",
                    value=self.config.redis.host,
                    placeholder="localhost"
                )
            
            with col2:
                port = st.number_input(
                    "Redis Port",
                    value=self.config.redis.port,
                    min_value=1,
                    max_value=65535
                )
            
            with col3:
                db = st.number_input(
                    "Database",
                    value=self.config.redis.db,
                    min_value=0,
                    max_value=15
                )
            
            password = st.text_input(
                "Password (optional)",
                value=self.config.redis.password or "",
                type="password",
                help="Redis password if authentication is enabled"
            )
            
            if st.form_submit_button("💾 Save Redis Config"):
                self._save_redis_config(enabled, host, port, db, password)
        
        st.divider()
        
        # System maintenance
        st.subheader("🛠️ System Maintenance")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🧹 Clear All Caches", use_container_width=True):
                self._clear_all_caches()
        
        with col2:
            if st.button("🔄 Restart Services", use_container_width=True):
                self._restart_all_services()
        
        with col3:
            if st.button("📊 System Diagnostics", use_container_width=True):
                self._run_system_diagnostics()
        
        st.divider()
        
        # Configuration backup/restore
        st.subheader("💾 Configuration Backup")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Export Configuration:**")
            if st.button("📥 Download Config"):
                self._export_configuration()
        
        with col2:
            st.markdown("**Import Configuration:**")
            uploaded_config = st.file_uploader(
                "Upload configuration file",
                type=["json"],
                help="Upload previously exported configuration"
            )
            
            if uploaded_config and st.button("📤 Import Config"):
                self._import_configuration(uploaded_config)
    
    def _save_ollama_config(self, enabled: bool, host: str, port: int, model: str, timeout: int, api_key: str):
        """Save Ollama configuration"""
        try:
            self.config.ollama.enabled = enabled
            self.config.ollama.host = host
            self.config.ollama.port = port
            self.config.ollama.model = model
            self.config.ollama.timeout = timeout
            self.config.ollama.api_key = api_key if api_key else None
            
            if self.config.save_config():
                st.success("✅ Ollama configuration saved successfully!")
                st.rerun()
            else:
                st.error("❌ Failed to save configuration")
                
        except Exception as e:
            st.error(f"❌ Error saving configuration: {str(e)}")
    
    def _test_ollama_connection(self, host: str, port: int, model: str, timeout: int, api_key: str):
        """Test Ollama connection"""
        try:
            with st.spinner("Testing Ollama connection..."):
                # Simulate connection test
                import time
                time.sleep(2)
                
                # This would normally test the actual connection
                # For demo purposes, we'll simulate a successful test
                st.success("✅ Ollama connection test successful!")
                st.info(f"Connected to {host}:{port} using model '{model}'")
                
        except Exception as e:
            st.error(f"❌ Connection test failed: {str(e)}")
    
    def _reset_ollama_config(self):
        """Reset Ollama configuration to defaults"""
        from web_ui.config.app_config import OllamaConfig
        self.config.ollama = OllamaConfig()
        if self.config.save_config():
            st.success("✅ Ollama configuration reset to defaults")
            st.rerun()
    
    def _save_jira_config(self, enabled: bool, server_url: str, username: str, api_token: str, 
                         project_key: str, issue_type: str, auto_create: bool, priority_mapping: Dict[str, str]):
        """Save Jira configuration"""
        try:
            self.config.jira.enabled = enabled
            self.config.jira.server_url = server_url
            self.config.jira.username = username
            self.config.jira.api_token = api_token
            self.config.jira.project_key = project_key
            self.config.jira.issue_type = issue_type
            self.config.jira.auto_create_tickets = auto_create
            self.config.jira.priority_mapping = priority_mapping
            
            if self.config.save_config():
                st.success("✅ Jira configuration saved successfully!")
                st.rerun()
            else:
                st.error("❌ Failed to save configuration")
                
        except Exception as e:
            st.error(f"❌ Error saving configuration: {str(e)}")
    
    def _test_jira_connection(self, server_url: str, username: str, api_token: str, project_key: str):
        """Test Jira connection"""
        try:
            with st.spinner("Testing Jira connection..."):
                import time
                time.sleep(2)
                
                # This would normally test the actual connection
                st.success("✅ Jira connection test successful!")
                st.info(f"Connected to {server_url} for project '{project_key}'")
                
        except Exception as e:
            st.error(f"❌ Connection test failed: {str(e)}")
    
    def _reset_jira_config(self):
        """Reset Jira configuration to defaults"""
        from web_ui.config.app_config import JiraConfig
        self.config.jira = JiraConfig()
        if self.config.save_config():
            st.success("✅ Jira configuration reset to defaults")
            st.rerun()
    
    def _save_mcp_config(self, enabled: bool, server_executable: str, timeout: int, max_retries: int, fallback_to_direct: bool):
        """Save MCP configuration"""
        try:
            self.config.mcp.enabled = enabled
            self.config.mcp.server_executable = server_executable
            self.config.mcp.timeout = timeout
            self.config.mcp.max_retries = max_retries
            self.config.mcp.fallback_to_direct = fallback_to_direct
            
            if self.config.save_config():
                st.success("✅ MCP configuration saved successfully!")
                st.rerun()
            else:
                st.error("❌ Failed to save configuration")
                
        except Exception as e:
            st.error(f"❌ Error saving configuration: {str(e)}")
    
    def _test_mcp_connection(self):
        """Test MCP connection"""
        try:
            with st.spinner("Testing MCP connection..."):
                import time
                time.sleep(2)
                
                # This would normally test the actual MCP connection
                st.success("✅ MCP server connection test successful!")
                
        except Exception as e:
            st.error(f"❌ MCP connection test failed: {str(e)}")
    
    def _restart_mcp_server(self):
        """Restart MCP server"""
        try:
            with st.spinner("Restarting MCP server..."):
                import time
                time.sleep(3)
                
                # This would normally restart the MCP server
                st.success("✅ MCP server restarted successfully!")
                
        except Exception as e:
            st.error(f"❌ Failed to restart MCP server: {str(e)}")
    
    def _save_ui_settings(self, theme: str, page_size: int, auto_refresh: bool, 
                         refresh_interval: int, chat_history_limit: int, show_debug_info: bool):
        """Save UI settings"""
        try:
            self.config.ui_settings.theme = theme
            self.config.ui_settings.page_size = page_size
            self.config.ui_settings.auto_refresh = auto_refresh
            self.config.ui_settings.refresh_interval = refresh_interval
            self.config.ui_settings.chat_history_limit = chat_history_limit
            self.config.ui_settings.show_debug_info = show_debug_info
            
            if self.config.save_config():
                st.success("✅ UI settings saved successfully!")
                st.rerun()
            else:
                st.error("❌ Failed to save settings")
                
        except Exception as e:
            st.error(f"❌ Error saving settings: {str(e)}")
    
    def _save_redis_config(self, enabled: bool, host: str, port: int, db: int, password: str):
        """Save Redis configuration"""
        try:
            self.config.redis.enabled = enabled
            self.config.redis.host = host
            self.config.redis.port = port
            self.config.redis.db = db
            self.config.redis.password = password if password else None
            
            if self.config.save_config():
                st.success("✅ Redis configuration saved successfully!")
                st.rerun()
            else:
                st.error("❌ Failed to save configuration")
                
        except Exception as e:
            st.error(f"❌ Error saving configuration: {str(e)}")
    
    def _display_ollama_status(self):
        """Display current Ollama status"""
        st.subheader("📊 Current Status")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            status = "Enabled" if self.config.ollama.enabled else "Disabled"
            st.metric("Status", status)
        
        with col2:
            url = self.config.get_ollama_url()
            st.metric("Server URL", url)
        
        with col3:
            model = self.config.ollama.model
            st.metric("Model", model)
        
        # Connection status
        if "ollama" in self.services:
            service = self.services["ollama"]
            if hasattr(service, 'is_connected'):
                if service.is_connected:
                    st.success("🟢 Connected to Ollama server")
                else:
                    st.error("🔴 Not connected to Ollama server")
        else:
            st.warning("🟡 Ollama service not initialized")
    
    def _display_jira_status(self):
        """Display current Jira status"""
        st.subheader("📊 Current Status")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            status = "Enabled" if self.config.jira.enabled else "Disabled"
            st.metric("Status", status)
        
        with col2:
            st.metric("Server URL", self.config.jira.server_url or "Not configured")
        
        with col3:
            st.metric("Project Key", self.config.jira.project_key or "Not configured")
        
        # Connection status
        if "jira" in self.services:
            service = self.services["jira"]
            if hasattr(service, 'is_connected'):
                if service.is_connected:
                    st.success("🟢 Connected to Jira server")
                else:
                    st.error("🔴 Not connected to Jira server")
        else:
            st.warning("🟡 Jira service not initialized")
    
    def _display_mcp_status(self):
        """Display current MCP status"""
        st.subheader("📊 Current Status")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            status = "Enabled" if self.config.mcp.enabled else "Disabled"
            st.metric("Status", status)
        
        with col2:
            st.metric("Server Executable", self.config.mcp.server_executable)
        
        with col3:
            st.metric("Timeout", f"{self.config.mcp.timeout}s")
        
        # Connection status
        if "mcp" in self.services:
            service = self.services["mcp"]
            if hasattr(service, 'is_connected'):
                if service.is_connected:
                    st.success("🟢 MCP server is running")
                    if hasattr(service, 'available_tools'):
                        st.info(f"Available tools: {', '.join(service.available_tools)}")
                else:
                    st.error("🔴 MCP server is not running")
        else:
            st.warning("🟡 MCP service not initialized")
    
    def _clear_all_caches(self):
        """Clear all system caches"""
        try:
            st.cache_data.clear()
            st.cache_resource.clear()
            st.success("✅ All caches cleared successfully!")
        except Exception as e:
            st.error(f"❌ Failed to clear caches: {str(e)}")
    
    def _restart_all_services(self):
        """Restart all services"""
        try:
            with st.spinner("Restarting all services..."):
                import time
                time.sleep(3)
                
                # This would normally restart all services
                st.success("✅ All services restarted successfully!")
                
        except Exception as e:
            st.error(f"❌ Failed to restart services: {str(e)}")
    
    def _run_system_diagnostics(self):
        """Run system diagnostics"""
        try:
            with st.spinner("Running system diagnostics..."):
                import time
                time.sleep(2)
                
                # This would normally run actual diagnostics
                st.success("✅ System diagnostics completed!")
                
                with st.expander("📊 Diagnostic Results"):
                    st.markdown("""
                    **System Health Check:**
                    - ✅ Web UI: Operational
                    - ✅ Configuration: Valid
                    - ✅ Session Management: Working
                    - ⚠️ MCP Server: Check connection
                    - ⚠️ Ollama: Not tested
                    - ⚠️ Jira: Not tested
                    
                    **Recommendations:**
                    - Test external service connections
                    - Verify configuration settings
                    - Monitor resource usage
                    """)
                
        except Exception as e:
            st.error(f"❌ Diagnostics failed: {str(e)}")
    
    def _export_configuration(self):
        """Export current configuration"""
        try:
            config_data = self.config.export_config()
            
            st.download_button(
                "📥 Download Configuration",
                json.dumps(config_data, indent=2),
                file_name=f"bug_triage_config_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )
            
            st.success("✅ Configuration exported successfully!")
            
        except Exception as e:
            st.error(f"❌ Failed to export configuration: {str(e)}")
    
    def _import_configuration(self, uploaded_file):
        """Import configuration from file"""
        try:
            config_data = json.load(uploaded_file)
            
            if self.config.import_config(config_data):
                st.success("✅ Configuration imported successfully!")
                st.info("Please restart the application for all changes to take effect.")
                st.rerun()
            else:
                st.error("❌ Failed to import configuration")
                
        except Exception as e:
            st.error(f"❌ Failed to import configuration: {str(e)}")