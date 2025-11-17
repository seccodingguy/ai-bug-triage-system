"""
Sidebar Component - Navigation and system status
Provides main navigation and real-time system monitoring
"""

import streamlit as st
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class Sidebar:
    """Sidebar component for navigation and system status"""
    
    def __init__(self, config, services: Dict[str, Any]):
        self.config = config
        self.services = services
    
    def render(self) -> str:
        """Render sidebar and return selected page"""
        
        with st.sidebar:
            # Application title and logo
            st.markdown("""
            <div style="text-align: center; padding: 1rem 0;">
                <h2>🐛 Bug Triage</h2>
                <p style="color: #666; font-size: 0.9em;">AI-Powered Bug Management</p>
            </div>
            """, unsafe_allow_html=True)
            
            st.divider()
            
            # Navigation menu
            selected_page = self._render_navigation()
            
            st.divider()
            
            # System status
            self._render_system_status()
            
            st.divider()
            
            # Quick actions
            self._render_quick_actions()
            
            # Footer
            self._render_footer()
            
            return selected_page
    
    def _render_navigation(self) -> str:
        """Render navigation menu"""
        
        st.markdown("### 📋 Navigation")
        
        pages = {
            "🏠 Dashboard": "Dashboard",
            "💬 Chat Assistant": "Chat Assistant", 
            "🐛 Bug Report": "Bug Report",
            "📋 Draft Issues": "Draft Issues",
            "⚙️ Configuration": "Configuration"
        }
        
        # Use radio buttons for page selection
        selected_display = st.radio(
            "Go to:",
            list(pages.keys()),
            index=0,
            label_visibility="collapsed"
        )
        
        return pages[selected_display]
    
    def _render_system_status(self):
        """Render system status indicators"""
        
        st.markdown("### 📊 System Status")
        
        # Get current timestamp for status freshness
        from datetime import datetime
        current_time = datetime.now().strftime("%H:%M:%S")
        
        # MCP Service Status
        mcp_status = self._get_service_status("mcp")
        status_color = "🟢" if mcp_status["healthy"] else "🔴"
        st.markdown(f"{status_color} **MCP Server:** {mcp_status['status']}")
        
        # Ollama Service Status
        ollama_status = self._get_service_status("ollama")
        status_color = "🟢" if ollama_status["healthy"] else "🔴"
        st.markdown(f"{status_color} **Ollama AI:** {ollama_status['status']}")
        
        # Log Monitor Service Status
        log_monitor_status = self._get_service_status("log_monitor")
        status_color = "🟢" if log_monitor_status["healthy"] else "🔴"
        st.markdown(f"{status_color} **Log Monitor:** {log_monitor_status['status']}")
        
        # Jira Service Status
        jira_status = self._get_service_status("jira")
        status_color = "🟢" if jira_status["healthy"] else "🔴"
        st.markdown(f"{status_color} **Jira:** {jira_status['status']}")
        
        # Overall system health
        essential_services_healthy = mcp_status["healthy"] and ollama_status["healthy"]
        monitoring_healthy = log_monitor_status["healthy"] or not self.config.log_monitor.enabled
        optional_services_healthy = jira_status["healthy"] or not self.config.jira.enabled
        
        if essential_services_healthy and monitoring_healthy and optional_services_healthy:
            overall_color = "🟢"
            overall_status = "Operational"
        elif essential_services_healthy and monitoring_healthy:
            overall_color = "🟡"
            overall_status = "Degraded"
        elif essential_services_healthy:
            overall_color = "🟠"
            overall_status = "Limited"
        else:
            overall_color = "🔴"
            overall_status = "Critical"
        
        st.markdown(f"**Overall:** {overall_color} {overall_status}")
        
        # Show last updated time
        st.markdown(f"<small style='color: #666;'>Last checked: {current_time}</small>", 
                   unsafe_allow_html=True)
        
        # Refresh status button
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Refresh", use_container_width=True):
                # Clear any cached status
                if hasattr(st.session_state, 'last_status_check'):
                    del st.session_state.last_status_check
                st.rerun()
        
        with col2:
            if st.button("🔧 Reconnect", use_container_width=True):
                self._reconnect_all_services()
                st.rerun()
    
    def _render_quick_actions(self):
        """Render quick action buttons"""
        
        st.markdown("### ⚡ Quick Actions")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("📝 New Bug", use_container_width=True):
                st.session_state.current_page = "Bug Report"
                st.rerun()
            
            if st.button("💬 Chat", use_container_width=True):
                st.session_state.current_page = "Chat Assistant"
                st.rerun()
        
        with col2:
            if st.button("📊 Stats", use_container_width=True):
                st.session_state.show_stats = True
                st.rerun()
            
            if st.button("⚙️ Setup", use_container_width=True):
                st.session_state.current_page = "Configuration"
                st.rerun()
        
        # Emergency actions
        st.markdown("#### 🚨 Emergency")
        
        if st.button("🔄 Restart MCP", use_container_width=True, type="secondary"):
            self._restart_mcp_service()
        
        if st.button("🧹 Clear Cache", use_container_width=True, type="secondary"):
            self._clear_cache()
    
    def _render_footer(self):
        """Render sidebar footer"""
        
        st.markdown("---")
        
        # Processing statistics
        if "bug_processor" in self.services:
            stats = self.services["bug_processor"].get_processing_stats()
            st.markdown(f"""
            <div style="font-size: 0.8em; color: #666;">
                <strong>Session Stats:</strong><br>
                • Processed: {stats.get('total_processed', 0)}<br>
                • Success Rate: {stats.get('success_rate', 0):.1%}<br>
                • Avg Time: {stats.get('average_processing_time', 0):.1f}s
            </div>
            """, unsafe_allow_html=True)
        
        # Version and help
        st.markdown("""
        <div style="font-size: 0.7em; color: #888; text-align: center; margin-top: 1rem;">
            Bug Triage System v1.0<br>
            <a href="#" style="color: #888;">Help</a> | 
            <a href="#" style="color: #888;">About</a>
        </div>
        """, unsafe_allow_html=True)
    
    def _get_service_status(self, service_name: str) -> Dict[str, Any]:
        """Get status of a specific service"""
        
        default_status = {"healthy": False, "status": "Unknown"}
        
        if service_name not in self.services:
            return {"healthy": False, "status": "Not Initialized"}
        
        service = self.services[service_name]
        
        try:
            if service_name == "mcp":
                if not self.config.mcp.enabled:
                    return {"healthy": True, "status": "Disabled"}
                if hasattr(service, 'is_connected'):
                    connected = service.is_connected
                    if connected:
                        return {"healthy": True, "status": "Connected"}
                    else:
                        return {"healthy": False, "status": "Offline"}
                else:
                    return {"healthy": False, "status": "No Connection Method"}
            
            elif service_name == "ollama":
                if not self.config.ollama.enabled:
                    return {"healthy": True, "status": "Disabled"}
                if hasattr(service, 'is_connected'):
                    connected = service.is_connected
                    if connected:
                        return {"healthy": True, "status": "Available"}
                    else:
                        # Try to test connection with a simple request
                        try:
                            import requests
                            response = requests.get(f"{self.config.get_ollama_url()}/api/tags", timeout=5)
                            if response.status_code == 200:
                                # Update service status
                                service.is_connected = True
                                return {"healthy": True, "status": "Available"}
                            else:
                                return {"healthy": False, "status": "Unavailable"}
                        except Exception:
                            return {"healthy": False, "status": "Unavailable"}
                else:
                    return {"healthy": False, "status": "No Connection Method"}
            
            elif service_name == "log_monitor":
                if not self.config.log_monitor.enabled:
                    return {"healthy": True, "status": "Disabled"}
                if hasattr(service, 'is_running'):
                    running = getattr(service, 'is_running', False)
                    if running:
                        return {"healthy": True, "status": "Monitoring"}
                    else:
                        return {"healthy": False, "status": "Stopped"}
                else:
                    return {"healthy": False, "status": "No Status Method"}
            
            elif service_name == "jira":
                if not self.config.jira.enabled:
                    return {"healthy": True, "status": "Disabled"}
                if hasattr(service, 'is_connected'):
                    connected = service.is_connected
                    status = "Connected" if connected else "Disconnected"
                    return {"healthy": connected, "status": status}
                else:
                    return {"healthy": False, "status": "No Connection Method"}
            
            return default_status
            
        except Exception as e:
            return {"healthy": False, "status": f"Error: {str(e)[:20]}..."}
    
    def _restart_mcp_service(self):
        """Restart MCP service"""
        try:
            if "mcp" in self.services:
                # This would trigger a service restart
                st.session_state.restart_mcp = True
                st.success("MCP service restart requested")
                st.rerun()
        except Exception as e:
            st.error(f"Failed to restart MCP service: {e}")
    
    def _clear_cache(self):
        """Clear application cache"""
        try:
            # Clear Streamlit cache
            st.cache_data.clear()
            st.cache_resource.clear()
            
            # Clear session notifications
            if hasattr(st.session_state, 'notifications'):
                st.session_state.notifications = []
            
            st.success("Cache cleared successfully")
            st.rerun()
            
        except Exception as e:
            st.error(f"Failed to clear cache: {e}")
    
    def _reconnect_all_services(self):
        """Attempt to reconnect all services"""
        try:
            import asyncio
            
            async def reconnect():
                for service_name, service in self.services.items():
                    if hasattr(service, 'connect'):
                        try:
                            # First disconnect if needed
                            if hasattr(service, 'disconnect'):
                                await service.disconnect()
                            
                            # Then reconnect
                            connected = await service.connect()
                            logger.info(f"Reconnected {service_name}: {connected}")
                            
                        except Exception as e:
                            logger.error(f"Failed to reconnect {service_name}: {e}")
            
            # Run reconnection
            asyncio.run(reconnect())
            st.success("Service reconnection attempted")
            
        except Exception as e:
            st.error(f"Failed to reconnect services: {e}")


