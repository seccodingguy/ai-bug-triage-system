"""
Session Manager - Handles Streamlit session state management
Provides centralized session state initialization and management
"""

import streamlit as st
import uuid
from typing import Dict, Any, Optional
from datetime import datetime


class SessionManager:
    """Manages Streamlit session state for the bug triage application"""
    
    def __init__(self):
        self.session_keys = {
            "initialized": "app_initialized",
            "user_id": "user_session_id",
            "services": "services_initialized",
            "chat_session": "chat_session_id",
            "current_page": "current_page",
            "bug_reports": "user_bug_reports",
            "processing_history": "processing_history",
            "ui_state": "ui_state",
            "notifications": "notifications"
        }
    
    def initialize_session(self):
        """Initialize all session state variables"""
        
        # Core session management
        if self.session_keys["initialized"] not in st.session_state:
            st.session_state[self.session_keys["initialized"]] = True
            st.session_state[self.session_keys["user_id"]] = str(uuid.uuid4())
            st.session_state[self.session_keys["chat_session"]] = str(uuid.uuid4())
        
        # Services initialization status
        if self.session_keys["services"] not in st.session_state:
            st.session_state[self.session_keys["services"]] = False
        
        # Current page tracking
        if self.session_keys["current_page"] not in st.session_state:
            st.session_state[self.session_keys["current_page"]] = "Dashboard"
        
        # Bug reports storage
        if self.session_keys["bug_reports"] not in st.session_state:
            st.session_state[self.session_keys["bug_reports"]] = []
        
        # Processing history
        if self.session_keys["processing_history"] not in st.session_state:
            st.session_state[self.session_keys["processing_history"]] = []
        
        # UI state management
        if self.session_keys["ui_state"] not in st.session_state:
            st.session_state[self.session_keys["ui_state"]] = {
                "sidebar_expanded": True,
                "theme": "light",
                "show_advanced": False,
                "auto_refresh": False
            }
        
        # Notifications
        if self.session_keys["notifications"] not in st.session_state:
            st.session_state[self.session_keys["notifications"]] = []
    
    def get_user_id(self) -> str:
        """Get current user session ID"""
        return st.session_state.get(self.session_keys["user_id"], "unknown")
    
    def get_chat_session_id(self) -> str:
        """Get current chat session ID"""
        return st.session_state.get(self.session_keys["chat_session"], "unknown")
    
    def reset_chat_session(self):
        """Reset chat session (create new session ID)"""
        st.session_state[self.session_keys["chat_session"]] = str(uuid.uuid4())
    
    def set_current_page(self, page: str):
        """Set current active page"""
        st.session_state[self.session_keys["current_page"]] = page
    
    def get_current_page(self) -> str:
        """Get current active page"""
        return st.session_state.get(self.session_keys["current_page"], "Dashboard")
    
    def add_bug_report(self, bug_report: Dict[str, Any]):
        """Add a bug report to session storage"""
        bug_report["session_id"] = self.get_user_id()
        bug_report["created_at"] = datetime.now().isoformat()
        
        reports = st.session_state[self.session_keys["bug_reports"]]
        reports.append(bug_report)
        
        # Keep only last 50 reports
        if len(reports) > 50:
            st.session_state[self.session_keys["bug_reports"]] = reports[-50:]
    
    def get_bug_reports(self) -> list:
        """Get all bug reports for current session"""
        return st.session_state.get(self.session_keys["bug_reports"], [])
    
    def add_processing_result(self, result: Dict[str, Any]):
        """Add processing result to history"""
        result["session_id"] = self.get_user_id()
        result["processed_at"] = datetime.now().isoformat()
        
        history = st.session_state[self.session_keys["processing_history"]]
        history.append(result)
        
        # Keep only last 100 results
        if len(history) > 100:
            st.session_state[self.session_keys["processing_history"]] = history[-100:]
    
    def get_processing_history(self) -> list:
        """Get processing history for current session"""
        return st.session_state.get(self.session_keys["processing_history"], [])
    
    def update_ui_state(self, updates: Dict[str, Any]):
        """Update UI state settings"""
        current_state = st.session_state.get(self.session_keys["ui_state"], {})
        current_state.update(updates)
        st.session_state[self.session_keys["ui_state"]] = current_state
    
    def get_ui_state(self) -> Dict[str, Any]:
        """Get current UI state"""
        return st.session_state.get(self.session_keys["ui_state"], {})
    
    def add_notification(self, message: str, type: str = "info", duration: int = 5):
        """Add a notification to display"""
        notification = {
            "id": str(uuid.uuid4()),
            "message": message,
            "type": type,  # info, success, warning, error
            "duration": duration,
            "created_at": datetime.now().isoformat()
        }
        
        notifications = st.session_state[self.session_keys["notifications"]]
        notifications.append(notification)
        
        # Keep only last 20 notifications
        if len(notifications) > 20:
            st.session_state[self.session_keys["notifications"]] = notifications[-20:]
    
    def get_notifications(self) -> list:
        """Get current notifications"""
        return st.session_state.get(self.session_keys["notifications"], [])
    
    def clear_notifications(self):
        """Clear all notifications"""
        st.session_state[self.session_keys["notifications"]] = []
    
    def remove_notification(self, notification_id: str):
        """Remove a specific notification"""
        notifications = st.session_state.get(self.session_keys["notifications"], [])
        st.session_state[self.session_keys["notifications"]] = [
            n for n in notifications if n["id"] != notification_id
        ]
    
    def get_session_stats(self) -> Dict[str, Any]:
        """Get session statistics"""
        return {
            "user_id": self.get_user_id(),
            "chat_session_id": self.get_chat_session_id(),
            "bug_reports_count": len(self.get_bug_reports()),
            "processing_history_count": len(self.get_processing_history()),
            "notifications_count": len(self.get_notifications()),
            "current_page": self.get_current_page(),
            "ui_state": self.get_ui_state(),
            "services_initialized": st.session_state.get(self.session_keys["services"], False),
            "timestamp": datetime.now().isoformat()
        }
    
    def clear_session_data(self):
        """Clear all session data (except core session info)"""
        st.session_state[self.session_keys["bug_reports"]] = []
        st.session_state[self.session_keys["processing_history"]] = []
        st.session_state[self.session_keys["notifications"]] = []
        self.reset_chat_session()
    
    def export_session_data(self) -> Dict[str, Any]:
        """Export session data for backup/sharing"""
        return {
            "bug_reports": self.get_bug_reports(),
            "processing_history": self.get_processing_history(),
            "ui_state": self.get_ui_state(),
            "session_stats": self.get_session_stats(),
            "exported_at": datetime.now().isoformat()
        }
    
    def import_session_data(self, data: Dict[str, Any]) -> bool:
        """Import session data from backup"""
        try:
            if "bug_reports" in data:
                st.session_state[self.session_keys["bug_reports"]] = data["bug_reports"]
            
            if "processing_history" in data:
                st.session_state[self.session_keys["processing_history"]] = data["processing_history"]
            
            if "ui_state" in data:
                st.session_state[self.session_keys["ui_state"]] = data["ui_state"]
            
            self.add_notification("Session data imported successfully", "success")
            return True
            
        except Exception as e:
            self.add_notification(f"Failed to import session data: {str(e)}", "error")
            return False