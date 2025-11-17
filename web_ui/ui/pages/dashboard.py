"""
Dashboard Page - Main overview and monitoring interface
Displays system status, recent activity, and key metrics
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from typing import Dict, Any, List


class DashboardPage:
    """Main dashboard page for the bug triage system"""
    
    def __init__(self, config, services: Dict[str, Any]):
        self.config = config
        self.services = services
    
    def render(self):
        """Render the dashboard page"""
        
        st.title("🏠 Bug Triage Dashboard")
        st.markdown("Welcome to the AI-powered bug triage system dashboard.")
        
        # System health overview
        self._render_system_health()
        
        st.divider()
        
        # Key metrics
        self._render_key_metrics()
        
        st.divider()
        
        # Recent activity
        col1, col2 = st.columns([2, 1])
        
        with col1:
            self._render_recent_activity()
        
        with col2:
            self._render_processing_stats()
        
        st.divider()
        
        # Charts and analytics
        self._render_analytics()
    
    def _render_system_health(self):
        """Render system health overview"""
        
        st.subheader("🔧 System Health")
        
        col1, col2, col3, col4 = st.columns(4)
        
        # MCP Service Health
        with col1:
            mcp_healthy = self._check_service_health("mcp")
            status_color = "normal" if mcp_healthy else "inverse"
            st.metric(
                "MCP Server",
                "Online" if mcp_healthy else "Offline",
                delta="Operational" if mcp_healthy else "Check Connection",
                delta_color=status_color
            )
        
        # Ollama Service Health
        with col2:
            ollama_healthy = self._check_service_health("ollama")
            if not self.config.ollama.enabled:
                st.metric("Ollama", "Disabled", delta="Not Required")
            else:
                status_color = "normal" if ollama_healthy else "inverse"
                st.metric(
                    "Ollama AI",
                    "Ready" if ollama_healthy else "Unavailable",
                    delta="Connected" if ollama_healthy else "Check Config",
                    delta_color=status_color
                )
        
        # Jira Integration Health
        with col3:
            jira_healthy = self._check_service_health("jira")
            if not self.config.jira.enabled:
                st.metric("Jira", "Disabled", delta="Not Configured")
            else:
                status_color = "normal" if jira_healthy else "inverse"
                st.metric(
                    "Jira Integration",
                    "Connected" if jira_healthy else "Disconnected",
                    delta="Synced" if jira_healthy else "Check Credentials",
                    delta_color=status_color
                )
        
        # Overall System Status
        with col4:
            overall_health = self._calculate_overall_health()
            st.metric(
                "Overall Status",
                overall_health["status"],
                delta=overall_health["message"],
                delta_color="normal" if overall_health["healthy"] else "inverse"
            )
    
    def _render_key_metrics(self):
        """Render key system metrics"""
        
        st.subheader("📊 Key Metrics")
        
        # Get session statistics
        bug_reports = st.session_state.get("user_bug_reports", [])
        processing_history = st.session_state.get("processing_history", [])
        
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("Total Bug Reports", len(bug_reports))
        
        with col2:
            processed_count = len(processing_history)
            st.metric("Processed Reports", processed_count)
        
        with col3:
            if processing_history:
                success_rate = len([p for p in processing_history if p.get("success", False)]) / len(processing_history)
                st.metric("Success Rate", f"{success_rate:.1%}")
            else:
                st.metric("Success Rate", "N/A")
        
        with col4:
            if processing_history:
                avg_time = sum(p.get("processing_time", 0) for p in processing_history) / len(processing_history)
                st.metric("Avg Processing Time", f"{avg_time:.1f}s")
            else:
                st.metric("Avg Processing Time", "N/A")
        
        with col5:
            # Count critical/high severity bugs
            critical_count = sum(1 for p in processing_history 
                               if p.get("data", {}).get("severity", {}).get("severity") in ["critical", "high"])
            st.metric("High Priority Bugs", critical_count)
    
    def _render_recent_activity(self):
        """Render recent activity feed"""
        
        st.subheader("📋 Recent Activity")
        
        processing_history = st.session_state.get("processing_history", [])
        
        if not processing_history:
            st.info("No recent activity. Submit a bug report to get started!")
            return
        
        # Show last 10 activities
        recent_activities = sorted(
            processing_history[-10:], 
            key=lambda x: x.get("processed_at", ""), 
            reverse=True
        )
        
        for activity in recent_activities:
            self._render_activity_item(activity)
    
    def _render_activity_item(self, activity: Dict[str, Any]):
        """Render a single activity item"""
        
        data = activity.get("data", {})
        bug_id = data.get("bug_id", "Unknown")
        severity = data.get("severity", {}).get("severity", "unknown")
        success = activity.get("success", False)
        timestamp = activity.get("processed_at", "")
        
        # Format timestamp
        try:
            dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            time_str = dt.strftime("%H:%M:%S")
        except:
            time_str = "Unknown"
        
        # Severity color mapping
        severity_colors = {
            "critical": "🔴",
            "high": "🟠", 
            "medium": "🟡",
            "low": "🟢",
            "unknown": "⚪"
        }
        
        severity_icon = severity_colors.get(severity, "⚪")
        status_icon = "✅" if success else "❌"
        
        with st.container():
            col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
            
            with col1:
                st.markdown(f"**{bug_id}**")
                if data.get("processed_data", {}).get("cleaned_title"):
                    title = data["processed_data"]["cleaned_title"][:50]
                    st.markdown(f"_{title}{'...' if len(title) == 50 else ''}_")
            
            with col2:
                st.markdown(f"{severity_icon} {severity.title()}")
            
            with col3:
                st.markdown(f"{status_icon} {'Success' if success else 'Failed'}")
            
            with col4:
                st.markdown(f"🕐 {time_str}")
        
        st.divider()
    
    def _render_processing_stats(self):
        """Render processing statistics"""
        
        st.subheader("⚡ Processing Stats")
        
        if "bug_processor" in self.services:
            stats = self.services["bug_processor"].get_processing_stats()
            
            # Processing method breakdown
            st.markdown("**Processing Methods:**")
            
            total = stats.get("total_processed", 0)
            if total > 0:
                mcp_pct = (stats.get("mcp_processed", 0) / total) * 100
                direct_pct = (stats.get("direct_processed", 0) / total) * 100
                
                st.markdown(f"• MCP: {mcp_pct:.1f}% ({stats.get('mcp_processed', 0)})")
                st.markdown(f"• Direct: {direct_pct:.1f}% ({stats.get('direct_processed', 0)})")
            else:
                st.markdown("• No processing data yet")
            
            st.markdown("**Performance:**")
            st.markdown(f"• Success Rate: {stats.get('success_rate', 0):.1%}")
            st.markdown(f"• Failure Rate: {stats.get('failure_rate', 0):.1%}")
            st.markdown(f"• Avg Time: {stats.get('average_processing_time', 0):.2f}s")
        else:
            st.info("Processing statistics will appear here after bug reports are processed.")
    
    def _render_analytics(self):
        """Render analytics charts"""
        
        st.subheader("📈 Analytics")
        
        processing_history = st.session_state.get("processing_history", [])
        
        if len(processing_history) < 2:
            st.info("Analytics will appear here after processing multiple bug reports.")
            return
        
        col1, col2 = st.columns(2)
        
        with col1:
            self._render_severity_distribution(processing_history)
        
        with col2:
            self._render_processing_time_trend(processing_history)
    
    def _render_severity_distribution(self, history: List[Dict[str, Any]]):
        """Render severity distribution chart"""
        
        st.markdown("**Severity Distribution**")
        
        # Extract severity data
        severities = []
        for item in history:
            data = item.get("data", {})
            severity = data.get("severity", {}).get("severity", "unknown")
            severities.append(severity)
        
        # Count severities
        severity_counts = {}
        for severity in severities:
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        if severity_counts:
            # Create pie chart
            fig = px.pie(
                values=list(severity_counts.values()),
                names=list(severity_counts.keys()),
                color_discrete_map={
                    "critical": "#FF4B4B",
                    "high": "#FF8C00",
                    "medium": "#FFD700",
                    "low": "#32CD32",
                    "unknown": "#808080"
                }
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No severity data available")
    
    def _render_processing_time_trend(self, history: List[Dict[str, Any]]):
        """Render processing time trend chart"""
        
        st.markdown("**Processing Time Trend**")
        
        # Extract time data
        times = []
        timestamps = []
        
        for item in history:
            processing_time = item.get("processing_time", 0)
            timestamp = item.get("processed_at", "")
            
            if processing_time and timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                    times.append(processing_time)
                    timestamps.append(dt)
                except:
                    continue
        
        if len(times) >= 2:
            # Create line chart
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=timestamps,
                y=times,
                mode='lines+markers',
                name='Processing Time',
                line=dict(color='#1f77b4')
            ))
            
            fig.update_layout(
                height=300,
                xaxis_title="Time",
                yaxis_title="Processing Time (seconds)",
                showlegend=False
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Not enough data for trend analysis")
    
    def _check_service_health(self, service_name: str) -> bool:
        """Check if a service is healthy"""
        if service_name not in self.services:
            return False
        
        service = self.services[service_name]
        
        try:
            if hasattr(service, 'is_connected'):
                return service.is_connected
            return True
        except:
            return False
    
    def _calculate_overall_health(self) -> Dict[str, Any]:
        """Calculate overall system health"""
        
        health_checks = [
            ("mcp", True),  # MCP is required
            ("ollama", self.config.ollama.enabled),  # Only if enabled
            ("jira", self.config.jira.enabled)  # Only if enabled
        ]
        
        healthy_services = 0
        total_required = 0
        
        for service_name, required in health_checks:
            if required:
                total_required += 1
                if self._check_service_health(service_name):
                    healthy_services += 1
        
        if total_required == 0:
            return {"healthy": True, "status": "OK", "message": "No services required"}
        
        health_ratio = healthy_services / total_required
        
        if health_ratio == 1.0:
            return {"healthy": True, "status": "Excellent", "message": "All systems operational"}
        elif health_ratio >= 0.7:
            return {"healthy": True, "status": "Good", "message": "Most systems operational"}
        elif health_ratio >= 0.5:
            return {"healthy": False, "status": "Degraded", "message": "Some systems down"}
        else:
            return {"healthy": False, "status": "Critical", "message": "Multiple systems down"}