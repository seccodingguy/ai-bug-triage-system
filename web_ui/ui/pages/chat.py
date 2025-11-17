"""
Chat Page - Natural language chat interface
Provides conversational AI assistant for bug triage tasks
"""

import streamlit as st
import asyncio
from datetime import datetime
from typing import Dict, Any, List


class ChatPage:
    """Chat interface page for natural language interaction"""
    
    def __init__(self, config, services: Dict[str, Any]):
        self.config = config
        self.services = services
    
    def render(self):
        """Render the chat page"""
        
        st.title("💬 Chat Assistant")
        st.markdown("Ask me anything about bug triage, or describe issues in natural language!")
        
        # Initialize chat service if available
        chat_service = self.services.get("chat")
        if not chat_service:
            st.error("Chat service is not available. Please check system configuration.")
            return
        
        # Get current session ID
        session_id = st.session_state.get("chat_session_id", "default")
        
        # Chat interface
        self._render_chat_interface(chat_service, session_id)
        
        # Sidebar with chat controls
        self._render_chat_sidebar(chat_service, session_id)
    
    def _render_chat_interface(self, chat_service, session_id: str):
        """Render main chat interface"""
        
        # Chat history container
        chat_container = st.container()
        
        # Input area at bottom
        input_container = st.container()
        
        with chat_container:
            self._render_chat_history(chat_service, session_id)
        
        with input_container:
            self._render_chat_input(chat_service, session_id)
    
    def _render_chat_history(self, chat_service, session_id: str):
        """Render chat message history"""
        
        # Get chat history
        history = chat_service.get_session_history(session_id)
        
        if not history:
            # Show welcome message if no history
            self._render_welcome_message()
            return
        
        # Display messages
        for message in history:
            self._render_chat_message(message)
    
    def _render_welcome_message(self):
        """Render welcome message for new chat"""
        
        st.markdown("""
        <div style="background: linear-gradient(90deg, #f0f8ff, #e6f3ff); padding: 2rem; border-radius: 10px; margin: 1rem 0;">
            <h3>👋 Welcome to your Bug Triage Assistant!</h3>
            <p>I can help you with:</p>
            <ul>
                <li><strong>🐛 Bug Reports:</strong> "Submit a bug about login issues" or "Analyze this crash report"</li>
                <li><strong>🔍 Search & Status:</strong> "Check status of BUG-123" or "Find payment-related bugs"</li>
                <li><strong>⚙️ Configuration:</strong> "Setup Ollama" or "Configure Jira integration"</li>
                <li><strong>💡 Analysis:</strong> "What severity is this issue?" or "Who should handle this bug?"</li>
            </ul>
            <p><strong>Just ask me in natural language - I'll understand and help!</strong></p>
        </div>
        """, unsafe_allow_html=True)
    
    def _render_chat_message(self, message: Dict[str, Any]):
        """Render a single chat message"""
        
        role = message.get("role", "user")
        content = message.get("content", "")
        timestamp = message.get("timestamp", "")
        metadata = message.get("metadata", {})
        
        # Skip system messages in UI
        if role == "system":
            return
        
        # Format timestamp
        try:
            dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            time_str = dt.strftime("%H:%M")
        except:
            time_str = ""
        
        if role == "user":
            # User message (right aligned)
            st.markdown(f"""
            <div style="display: flex; justify-content: flex-end; margin: 1rem 0;">
                <div style="background: #0084ff; color: white; padding: 0.75rem 1rem; 
                           border-radius: 18px 18px 4px 18px; max-width: 70%; word-wrap: break-word;">
                    {content}
                    <div style="font-size: 0.7em; opacity: 0.8; text-align: right; margin-top: 0.5rem;">
                        {time_str}
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        else:
            # Assistant message (left aligned)
            st.markdown(f"""
            <div style="display: flex; justify-content: flex-start; margin: 1rem 0;">
                <div style="background: #f1f3f4; color: #333; padding: 0.75rem 1rem; 
                           border-radius: 18px 18px 18px 4px; max-width: 70%; word-wrap: break-word;">
                    {content}
                    <div style="font-size: 0.7em; opacity: 0.6; text-align: left; margin-top: 0.5rem;">
                        {time_str}
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Show action buttons if available
            self._render_message_actions(metadata)
    
    def _render_message_actions(self, metadata: Dict[str, Any]):
        """Render action buttons for assistant messages"""
        
        action = metadata.get("action", "")
        
        if action == "bug_submission":
            col1, col2, col3 = st.columns([1, 1, 2])
            
            with col1:
                if st.button("📝 Submit Bug", key=f"submit_{id(metadata)}"):
                    st.session_state.current_page = "Bug Report"
                    # Pre-fill form with extracted info
                    extracted_info = metadata.get("extracted_info", {})
                    if extracted_info:
                        st.session_state.prefill_bug_form = extracted_info
                    st.rerun()
            
            with col2:
                if st.button("💬 More Details", key=f"details_{id(metadata)}"):
                    st.session_state.chat_followup = "Tell me more about the bug you want to report"
                    st.rerun()
        
        elif action == "status_check":
            bug_ids = metadata.get("bug_ids", [])
            if bug_ids:
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    if st.button("📊 View Dashboard", key=f"dashboard_{id(metadata)}"):
                        st.session_state.current_page = "Dashboard"
                        st.rerun()
                
                with col2:
                    if st.button("🔍 Search Bugs", key=f"search_{id(metadata)}"):
                        st.session_state.current_page = "Bug Report"
                        st.session_state.search_query = " ".join(bug_ids)
                        st.rerun()
        
        elif action == "configure":
            config_type = metadata.get("config_type", "")
            if config_type:
                if st.button(f"⚙️ Configure {config_type.title()}", key=f"config_{id(metadata)}"):
                    st.session_state.current_page = "Configuration"
                    st.session_state.config_tab = config_type
                    st.rerun()
        
        elif action == "analyze_text":
            analysis = metadata.get("analysis", {})
            original_text = metadata.get("original_text", "")
            
            if original_text:
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    if st.button("📝 Submit as Bug", key=f"analyze_submit_{id(metadata)}"):
                        st.session_state.current_page = "Bug Report"
                        st.session_state.prefill_bug_form = {
                            "title": f"Issue: {original_text[:50]}...",
                            "description": original_text,
                            "severity": analysis.get("severity", "medium")
                        }
                        st.rerun()
                
                with col2:
                    if st.button("🔍 More Analysis", key=f"analyze_more_{id(metadata)}"):
                        st.session_state.chat_followup = f"Can you provide more detailed analysis of: {original_text[:100]}..."
                        st.rerun()
    
    def _render_chat_input(self, chat_service, session_id: str):
        """Render chat input area"""
        
        st.markdown("---")
        
        # Check for follow-up prompts
        followup = st.session_state.get("chat_followup", "")
        if followup:
            st.info(f"💡 Suggested: {followup}")
            if st.button("Use This Suggestion"):
                st.session_state.chat_input = followup
                del st.session_state.chat_followup
                st.rerun()
        
        # Main input area
        col1, col2, col3 = st.columns([6, 1, 1])
        
        with col1:
            user_input = st.text_input(
                "Ask me anything about bug triage...",
                key="chat_input",
                placeholder="e.g., 'Submit a bug about login issues' or 'Check status of BUG-123'",
                label_visibility="collapsed"
            )
        
        with col2:
            send_button = st.button("Send", type="primary", use_container_width=True)
        
        with col3:
            if st.button("🎤 Voice", use_container_width=True):
                st.info("Voice input coming soon!")
        
        # Process input
        if send_button and user_input.strip():
            self._process_chat_input(chat_service, session_id, user_input.strip())
            st.rerun()
        
        # Quick action buttons
        self._render_quick_actions(chat_service, session_id)
    
    def _render_quick_actions(self, chat_service, session_id: str):
        """Render quick action buttons"""
        
        st.markdown("**Quick Actions:**")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if st.button("🐛 Report Bug", use_container_width=True):
                self._process_chat_input(chat_service, session_id, "I want to report a bug")
                st.rerun()
        
        with col2:
            if st.button("📊 Check Status", use_container_width=True):
                self._process_chat_input(chat_service, session_id, "Check bug status")
                st.rerun()
        
        with col3:
            if st.button("⚙️ Setup", use_container_width=True):
                self._process_chat_input(chat_service, session_id, "Help me configure the system")
                st.rerun()
        
        with col4:
            if st.button("❓ Help", use_container_width=True):
                self._process_chat_input(chat_service, session_id, "What can you help me with?")
                st.rerun()
    
    def _process_chat_input(self, chat_service, session_id: str, user_input: str):
        """Process user chat input asynchronously"""
        
        try:
            # Show typing indicator
            with st.spinner("🤔 Thinking..."):
                # Use the actual ChatService to process input
                # Note: Streamlit doesn't handle async well, so we use asyncio.run
                result = asyncio.run(chat_service.process_user_input(session_id, user_input))
                
                # The process_user_input method already adds messages to the session
                # So we don't need to add them again here
            
        except Exception as e:
            st.error(f"Sorry, I encountered an error: {str(e)}")
            # Add error message to chat
            chat_service.add_message(session_id, "assistant", f"I'm sorry, I encountered an error: {str(e)}")
    
    def _generate_demo_response(self, user_input: str) -> Dict[str, Any]:
        """Generate a demo response (simplified version of chat service)"""
        
        user_lower = user_input.lower()
        
        # Bug submission intent
        if any(word in user_lower for word in ["report", "submit", "bug", "issue"]):
            return {
                "content": """I'll help you report a bug! 🐛

To create a comprehensive bug report, I'll need:
• **Title**: Brief description of the issue
• **Description**: What's happening?
• **Steps to reproduce**: How can someone else see this bug?
• **Expected vs Actual**: What should happen vs what actually happens?
• **Environment**: OS, browser, version, etc.

You can either:
1. Click "Submit Bug" below to use the form
2. Continue describing the issue here and I'll help organize it

What kind of bug are you experiencing?""",
                "metadata": {"action": "bug_submission"}
            }
        
        # Status check intent
        elif any(word in user_lower for word in ["status", "check", "progress"]):
            return {
                "content": """I can help you check bug status! 📊

You can:
• **Check specific bugs**: Provide a bug ID (like BUG-123)
• **View dashboard**: See all bugs and their current status
• **Search bugs**: Find bugs by keywords or criteria

What would you like to check on?""",
                "metadata": {"action": "status_check"}
            }
        
        # Configuration intent
        elif any(word in user_lower for word in ["setup", "configure", "config", "settings"]):
            return {
                "content": """I'll help you configure the system! ⚙️

**Available Configurations:**
• **Ollama**: AI model settings and connection
• **Jira**: Integration for ticket management
• **System Settings**: General preferences

What would you like to configure?""",
                "metadata": {"action": "configure"}
            }
        
        # Help intent
        elif any(word in user_lower for word in ["help", "what", "how", "can you"]):
            return {
                "content": """I'm your Bug Triage Assistant! Here's what I can help with:

🐛 **Bug Management**
• Submit new bug reports with AI-powered analysis
• Check status and track progress of existing bugs
• Search and filter bugs by various criteria

⚙️ **System Configuration** 
• Set up Ollama AI integration
• Configure Jira for ticket management
• Manage system preferences

🔍 **Analysis & Insights**
• Analyze bug reports for severity and impact
• Suggest engineer assignments
• Extract technical information from descriptions

💬 **Natural Language Interface**
• Just describe what you need in plain English
• I'll understand and guide you through the process

Try asking: "Submit a bug about login issues" or "Configure Ollama settings"!""",
                "metadata": {"action": "help"}
            }
        
        # Default response
        else:
            return {
                "content": f"""I understand you're asking about: "{user_input}"

I'm here to help with bug triage and management! Here are some things you can try:

• **"Report a bug about [describe issue]"** - Submit new bug reports
• **"Check status of BUG-123"** - Look up specific bugs  
• **"Configure Ollama"** - Set up system integrations
• **"Help"** - See everything I can do

Could you rephrase your question or let me know what specific task you'd like help with?""",
                "metadata": {"action": "clarification"}
            }
    
    def _render_chat_sidebar(self, chat_service, session_id: str):
        """Render chat sidebar with controls and info"""
        
        with st.sidebar:
            st.markdown("### 💬 Chat Controls")
            
            # New chat button
            if st.button("🆕 New Chat", use_container_width=True):
                # Clear current chat
                chat_service.clear_session(session_id)
                # Reset session ID
                st.session_state.chat_session_id = f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                st.rerun()
            
            # Export chat
            if st.button("💾 Export Chat", use_container_width=True):
                history = chat_service.get_session_history(session_id)
                if history:
                    chat_text = self._export_chat_history(history)
                    st.download_button(
                        "📥 Download Chat",
                        chat_text,
                        file_name=f"chat_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                        mime="text/plain"
                    )
                else:
                    st.info("No chat history to export")
            
            st.divider()
            
            # Chat statistics
            history = chat_service.get_session_history(session_id)
            st.markdown("### 📊 Chat Stats")
            st.markdown(f"• **Messages**: {len(history)}")
            
            user_messages = [msg for msg in history if msg.get("role") == "user"]
            st.markdown(f"• **Your Messages**: {len(user_messages)}")
            
            if history:
                first_msg = min(history, key=lambda x: x.get("timestamp", ""))
                try:
                    start_time = datetime.fromisoformat(first_msg["timestamp"].replace("Z", "+00:00"))
                    duration = datetime.now() - start_time
                    st.markdown(f"• **Duration**: {duration.seconds // 60}m")
                except:
                    pass
    
    def _export_chat_history(self, history: List[Dict[str, Any]]) -> str:
        """Export chat history as text"""
        
        lines = ["Bug Triage Chat History", "=" * 50, ""]
        
        for message in history:
            if message.get("role") == "system":
                continue
            
            role = message.get("role", "").title()
            content = message.get("content", "")
            timestamp = message.get("timestamp", "")
            
            try:
                dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                time_str = dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                time_str = "Unknown time"
            
            lines.append(f"[{time_str}] {role}:")
            lines.append(content)
            lines.append("")
        
        return "\n".join(lines)