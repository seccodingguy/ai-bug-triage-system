#!/usr/bin/env python3
"""
Bug Triage System - Streamlit Web UI
Main entry point for the web application
"""

import streamlit as st
import asyncio
import sys
import logging
from pathlib import Path
from typing import Dict, Any
import os

logfilename = os.path.join("logs", "web_ui-main.log")

# Configure logging
logging.basicConfig(
    filename=logfilename,
    level=logging.WARNING,  # Reduce logging to WARNING and above to prevent log spam
    filemode="a",  # Change to append mode to avoid log truncation
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
FileOutputHandler = logging.FileHandler(logfilename)

logger.addHandler(FileOutputHandler)

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from web_ui.config.app_config import WebUIConfig
from web_ui.services.mcp_service import MCPService
from web_ui.services.chat_service import ChatService
from web_ui.services.bug_processor import BugProcessorService
from web_ui.services.ollama_service import OllamaService
from web_ui.services.jira_service import JiraService
from web_ui.services.chroma_log_monitor_service import ChromaLogMonitorService
from web_ui.ui.pages.dashboard import DashboardPage
from web_ui.ui.pages.chat import ChatPage
from web_ui.ui.pages.bug_report import BugReportPage
from web_ui.ui.pages.draft_issues import DraftIssuesPage
from web_ui.ui.pages.configuration import ConfigurationPage
from web_ui.ui.components.sidebar import Sidebar
from web_ui.utils.session_manager import SessionManager


class BugTriageWebApp:
    """Main Streamlit web application class"""
    
    def __init__(self):
        self.config = WebUIConfig()
        self.session_manager = SessionManager()
        self.services = {}
        
    def initialize_services(self):
        """Initialize all application services"""
        logger.debug("Initializing application services...")
        try:
            # Initialize all services (except chat which needs access to other services)
            self.services['mcp'] = MCPService(self.config)
            self.services['ollama'] = OllamaService(self.config)
            self.services['jira'] = JiraService(self.config)
            self.services['bug_processor'] = BugProcessorService(self.config)
            
            # Initialize enhanced log monitoring service with Chroma
            try:
                self.services['log_monitor'] = ChromaLogMonitorService()
                logger.info("ChromaLogMonitorService initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize ChromaLogMonitorService: {e}")
                # Web UI can still function without the log monitor service
                # The Draft Issues page will access the database directly
                self.services['log_monitor'] = None
            
            # Initialize chat service with access to other services
            self.services['chat'] = ChatService(self.config, self.services)
            
            logger.debug("All services initialized successfully")
            logger.debug(f"Initialized services: {list(self.services.keys())}")
            logger.debug(f"Services: {self.services}")
            
            return True
        except Exception as e:
            st.error(f"Failed to initialize services: {e}")
            logger.error(f"Service initialization error: {e}", exc_info=True)
            return False
    
    async def connect_services(self):
        """Connect all services asynchronously"""
        services_to_connect = ['mcp', 'ollama', 'jira', 'log_monitor']
        connection_results = {}
        
        logger.debug(f"Services to connect: {services_to_connect}")
        
        for service_name in services_to_connect:
            if service_name in self.services:
                service = self.services[service_name]
                logger.debug(f"Connecting to {service_name} service...")
                logger.debug(f"Service instance: {service}")
                if hasattr(service, 'connect'):
                    try:
                        connected = await service.connect()
                        connection_results[service_name] = connected
                        status = "✅ Connected" if connected else "❌ Failed"
                        logger.info(f"{service_name.upper()} service: {status}")
                        
                    except Exception as e:
                        connection_results[service_name] = False
                        logger.warning(f"Failed to connect {service_name} service: {e}")
                        
                        # Show user-friendly warnings for service failures
                        if service_name == 'mcp':
                            st.warning(f"⚠️ MCP service connection failed: {str(e)[:100]}...")
                        elif service_name == 'ollama':
                            st.warning(f"⚠️ Ollama AI service connection failed: {str(e)[:100]}...")
                        elif service_name == 'jira':
                            st.info(f"ℹ️ Jira integration not available: {str(e)[:100]}...")
        
        # Store connection results in session state for reference
        st.session_state.service_connections = connection_results
        
        # Log summary
        successful = sum(1 for connected in connection_results.values() if connected)
        total = len(connection_results)
        logger.info(f"Service initialization complete: {successful}/{total} services connected")
    
    def setup_page_config(self):
        """Configure Streamlit page settings"""
        st.set_page_config(
            page_title="Bug Triage System",
            page_icon="🐛",
            layout="wide",
            initial_sidebar_state="expanded",
            menu_items={
                'Get Help': 'https://github.com/bug-triage/help',
                'Report a bug': 'https://github.com/bug-triage/issues',
                'About': "Bug Triage System - AI-powered bug analysis and assignment"
            }
        )
    
    def render_header(self):
        """Render application header"""
        st.markdown("""
        <div style="background: linear-gradient(90deg, #1f77b4, #ff7f0e); padding: 1rem; margin-bottom: 2rem; border-radius: 10px;">
            <h1 style="color: white; margin: 0; text-align: center;">
                🐛 Bug Triage System
            </h1>
            <p style="color: white; margin: 0; text-align: center; opacity: 0.9;">
                AI-Powered Bug Analysis, Classification & Assignment
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    def render_sidebar(self):
        """Render application sidebar"""
        sidebar = Sidebar(self.config, self.services)
        return sidebar.render()
    
    def render_main_content(self, selected_page: str):
        """Render main content based on selected page"""
        
        if selected_page == "Dashboard":
            page = DashboardPage(self.config, self.services)
        elif selected_page == "Chat Assistant":
            page = ChatPage(self.config, self.services)
        elif selected_page == "Bug Report":
            page = BugReportPage(self.config, self.services)
        elif selected_page == "Draft Issues":
            page = DraftIssuesPage(self.config, self.services)
        elif selected_page == "Configuration":
            page = ConfigurationPage(self.config, self.services)
        else:
            st.error(f"Unknown page: {selected_page}")
            return
        
        # Render the selected page
        page.render()
    
    def run(self):
        """Main application entry point"""
        logger.debug("Starting Bug Triage Web Application")
        # Setup page configuration
        self.setup_page_config()
        self.initialize_services()
        
        # Initialize session state
        # self.session_manager.initialize_session()
        
        
        logger.debug("Session state initialized")
        logger.debug(f"Session state: {st.session_state}")
        # Initialize services
        if not hasattr(st.session_state, 'services_initialized'):
            logger.debug("Services not initialized in session state, initializing now...")
            with st.spinner("Initializing and connecting services..."):
                if self.initialize_services():
                    # Connect all services
                    asyncio.run(self.connect_services())
                    st.session_state.services_initialized = True
                    st.session_state.services = self.services
                    # Force a rerun to update the UI with connected services
                    st.rerun()
                else:
                    st.error("Failed to initialize application services")
                    st.stop()
        else:
            # Use services from session state
            logger.debug("Using services from session state")
            self.services = getattr(st.session_state, 'services', {})
            logger.debug(f"Services in session state: {list(self.services.keys())}")
        
        # Render header
        self.render_header()
        
        # Render sidebar and get selected page
        selected_page = self.render_sidebar()
        
        # Render main content
        try:
            self.render_main_content(selected_page)
        except Exception as e:
            st.error(f"Error rendering page: {e}")
            st.exception(e)


def main():
    """Application entry point"""
    app = BugTriageWebApp()
    app.run()


if __name__ == "__main__":
    main()