class StatusIndicator:
    """Reusable status indicator component"""
    
    @staticmethod
    def render(label: str, status: bool, details: str = "") -> None:
        """Render a status indicator"""
        
        icon = "🟢" if status else "🔴"
        status_text = "OK" if status else "Error"
        
        if details:
            st.markdown(f"{icon} **{label}:** {status_text} - {details}")
        else:
            st.markdown(f"{icon} **{label}:** {status_text}")


class QuickStats:
    """Quick statistics component"""
    
    @staticmethod
    def render(stats: Dict[str, Any]) -> None:
        """Render quick statistics"""
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Bugs", stats.get("total_bugs", 0))
        
        with col2:
            st.metric("Processed", stats.get("processed", 0))
        
        with col3:
            st.metric("Success Rate", f"{stats.get('success_rate', 0):.1%}")
        
        with col4:
            st.metric("Avg Time", f"{stats.get('avg_time', 0):.1f}s")


class NotificationBanner:
    """Notification banner component"""
    
    @staticmethod
    def render(notifications: list) -> None:
        """Render notification banners"""
        
        for notification in notifications:
            notification_type = notification.get("type", "info")
            message = notification.get("message", "")
            
            if notification_type == "error":
                st.error(message)
            elif notification_type == "warning":
                st.warning(message)
            elif notification_type == "success":
                st.success(message)
            else:
                st.info(message)